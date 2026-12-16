"""Compact multi-task corpus bank (separate from the immutable v1 linguistic store).

One source sentence is one entity, not one per derived task. No accent stripping
of evidence offsets; original CQN text is retained. QA pairs have different counts.
"""
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import unicodedata as ud

from .converter import SHA256, Converter
from .db import stable, digest, dumps, split_name
from .adapters import jsonl, conllu, sha256_file

SCHEMA=2
TARGET=1_000_000
# Keep protected sequences byte-for-byte, including URL scheme/path and email.
PROTECTED=re.compile(r"(?:https?://|www\.)[^\s]+|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|[A-Za-z0-9_]+(?:[./:@_-][A-Za-z0-9_]+)+|\b(?=[A-Za-z0-9]*\d)[A-Za-z0-9]+\b")
VN_MARKS={"\u0300","\u0301","\u0303","\u0309","\u0323","\u0302","\u0306","\u031b"}

def strip_vietnamese(s):
    """Preserve punctuation/case/whitespace and protected URLs/IDs.
    This is a controlled synthetic restoration view, not language detection.
    """
    def strip_part(part):
        part=ud.normalize("NFD",part.replace("đ","d").replace("Đ","D"))
        return ud.normalize("NFC","".join(ch for ch in part if ch not in VN_MARKS))
    out=[];end=0
    for m in PROTECTED.finditer(s):
        out.extend([strip_part(s[end:m.start()]),m.group()]); end=m.end()
    out.append(strip_part(s[end:]))
    return "".join(out)

def norm(s):
    return " ".join(ud.normalize("NFC",s).casefold().split())
def compact_key(s):
    return digest("".join(norm(s).split()))
def required(v,name):
    if not isinstance(v,str) or not v.strip(): raise ValueError("Missing "+name)
    return v
def safe_license(v):
    required(v,"license")
    if v.lower() in {"unknown","restricted","noassertion","mixed","closed","pending"}:
        raise ValueError("Unverified license")
    return v

class TextConverter(Converter):
    def __init__(self,path):
        path=Path(path).resolve()
        if sha256_file(path)!=SHA256: raise ValueError("Converter SHA-256 mismatch")
        self.proc=subprocess.Popen(["node",str(Path(__file__).with_name("task_bridge.cjs")),str(path)],
                                   stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf-8")
        try:
            self.audit=self.query({"op":"audit"})
            if self.audit["sha256"]!=SHA256 or not self.audit["self_test"]["ok"]: raise ValueError("Converter QA failed")
        except BaseException: self.close();raise
    def texts(self,values):
        if not values:return []
        result=self.query({"texts":values})["codes"]
        if len(result)!=len(values):raise ValueError("Converter lost inputs")
        return result

SQL="""
PRAGMA user_version=2;
PRAGMA foreign_keys=ON;
CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE source(id TEXT PRIMARY KEY, revision TEXT NOT NULL, url TEXT NOT NULL, license TEXT NOT NULL,
 attribution TEXT NOT NULL, evidence TEXT NOT NULL, approval TEXT NOT NULL CHECK(approval IN ('local','redistribution')), scope TEXT NOT NULL CHECK(scope IN ('train-eval','eval-only'))) WITHOUT ROWID;
CREATE TABLE text(id INTEGER PRIMARY KEY, text_sha TEXT UNIQUE NOT NULL, cqn TEXT NOT NULL, cvnss TEXT NOT NULL,
 plain TEXT NOT NULL, norm_sha TEXT NOT NULL, cvnss_sha TEXT NOT NULL, plain_sha TEXT NOT NULL,
 changed INTEGER NOT NULL CHECK(changed IN (0,1)));
CREATE INDEX text_norm ON text(norm_sha);
CREATE INDEX text_cv ON text(cvnss_sha);
CREATE INDEX text_plain ON text(plain_sha);
CREATE TABLE doc(id INTEGER PRIMARY KEY,source_id TEXT NOT NULL REFERENCES source(id),
 external_id TEXT NOT NULL,split TEXT NOT NULL CHECK(split IN ('train','dev','test')), UNIQUE(source_id,external_id));
CREATE TABLE occurrence(id INTEGER PRIMARY KEY,doc_id INTEGER NOT NULL REFERENCES doc(id),
 external_id TEXT NOT NULL,text_id INTEGER NOT NULL REFERENCES text(id),license TEXT NOT NULL,
 attribution TEXT NOT NULL,url TEXT NOT NULL,text_origin TEXT NOT NULL,role TEXT NOT NULL CHECK(role IN ('corpus','question')),
 provenance TEXT NOT NULL, UNIQUE(doc_id,external_id));
CREATE INDEX occ_text ON occurrence(text_id);
CREATE INDEX doc_split ON doc(split);
CREATE TABLE qa(id INTEGER PRIMARY KEY,stable_id TEXT UNIQUE NOT NULL,doc_id INTEGER NOT NULL REFERENCES doc(id),
 external_id TEXT NOT NULL,question_occurrence INTEGER NOT NULL UNIQUE REFERENCES occurrence(id),
 context_cqn TEXT, context_cvnss TEXT, answers TEXT NOT NULL,
 answerable INTEGER NOT NULL CHECK(answerable IN (0,1)), task TEXT NOT NULL CHECK(task IN ('extractive','general','math','mcq')),
 origin TEXT NOT NULL,review TEXT NOT NULL CHECK(review IN ('human','dataset','algorithm-verified','needs-human-review')),
 valid INTEGER NOT NULL CHECK(valid IN (0,1)), reason TEXT NOT NULL, evidence TEXT NOT NULL,
 UNIQUE(doc_id,external_id));
-- All role/question texts are included in split-leakage checks. Plain view catches
-- diacritic collisions in the input to restoration across different splits.
CREATE VIEW conflicts AS
SELECT 'cqn' AS view,t.norm_sha hash FROM text t JOIN occurrence o ON o.text_id=t.id JOIN doc d ON d.id=o.doc_id GROUP BY t.norm_sha HAVING count(DISTINCT d.split)>1
UNION ALL SELECT 'cvnss',t.cvnss_sha FROM text t JOIN occurrence o ON o.text_id=t.id JOIN doc d ON d.id=o.doc_id GROUP BY t.cvnss_sha HAVING count(DISTINCT d.split)>1
UNION ALL SELECT 'plain',t.plain_sha FROM text t JOIN occurrence o ON o.text_id=t.id JOIN doc d ON d.id=o.doc_id GROUP BY t.plain_sha HAVING count(DISTINCT d.split)>1;
CREATE TABLE context_guard(context_sha TEXT NOT NULL,split TEXT NOT NULL,PRIMARY KEY(context_sha,split)) WITHOUT ROWID;
CREATE TABLE import_batch(id TEXT PRIMARY KEY,source_id TEXT NOT NULL REFERENCES source(id),file_sha TEXT NOT NULL,
 rows INTEGER NOT NULL,role TEXT NOT NULL) WITHOUT ROWID;
"""

class TaskBank:
    def __init__(self,path,create=False,read_only=False):
        path=Path(path)
        if not path.is_file() and not create: raise FileNotFoundError(path)
        if read_only and create:raise ValueError('Read-only cannot create')
        self.db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) if read_only else sqlite3.connect(path);self.db.row_factory=sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON");self.db.execute("PRAGMA busy_timeout=10000")
        if self.db.execute("PRAGMA user_version").fetchone()[0]==0 and create:
            self.db.executescript(SQL)
            self.db.executemany("INSERT INTO meta VALUES(?,?)",[("schema","2"),("converter_sha256",SHA256),("target_unique_sentences",str(TARGET))]);self.db.commit()
        if self.db.execute("PRAGMA user_version").fetchone()[0]!=2 or self.db.execute("SELECT value FROM meta WHERE key='converter_sha256'").fetchone()[0]!=SHA256: raise ValueError("Incompatible task bank")
        if read_only:
            if not self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='qa_release'").fetchone():raise ValueError("Read-only task bank lacks qa_release; migrate explicitly")
            self.db.execute("PRAGMA query_only=ON")
        else:
            self.db.execute("CREATE TABLE IF NOT EXISTS qa_release(stable_id TEXT PRIMARY KEY REFERENCES qa(stable_id),policy TEXT NOT NULL,reason TEXT NOT NULL) WITHOUT ROWID")
            self.db.commit()
        self._conflicts_cache=None
    def release_general_fixtures(self):
        """Explicit local user waiver, preserving unverified provenance; never gold/public."""
        rows=list(self.db.execute("""SELECT q.stable_id FROM qa q JOIN doc d ON d.id=q.doc_id
          WHERE d.source_id='vcornlp-authored-qa-smoke@1' AND q.task='general' AND q.origin='AI-authored-fixture'
          AND q.review='needs-human-review' AND q.valid=1 AND d.split='train'"""))
        if len(rows)!=26:raise ValueError("Expected the exact 26 authored general fixtures")
        with self.db:
            self.db.executemany("INSERT OR IGNORE INTO qa_release VALUES(?,?,?)",
                [(r[0],"user-waived-human-review","User authorizes local experimental use; not factual verification or gold annotation") for r in rows])
        return len(rows)
    def release_faq100(self):
        """Release exactly 100 local authored FAQs, retain review metadata."""
        rows=list(self.db.execute("""SELECT q.stable_id FROM qa q JOIN doc d ON d.id=q.doc_id
          WHERE d.source_id IN ('vcornlp-authored-qa-smoke@1','vcornlp-authored-faq@4')
          AND q.task='general' AND q.origin='AI-authored-fixture'
          AND q.review='needs-human-review' AND q.valid=1 AND d.split='train'"""))
        if len(rows)!=100:raise ValueError("Expected exactly 100 valid authored FAQ fixtures")
        with self.db:
            self.db.executemany("INSERT OR IGNORE INTO qa_release VALUES(?,?,?)",
              [(r[0],"user-waived-human-review","Local FAQ operational use; not independently fact-verified or gold") for r in rows])
        return len(rows)
    def __enter__(self):return self
    def __exit__(self,*e):self.db.close()
    def register(self,source):
        fields=("id","revision","url","license","attribution","evidence","approval","scope")
        vals=tuple(required(source[k],k) for k in fields)
        if source["approval"] not in {"local","redistribution"} or source["scope"] not in {"train-eval","eval-only"}:raise ValueError("Source not authorized")
        if source["license"]!="per-record":safe_license(source["license"])
        old=self.db.execute("SELECT * FROM source WHERE id=?",(source["id"],)).fetchone()
        if old and tuple(old)!=vals:raise ValueError("Source revision conflict")
        self.db.execute("INSERT OR IGNORE INTO source VALUES(?,?,?,?,?,?,?,?)",vals)
    def documents(self,source,record):
        split=split_name(record["split"])
        if split not in {"train","dev","test"} or (source["scope"]=="eval-only" and split=="train"):raise ValueError("Source split/scope forbidden")
        external=required(record["doc_id"],"document")
        self.db.execute("INSERT OR IGNORE INTO doc(source_id,external_id,split) VALUES(?,?,?)",(source["id"],external,split))
        r=self.db.execute("SELECT id,split FROM doc WHERE source_id=? AND external_id=?",(source["id"],external)).fetchone()
        if r["split"]!=split:raise ValueError("Cross-split document")
        return r["id"]
    def texts(self,values,c):
        found={};miss=[]
        for v in dict.fromkeys(values):
            required(v,"text")
            row=self.db.execute("SELECT id,cqn FROM text WHERE text_sha=?",(digest(v),)).fetchone()
            if row:
                if row["cqn"]!=v:raise ValueError("Hash collision")
                found[v]=row["id"]
            else:miss.append(v)
        for v,code in zip(miss,c.texts(miss)):
            plain=strip_vietnamese(v)
            cur=self.db.execute("INSERT INTO text(text_sha,cqn,cvnss,plain,norm_sha,cvnss_sha,plain_sha,changed) VALUES(?,?,?,?,?,?,?,?)",
              (digest(v),v,code,plain,compact_key(v),compact_key(code),compact_key(plain),int(v!=plain)))
            found[v]=cur.lastrowid
        return found
    def occurrence(self,source,record,doc_id,text_id,role):
        lic=safe_license(record.get("license",source["license"]))
        if source["license"]!="per-record" and source["license"]!=lic:raise ValueError("License conflict")
        if source["license"]=="per-record" and lic not in source.get("allowed_licenses",[]):raise ValueError("Unapproved row license")
        fields=(doc_id,required(record["id"],"record id"),text_id,lic,required(record.get("attribution",source["attribution"]),"attribution"),
           required(record.get("url",source["url"]),"url"),record.get("text_origin","source"),role,dumps(record.get("provenance",{})))
        found=self.db.execute("SELECT * FROM occurrence WHERE doc_id=? AND external_id=?",fields[:2]).fetchone()
        if found:
            if tuple(found)[1:]!=fields:raise ValueError("Occurrence changed")
            return found["id"]
        return self.db.execute("INSERT INTO occurrence(doc_id,external_id,text_id,license,attribution,url,text_origin,role,provenance) VALUES(?,?,?,?,?,?,?,?,?)",fields).lastrowid
    def import_corpus(self,source,rows,c,file_sha):
        batch_id=stable(source["id"],file_sha,"corpus")
        existed=self.db.execute("SELECT rows FROM import_batch WHERE id=?",(batch_id,)).fetchone()
        if existed:return {"replayed":True,"rows":existed[0]}
        total=0
        self._conflicts_cache=None
        with self.db:
            self.register(source)
            it=iter(rows)
            while group:=list(itertools.islice(it,128)):
                mapping=self.texts([r["text"] for r in group],c)
                for r in group:
                    did=self.documents(source,r)
                    self.occurrence(source,r,did,mapping[r["text"]],"corpus")
                    total+=1
            if not total:raise ValueError("Empty corpus input")
            self.db.execute("INSERT INTO import_batch VALUES(?,?,?,?,?)",(batch_id,source["id"],file_sha,total,"corpus"))
        return {"replayed":False,"rows":total}
    def import_qa(self,source,rows,c,file_sha):
        batch_id=stable(source["id"],file_sha,"qa")
        found=self.db.execute("SELECT rows FROM import_batch WHERE id=?",(batch_id,)).fetchone()
        if found:return {"replayed":True,"rows":found[0]}
        total=0
        self._conflicts_cache=None
        with self.db:
            self.register(source)
            it=iter(rows)
            while group:=list(itertools.islice(it,64)):
                mapping=self.texts([r["question"] for r in group],c)
                for r in group:
                    did=self.documents(source,r)
                    oid=self.occurrence(source,r,did,mapping[r["question"]],"question")
                    answerable=r["answerable"]
                    if not isinstance(answerable,bool):raise ValueError("Explicit answerable bool required")
                    answers=r["answers"]; task=r["task"]; context=r.get("context")
                    if not isinstance(answers,list) or answerable!=bool(answers):raise ValueError("Answerability contradiction")
                    if task=="extractive" and not isinstance(context,str):raise ValueError("Extractive QA needs context")
                    valid=True;reasons=[]
                    if task in {"general","math","mcq"} and not r.get("evidence"):
                        valid=False;reasons.append("missing_evidence")
                    if r["review"]=="algorithm-verified":
                        proof=r.get("evidence",[])
                        if task!="math" or len(proof)!=1:
                            valid=False;reasons.append("unverified_algorithm")
                        else:
                            pr=proof[0]
                            op=pr.get("operator"); args=pr.get("operands")
                            if not isinstance(args,list) or len(args)!=2 or any(type(v) is not int for v in args) or op not in {"add","mul"}:
                                valid=False;reasons.append("invalid_math_proof")
                            else:
                                result=args[0]+args[1] if op=="add" else args[0]*args[1]
                                if result!=pr.get("result") or len(answers)!=1 or answers[0]["text"]!=str(result):
                                    valid=False;reasons.append("math_answer_mismatch")
                    if task=="mcq":
                        options=r.get("options")
                        if not isinstance(options,list) or len(options)<2 or len(answers)!=1 or answers[0]["text"] not in options:
                            valid=False;reasons.append("mcq_answer_not_in_options")
                    answer_codes=c.texts([required(a["text"],"answer") for a in answers])
                    enriched=[]
                    for a,cv in zip(answers,answer_codes):
                        if task=="extractive":
                            x=a.get("start");v=a["text"]
                            if not isinstance(x,int) or isinstance(x,bool) or x<0 or context[x:x+len(v)]!=v:
                                valid=False;reasons.append("span_mismatch")
                        enriched.append({**a,"cvnss":cv})
                    if context:
                        self.db.execute("INSERT OR IGNORE INTO context_guard VALUES(?,?)",(compact_key(context),split_name(r["split"])))
                    ctx_cv=c.texts([context])[0] if context else None
                    id_=stable("qa",source["id"],r["doc_id"],r["id"])
                    vals=(id_,did,r["id"],oid,context,ctx_cv,dumps(enriched),int(answerable),task,
                          required(r["origin"],"origin"),r["review"],int(valid),",".join(sorted(set(reasons))),dumps({"references":r.get("evidence",[]),"options":r.get("options")}))
                    old=self.db.execute("SELECT * FROM qa WHERE stable_id=?",(id_,)).fetchone()
                    if old:
                        if tuple(old)[1:]!=vals:raise ValueError("QA changed")
                    else:self.db.execute("INSERT INTO qa(stable_id,doc_id,external_id,question_occurrence,context_cqn,context_cvnss,answers,answerable,task,origin,review,valid,reason,evidence) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",vals)
                    total+=1
            if not total:raise ValueError("Empty QA input")
            self.db.execute("INSERT INTO import_batch VALUES(?,?,?,?,?)",(batch_id,source["id"],file_sha,total,"qa"))
        return {"replayed":False,"rows":total}
    def conflicts(self):
        if getattr(self,"_conflicts_cache",None) is not None:return self._conflicts_cache
        groups={k:set() for k in ("cqn","cvnss","plain")}
        for row in self.db.execute("SELECT * FROM conflicts"):
            groups[row["view"]].add(row["hash"])
        self._conflicts_cache=groups
        return groups
    def clean(self,r,conf):
        return all(r[k+"_sha" if k!="cqn" else "norm_sha"] not in conf[k] for k in ("cqn","cvnss","plain"))
    def sentences(self,split,public=False,changed_only=False):
        if split not in {"train","dev","test"}:raise ValueError("Explicit split required")
        conf=self.conflicts();seen=set()
        for row in self.db.execute("""SELECT t.*,o.id occurrence_id,o.external_id,o.license,o.attribution,o.url,o.text_origin,o.provenance,d.external_id doc_id,d.split,s.id source_id,s.approval
          FROM occurrence o JOIN text t ON t.id=o.text_id JOIN doc d ON d.id=o.doc_id JOIN source s ON s.id=d.source_id
          WHERE d.split=? AND o.role='corpus' ORDER BY t.norm_sha,o.id""",(split,)):
            if public and row["approval"]!="redistribution":continue
            if changed_only and not row["changed"]:continue
            if row["norm_sha"] in seen or not self.clean(row,conf):continue
            seen.add(row["norm_sha"]);yield dict(row)
    def restoration(self,split,public=False):
        for r in self.sentences(split,public,changed_only=True):
            yield {"id":r["text_sha"],"split":split,"task":"restore_diacritics","input":r["plain"],
             "target_cqn":r["cqn"],"target_cvnss":r["cvnss"],"variant":"synthetic-strip-v1",
             "source_id":r["source_id"],"doc_id":r["doc_id"],"license":r["license"],
             "attribution":r["attribution"],"url":r["url"],"text_origin":r["text_origin"],"provenance":json.loads(r["provenance"])}
    def questions(self,split,public=False,include_review=False,query=None,query_mode="cqn"):
        if split not in {"train","dev","test"}:raise ValueError("Explicit split required")
        if query_mode not in {"cqn","cvnss"}:raise ValueError("Unknown query mode")
        conf=self.conflicts();ctx_conf={r[0] for r in self.db.execute("SELECT context_sha FROM context_guard GROUP BY context_sha HAVING count(*)>1")}
        seen=set()
        for r in self.db.execute("""SELECT q.*,t.cqn question_cqn,t.cvnss question_cvnss,t.plain question_plain,t.norm_sha,t.cvnss_sha,t.plain_sha,
             o.license,o.attribution,o.url,o.provenance,d.split,d.external_id source_doc,s.id source_id,s.approval,s.scope,qr.policy review_waiver,qr.reason review_waiver_reason
             FROM qa q LEFT JOIN qa_release qr ON qr.stable_id=q.stable_id JOIN occurrence o ON o.id=q.question_occurrence JOIN text t ON o.text_id=t.id JOIN doc d ON q.doc_id=d.id JOIN source s ON d.source_id=s.id
             WHERE d.split=? AND (? IS NULL OR (?='cqn' AND (t.norm_sha=? OR t.plain_sha=?)) OR (?='cvnss' AND t.cvnss_sha=?)) ORDER BY q.stable_id""",(split,query,query_mode,compact_key(query) if query else None,compact_key(strip_vietnamese(query)) if query else None,query_mode,compact_key(query) if query else None)):
            if public and (r["approval"]!="redistribution" or r["review_waiver"]):continue
            if not r["valid"] or (r["review"]=="needs-human-review" and not include_review and not r["review_waiver"]):continue
            if r["scope"]=="eval-only" and split=="train":continue
            if not self.clean(r,conf) or (r["context_cqn"] and compact_key(r["context_cqn"]) in ctx_conf):continue
            key=(r["norm_sha"],compact_key(r["context_cqn"] or ""),r["answers"])
            # Preserve every upstream evaluation example even if question/context repeats.
            # Only deduplicate identical training QA, never silently select among conflicting answers.
            if split=="train" and key in seen:continue
            seen.add(key); out=dict(r)
            out["answers"]=json.loads(out["answers"]);out["evidence"]=json.loads(out["evidence"]);out["provenance"]=json.loads(out["provenance"])
            yield out
    def answer(self,query,mode="cqn"):
        """Exact train-only FAQ lookup, abstain on ambiguity/unseen; not free-form QA."""
        candidates=[r for r in self.questions("train",query=query,query_mode=mode) if r["task"] in {"general","math"} and r["answerable"] and not r["context_cqn"]]
        distinct={a["text"] for r in candidates for a in r["answers"]}
        if len(distinct)!=1:return {"status":"abstain","reason":"ambiguous" if distinct else "no_verified_training_answer","answers":[]}
        r=candidates[0]
        return {"status":"matched","answer":next(iter(distinct)),"answer_cvnss":next(a["cvnss"] for a in r["answers"] if a["text"] in distinct),"qa_id":r["stable_id"],"origin":r["origin"],"review":r["review"],"review_waiver":r["review_waiver"],"evidence":r["evidence"],"url":r["url"]}
    def audit(self):
        scalar=lambda q:self.db.execute(q).fetchone()[0]
        rows=lambda q:[dict(r) for r in self.db.execute(q)]
        conf=self.conflicts()
        # Corpus sentences, not augmented questions or answers, are the one-million denominator.
        usable={};restoration={}
        for s in ("train","dev","test"):
            usable[s]=restoration[s]=0
            for row in self.sentences(s):
                usable[s]+=1;restoration[s]+=row["changed"]
        r={"schema":2,"target":TARGET,"raw_occurrences":scalar("SELECT count(*) FROM occurrence WHERE role='corpus'"),
           "unique_corpus_sentences":scalar("SELECT count(DISTINCT t.norm_sha) FROM text t JOIN occurrence o ON o.text_id=t.id WHERE o.role='corpus'"),
           "usable_unique_corpus_sentences":sum(usable.values()),"usable_by_split":usable,
           "restoration_by_split":restoration,
           "qa_raw":scalar("SELECT count(*) FROM qa"),"qa_usable_by_split":{s:sum(1 for _ in self.questions(s)) for s in ("train","dev","test")},
           "qa_breakdown":rows("SELECT q.task,q.origin,q.review,d.split,count(*) count FROM qa q JOIN doc d ON q.doc_id=d.id GROUP BY q.task,q.origin,q.review,d.split"),
           "qa_invalid":scalar("SELECT count(*) FROM qa WHERE valid=0"),
           "qa_needs_human_review":scalar("SELECT count(*) FROM qa WHERE review='needs-human-review' AND stable_id NOT IN (SELECT stable_id FROM qa_release)"),
           "qa_user_waived_count":scalar("SELECT count(*) FROM qa_release"),
           "cross_split_hashes":{k:len(v) for k,v in conf.items()},
           "context_cross_split_hashes":scalar("SELECT count(*) FROM (SELECT context_sha FROM context_guard GROUP BY context_sha HAVING count(*)>1)"),
           "integrity":scalar("PRAGMA integrity_check"),"foreign_key_violations":len(rows("PRAGMA foreign_key_check")),
           "counts_exclude_qa_from_corpus_target":True}
        r["structural_pass"]=r["integrity"]=="ok" and r["foreign_key_violations"]==0
        r["million_target_pass"]=r["usable_unique_corpus_sentences"]>=TARGET and r["structural_pass"]
        return r

def vcor_rows(path,split):
    for r in jsonl(path):
        if r["split"]!=split or digest(r["text"])!=r["id"]:raise ValueError("Invalid Vcorplus input")
        for i,seg in enumerate(r["segmented"].splitlines()):
            words=seg.split()
            if not words:raise ValueError("Empty segment")
            yield {"id":f"{r['id']}:{i}","doc_id":r["doc_id"],"split":split,"text":" ".join(w.replace("_"," ") for w in words),
               "license":r["license"],"attribution":r["attribution"],"url":r["url"],"text_origin":"reconstructed-from-VnCoreNLP",
               "provenance":{"record_sha":r["id"],"part":r["part"],"sentence_index":i,"source":r["source"]}}

def ud_rows(path,split):
    for r in conllu(path,split):
        yield {"id":r["id"],"doc_id":r["doc_id"],"split":split,"text":r["text"],"text_origin":r["text_origin"],
               "provenance":{"source_sentence_id":r["id"],"document_id_known":r["metadata"]["document_id_known"],"ud_tokens":r["tokens"],"special_rows":r["metadata"]["special_rows"]}}
def squad_rows(path,split,origin="source"):
    data=json.loads(Path(path).read_text(encoding="utf-8"))
    for article in data["data"]:
        title=required(article["title"],"title")
        for p in article["paragraphs"]:
            for q in p["qas"]:
                ans=[{"text":a["text"],"start":a["answer_start"]} for a in q["answers"]]
                answerable=not q.get("is_impossible",False)
                yield {"id":q["id"],"doc_id":title,"split":split,"question":q["question"],"context":p["context"],
                       "task":"extractive","answers":ans,"answerable":answerable,"origin":origin,"review":"dataset",
                       "evidence":[{"title":title,"type":"source-passage"}]}
