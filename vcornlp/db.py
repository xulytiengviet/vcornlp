"""SQLite persistent store: original identities, CVNSS forms and independent label layers."""
import hashlib
import json
import re
import sqlite3
import unicodedata as ud
from pathlib import Path
from .converter import SHA256

SCHEMA=1
TASKS={"POS","XPOS","CHUNK","NER","DEPREL"}
SPLITS={"train","dev","test","unsplit"}
def dumps(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def digest(x): return hashlib.sha256(x.encode("utf-8")).hexdigest()
def stable(*parts): return digest(dumps(parts))
def normalized(text): return "".join(ud.normalize("NFC",text).casefold().split())
def split_name(s): return "dev" if s=="validation" else s
def require(value,name):
    if not isinstance(value,str) or not value.strip(): raise ValueError(f"missing {name}")
    return value

class Database:
    def __init__(self,path,create=False):
        self.path=Path(path)
        if not create and not self.path.is_file(): raise FileNotFoundError(path)
        self.conn=sqlite3.connect(self.path)
        self.conn.row_factory=sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.execute("PRAGMA busy_timeout=10000")
        if create and self.conn.execute("PRAGMA user_version").fetchone()[0]==0:
            self.conn.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
            self.conn.executemany("INSERT INTO meta VALUES(?,?)",[("schema","1"),("converter_sha256",SHA256),("offsets","Unicode code points"),("sdk_version","0.1.0")])
            self.conn.commit()
        if self.conn.execute("PRAGMA user_version").fetchone()[0]!=SCHEMA: raise ValueError("Unsupported schema version")
        if self.conn.execute("SELECT value FROM meta WHERE key='converter_sha256'").fetchone()[0]!=SHA256:
            raise ValueError("Converter version mismatch")
        self.cache={}
        self.labels={}
    def close(self): self.conn.close()
    def __enter__(self): return self
    def __exit__(self,*exc): self.close()

    def _immutable(self,table,key,columns,values):
        old=self.conn.execute(f"SELECT {','.join(columns)} FROM {table} WHERE id=?",(key,)).fetchone()
        if old is not None:
            if tuple(old)!=tuple(values): raise ValueError(f"Immutable {table} conflict {key}")
        else:
            self.conn.execute(f"INSERT INTO {table}(id,{','.join(columns)}) VALUES({','.join('?' for _ in range(len(columns)+1))})",(key,*values))

    def register_source(self,source):
        fields=("version","url","attribution","license","rights_evidence","approval")
        vals=[require(source.get(k),k) for k in fields]
        if source["approval"] not in {"approved-local","approved-redistribution"}: raise ValueError("Source not approved")
        self._immutable("source",require(source["id"],"source id"),fields,vals)

    def _form_ids(self,forms,converter):
        missing=[]
        for form in dict.fromkeys(forms):
            if form in self.cache: continue
            row=self.conn.execute("SELECT id FROM form WHERE cqn=?",(form,)).fetchone()
            if row: self.cache[form]=row[0]
            else: missing.append(form)
        for idx in range(0,len(missing),128):
            for r in converter.forms(missing[idx:idx+128]):
                word=r["vi"]
                cur=self.conn.execute("""INSERT INTO form(stable_key,cqn,nfc,cvnss,canonical_cqn,canonical_match,ambiguous,candidates_json)
                   VALUES(?,?,?,?,?,?,?,?)""",(stable("form",word),word,ud.normalize("NFC",word),r["cvnss"],r["canonical"],
                    int(r["reversible_canonical"]),int(any(c["ambiguous"] for c in r["candidates"])),dumps(r["candidates"])))
                self.cache[word]=cur.lastrowid
        # Bounded cache: DB uniqueness is authoritative.
        result={form:self.cache[form] for form in forms}
        if len(self.cache)>100000: self.cache.clear()
        return result

    def _label(self,task,scheme,value):
        if task not in TASKS: raise ValueError(f"Unknown task {task}")
        require(scheme,"scheme"); require(value,"label")
        key=(task,scheme,value)
        if key not in self.labels:
            self.conn.execute("INSERT OR IGNORE INTO label(stable_key,task,scheme,value) VALUES(?,?,?,?)",(stable("label",*key),*key))
            self.labels[key]=self.conn.execute("SELECT id FROM label WHERE task=? AND scheme=? AND value=?",key).fetchone()[0]
        return self.labels[key]

    def _run(self,source_id,run):
        kind=run["kind"]
        if kind not in {"gold","converted-manual","pseudo","synthetic"}: raise ValueError("Invalid annotation kind")
        producer=require(run["producer"],"producer"); version=require(run["version"],"version")
        key=stable("run",source_id,producer,version,kind)
        self._immutable("annotation_run",key,("source_id","producer","version","kind","description"),
                        (source_id,producer,version,kind,run.get("description","")))
        return key

    def ingest(self,source,records,converter,run):
        """Import a stream atomically. Invalid input rolls back the entire invocation.
        Source records may have distinct approved row-level licenses.
        """
        counts={"inserted":0,"unchanged":0,"tokens":0,"units":0}
        try:
            with self.conn:
                self.register_source(source)
                rid=self._run(source["id"],run)
                for row in records:
                    ident=require(row["id"],"sentence id")
                    doc=require(row["doc_id"],"document id")
                    split=split_name(row["split"])
                    if split not in SPLITS: raise ValueError("Invalid split")
                    license=require(row.get("license",source["license"]),"license")
                    if license in {"unknown","mixed","restricted","NOASSERTION"}: raise ValueError("Unverified row-level rights")
                    if source["license"]!="mixed" and license!=source["license"]: raise ValueError("License differs from source")
                    evidence=require(row.get("rights_evidence",source["rights_evidence"]),"rights evidence")
                    attribution=require(row.get("attribution",source["attribution"]),"attribution")
                    url=require(row.get("url",source["url"]),"url")
                    did=stable("document",source["id"],source["version"],doc)
                    self._immutable("document",did,("source_id","external_id","split","url","attribution","license","rights_evidence","metadata"),
                                    (source["id"],doc,split,url,attribution,license,evidence,dumps(row.get("document_metadata",{}))))
                    sid=stable("sentence",did,ident)
                    ph=stable(row,run)
                    old=self.conn.execute("SELECT payload_hash FROM sentence WHERE id=?",(sid,)).fetchone()
                    if old:
                        if old[0]!=ph: raise ValueError(f"Changed source sentence {ident}")
                        counts["unchanged"]+=1
                        continue
                    tokens=row["tokens"]
                    if not isinstance(tokens,list) or not tokens: raise ValueError("Missing tokens")
                    words=[require(t["form"],"token form") for t in tokens]
                    text=require(row["text"],"text")
                    spans=[]; cursor=0
                    for word in words:
                        at=text.find(word,cursor)
                        if at<0 or text[cursor:at].strip():
                            spans=[(None,None)]*len(words); break
                        spans.append((at,at+len(word))); cursor=at+len(word)
                    if len(spans)!=len(words) or text[cursor:].strip(): spans=[(None,None)]*len(words)
                    units=[list(re.finditer(r"\S+",word)) for word in words]
                    forms=words+[m.group() for group in units for m in group]
                    ids=self._form_ids(forms,converter)
                    code=[self.conn.execute("SELECT cvnss FROM form WHERE id=?",(ids[w],)).fetchone()[0] for w in words]
                    projected=" ".join(code)
                    self.conn.execute("INSERT INTO sentence VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (sid,did,ident,text,projected,row.get("text_origin","source"),digest(normalized(text)),
                         digest(normalized(projected)),ph,dumps(row.get("metadata",{})),len(words),sum(map(len,units)),row.get("boundary_kind",run["kind"])))
                    for i,(t,word,span,unit_group) in enumerate(zip(tokens,words,spans,units)):
                        cur=self.conn.execute("INSERT INTO token(sentence_id,position,upstream_id,form_id,start_cp,end_cp,metadata) VALUES(?,?,?,?,?,?,?)",
                            (sid,i,str(t.get("id",i+1)),ids[word],*span,dumps(t.get("metadata",{}))))
                        tid=cur.lastrowid
                        self.conn.executemany("INSERT INTO unit VALUES(?,?,?,?,?,?)",
                             [(tid,j,ids[m.group()],m.start(),m.end(),"B-W" if j==0 else "I-W") for j,m in enumerate(unit_group)])
                        self._add_labels(tid,rid,t.get("labels",[]))
                    counts["inserted"]+=1; counts["tokens"]+=len(words); counts["units"]+=sum(map(len,units))
        except BaseException:
            self.cache.clear(); self.labels.clear(); raise
        return counts

    def _add_labels(self,tid,rid,labels):
        seen=set()
        for a in labels:
            if a.get("value") in (None,"_"): continue
            key=(a["task"],a["scheme"])
            if key in seen: raise ValueError("Multiple labels per run/task/scheme")
            seen.add(key)
            lid=self._label(*key,a["value"])
            self.conn.execute("INSERT INTO annotation VALUES(?,?,?)",(tid,rid,lid))

    def lookup(self,query,representation="cvnss",limit=100):
        if representation not in {"cvnss","cqn"}: raise ValueError("Invalid representation")
        if not 1<=limit<=10000: raise ValueError("Invalid limit")
        return [dict(r) for r in self.conn.execute(f"""SELECT f.stable_key,f.cqn,f.cvnss,f.canonical_cqn,f.ambiguous,f.canonical_match,
            (SELECT count(*) FROM token t WHERE t.form_id=f.id) token_frequency,
            (SELECT count(*) FROM unit u WHERE u.form_id=f.id) unit_frequency
            FROM form f WHERE {representation}=? ORDER BY f.cqn LIMIT ?""",(query,limit))]

    def sentence(self,sid):
        r=self.conn.execute("""SELECT s.*,d.source_id,d.split,d.external_id AS source_document_id,d.license,d.attribution,d.url,d.rights_evidence
        FROM sentence s JOIN document d ON d.id=s.document_id WHERE s.id=?""",(sid,)).fetchone()
        if not r: raise KeyError(sid)
        out=dict(r); out["metadata"]=json.loads(out["metadata"])
        out["tokens"]=[]
        for t in self.conn.execute("""SELECT t.*,f.cqn,f.cvnss,f.stable_key,f.canonical_match,f.ambiguous
            FROM token t JOIN form f ON f.id=t.form_id WHERE sentence_id=? ORDER BY position""",(sid,)):
            token=dict(t); token["metadata"]=json.loads(token["metadata"])
            token["annotations"]=[dict(x) for x in self.conn.execute("""SELECT task,scheme,value,stable_key,run_id,kind,producer,version FROM token_labels
                           WHERE sentence_id=? AND position=? ORDER BY task,scheme,kind,run_id""",(sid,t["position"]))]
            token["units"]=[dict(x) for x in self.conn.execute("""SELECT u.position,u.ws,u.start_in_token,u.end_in_token,f.stable_key,f.cqn,f.cvnss,f.ambiguous
                          FROM unit u JOIN form f ON f.id=u.form_id WHERE token_id=? ORDER BY position""",(t["id"],))]
            out["tokens"].append(token)
        return out

    def iter_lls(self,split,source_id=None,limit=None,include_conflicts=False,public=False):
        if limit is not None and limit<1: raise ValueError("Limit must be positive")
        if split not in {"train","dev","test"}: raise ValueError("Explicit train/dev/test required")
        if include_conflicts: raise ValueError("Cross-split overlaps cannot be exported for LLS")
        conflict_cqn={r[0] for r in self.conn.execute("SELECT digest FROM split_conflicts WHERE view='CQN'")}
        conflict_cv={r[0] for r in self.conn.execute("SELECT digest FROM split_conflicts WHERE view='CVNSS'")}
        emitted=0
        seen_cqn=set();seen_cv=set()
        for r in self.conn.execute("""SELECT s.id,s.cqn_hash,s.cvnss_hash,src.approval FROM sentence s JOIN document d ON d.id=s.document_id
             JOIN source src ON src.id=d.source_id WHERE d.split=? AND (? IS NULL OR d.source_id=?) ORDER BY s.id""",(split,source_id,source_id)):
            if public and r["approval"]!="approved-redistribution": continue
            if r["cqn_hash"] in conflict_cqn or r["cvnss_hash"] in conflict_cv: continue
            if r["cqn_hash"] in seen_cqn or r["cvnss_hash"] in seen_cv: continue
            seen_cqn.add(r["cqn_hash"]);seen_cv.add(r["cvnss_hash"])
            item=self.sentence(r["id"])
            if item["metadata"].get("bio_issues"): continue
            item["schema_version"]=SCHEMA
            item["converter_sha256"]=SHA256
            for t in item["tokens"]:
                if public: t["annotations"]=[a for a in t["annotations"] if a["kind"]!="pseudo"]
                t["label_masks"]={task: int(any(a["task"]==task for a in t["annotations"])) for task in sorted(TASKS)}
                # Stable occurrence ID independent of SQLite ROWID.
                t["occurrence_id"]=stable("token",item["id"],t["position"])
            yield item
            emitted+=1
            if limit is not None and emitted>=limit: break

    def audit(self):
        select=lambda q:[dict(r) for r in self.conn.execute(q)]
        scalar=lambda q:self.conn.execute(q).fetchone()[0]
        tables=("source","document","sentence","form","token","unit","label","annotation","annotation_run")
        counts={t:scalar(f"SELECT count(*) FROM {t}") for t in tables}
        missing={task:scalar(f"""SELECT count(*) FROM token t WHERE NOT EXISTS(
         SELECT 1 FROM annotation a JOIN label l ON l.id=a.label_id WHERE a.token_id=t.id AND l.task='{task}')""") for task in sorted(TASKS)}
        bad_counts=scalar("""SELECT count(*) FROM sentence s WHERE token_count!=(SELECT count(*) FROM token t WHERE t.sentence_id=s.id) OR
          unit_count!=(SELECT count(*) FROM token t JOIN unit u ON u.token_id=t.id WHERE t.sentence_id=s.id)""")
        bad_spans=0
        for r in self.conn.execute("""SELECT s.text_cqn,f.cqn,t.start_cp,t.end_cp FROM token t JOIN sentence s ON t.sentence_id=s.id
                      JOIN form f ON f.id=t.form_id WHERE start_cp IS NOT NULL"""):
            bad_spans+=r["text_cqn"][r["start_cp"]:r["end_cp"]]!=r["cqn"]
        bio_issues=sum(bool(json.loads(r[0]).get("bio_issues")) for r in self.conn.execute("SELECT metadata FROM sentence"))
        result={"schema":SCHEMA,"bio_issue_sentences":bio_issues,"converter_sha256":SHA256,"counts":counts,"missing_labels":missing,
         "split_counts":select("""SELECT d.split,count(*) sentences,sum(s.token_count) tokens,sum(s.unit_count) units FROM sentence s JOIN document d ON s.document_id=d.id GROUP BY d.split"""),
         "label_coverage":select("""SELECT l.task,l.scheme,r.kind,count(*) labels,count(DISTINCT l.value) classes FROM annotation a JOIN label l ON a.label_id=l.id JOIN annotation_run r ON r.id=a.run_id GROUP BY l.task,l.scheme,r.kind"""),
         "unique_token_forms":scalar("SELECT count(DISTINCT form_id) FROM token"),
         "unique_unit_forms":scalar("SELECT count(DISTINCT form_id) FROM unit"),
         "boundary_kinds":select("SELECT boundary_kind,count(*) sentences,sum(token_count) tokens FROM sentence GROUP BY boundary_kind"),
         "collision_codes":scalar("SELECT count(*) FROM (SELECT cvnss FROM form GROUP BY cvnss HAVING count(*)>1)"),
         "noncanonical_forms":scalar("SELECT count(*) FROM form WHERE canonical_match=0"),
         "ambiguous_forms":scalar("SELECT count(*) FROM form WHERE ambiguous=1"),
         "split_conflicts":select("SELECT view,count(*) AS hashes FROM split_conflicts GROUP BY view"),
         "offsets_missing":scalar("SELECT count(*) FROM token WHERE start_cp IS NULL"),"bad_span_count":bad_spans,
         "count_mismatches":bad_counts,"foreign_key_violations":len(select("PRAGMA foreign_key_check")),
         "integrity_check":scalar("PRAGMA integrity_check")}
        result["structural_pass"]=result["integrity_check"]=="ok" and not any(result[k] for k in ("foreign_key_violations","count_mismatches","bad_span_count"))
        return result
