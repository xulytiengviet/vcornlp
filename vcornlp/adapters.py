"""Streaming readers for the annotation conventions supported by this SDK."""
import gzip
import hashlib
import json
import re
from pathlib import Path

def open_text(path):
    path=Path(path)
    return gzip.open(path,"rt",encoding="utf-8",newline="") if path.suffix==".gz" else path.open(encoding="utf-8",newline="")

def sha256_file(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def jsonl(path):
    with open_text(path) as f:
        for no,line in enumerate(f,1):
            if line.strip():
                try: row=json.loads(line)
                except ValueError as e: raise ValueError(f"{path}:{no}: {e}") from e
                if not isinstance(row,dict): raise ValueError(f"{path}:{no}: expected object")
                yield row

def blocks(path):
    with open_text(path) as f:
        block=[]
        for line in f:
            line=line.rstrip("\r\n")
            if not line.strip():
                if block: yield block;block=[]
            else: block.append(line)
        if block: yield block

def label(task,scheme,value):
    return {"task":task,"scheme":scheme,"value":value}

def conllu(path,split):
    doc_id=None
    for i,block in enumerate(blocks(path)):
        comments={};tokens=[];special=[]
        for line in block:
            if line.startswith("#"):
                key,sep,value=line[1:].partition("=")
                if sep: comments[key.strip()]=value.strip()
                continue
            fields=line.split("\t")
            if len(fields)!=10: raise ValueError("Expected ten CoNLL-U columns")
            if not fields[0].isdigit():
                # Multiword range or empty node: preserve row verbatim as metadata.
                if not re.fullmatch(r"\d+[-.]\d+",fields[0]): raise ValueError("Invalid CoNLL-U ID")
                special.append(fields);continue
            n,form,lemma,upos,xpos,feats,head,rel,deps,misc=fields
            labels=[label("POS","UD-UPOS-v2",upos),label("XPOS","VTB-XPOS",xpos),label("DEPREL","UD-DEPREL-v2",rel)]
            tokens.append({"id":n,"form":form,"labels":labels,"metadata":{"lemma":lemma,"feats":feats,"head":head,"deprel":rel,"deps":deps,"misc":misc,"conllu":fields}})
        if not tokens: raise ValueError("Empty CoNLL-U sentence")
        if [int(t["id"]) for t in tokens]!=list(range(1,len(tokens)+1)): raise ValueError("Non-contiguous CoNLL-U syntactic words")
        for t in tokens:
            head=t["metadata"]["head"]
            if head!="_" and (not head.isdigit() or int(head)>len(tokens)): raise ValueError("Invalid HEAD")
        ident=comments.get("sent_id",f"{split}:{i+1}")
        doc_id=comments.get("newdoc id",doc_id)
        yield {"id":ident,"doc_id":doc_id or f"sentence:{split}:{ident}","split":split,
            "text":comments.get("text"," ".join(t["form"] for t in tokens)),
            "text_origin":"source" if "text" in comments else "reconstructed-conllu",
            "tokens":tokens,"boundary_kind":"converted-manual",
            "metadata":{"comments":comments,"special_rows":special,"document_id_known":doc_id is not None}}

def tagged(path,split,scheme="VLSP",columns="word,pos,chunk,ner",separator="tab",kind="gold"):
    cols=columns.split(",")
    if len(set(cols))!=len(cols) or cols[0]!="word" or any(c not in {"word","pos","xpos","chunk","ner","extra"} for c in cols):
        raise ValueError("Invalid column profile")
    bio_tasks={"chunk","ner"}
    for i,block in enumerate(blocks(path)):
        tokens=[];previous={k:"O" for k in bio_tasks};invalid=[]
        for line in block:
            if line.startswith("#"): continue
            cells=line.split("\t") if separator=="tab" else line.split()
            if len(cells)!=len(cols): raise ValueError("Tagged column count mismatch")
            v=dict(zip(cols,cells))
            raw=v["word"]
            # Spaces are native word boundaries; underscores in serialized formats
            # must be converted by an explicit upstream adapter, never silently.
            t={"form":raw,"labels":[],"metadata":{"upstream_columns":v}}
            for task in ("pos","xpos","chunk","ner"):
                if task not in v or v[task]=="_": continue
                value=v[task]
                if task in bio_tasks:
                    if value!="O" and not re.fullmatch(r"[BI]-.+",value):
                        raise ValueError(f"Non-BIO label {value!r}; use an explicit mapping")
                    if value.startswith("I-") and previous[task] not in {"B-"+value[2:],value}: invalid.append({"position":len(tokens),"task":task,"value":value})
                    previous[task]=value
                t["labels"].append(label(task.upper(),scheme+"-"+task.upper(),value))
            tokens.append(t)
        if not tokens: continue
        ident=f"{split}:{i+1}"
        yield {"id":ident,"doc_id":ident,"split":split,"text":" ".join(t["form"] for t in tokens),
               "text_origin":"reconstructed-tagged","tokens":tokens,"boundary_kind":kind,"metadata":{"bio_issues":invalid,"document_id_known":False}}

def vcorplus(path,split):
    for row in jsonl(path):
        raw=row["text"]
        if hashlib.sha256(raw.encode("utf-8")).hexdigest()!=row["id"]: raise ValueError("Vcorplus source text hash mismatch")
        if row["split"]!=split: raise ValueError("Vcorplus split mismatch")
        sentences=row["segmented"].splitlines()
        if not sentences: raise ValueError("Vcorplus missing segmentation")
        for i,sentence in enumerate(sentences):
            words=sentence.split()
            if not words: raise ValueError("Empty segmented sentence")
            tokens=[{"form":w.replace("_"," "),"labels":[],"metadata":{"original_segmented":w}} for w in words]
            # Upstream retains document paragraph raw text, not raw offsets for each sentence.
            # Keep that original paragraph explicitly separate from reconstructed token text.
            yield {"id":f"{row['id']}:{i}","doc_id":str(row["doc_id"]),"split":split,
                   "text":" ".join(t["form"] for t in tokens),"text_origin":"reconstructed-vncorenlp",
                   "boundary_kind":"pseudo","tokens":tokens,"license":row["license"],
                   "metadata":{"upstream_record_id":row["id"],"upstream_part":row["part"],
                               "upstream_sentence_index":i,"upstream_source":row["source"],"upstream_text":raw,
                               "upstream_url":row["url"],"upstream_attribution":row["attribution"],"upstream_segmented":sentence}}
