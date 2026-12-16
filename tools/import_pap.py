"""Import PAP_NER from exact pinned Git blobs; retain all original columns."""
import argparse,hashlib,json,sys
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from vcornlp.taskbank import TaskBank,TextConverter,ud_rows
from vcornlp.adapters import sha256_file

FILES={"train":(64502223,"2003b35bc61562653180c0cf46353d25800cd738"),"dev":(5065759,"f5f310bad4bd2eefca52efc1ff71f3c6f8598c62"),"test":(5031951,"41656dd190722ca50ce304db685976e31c821b5c")}
SOURCE={"id":"pap-ner@c530fa2e","revision":"c530fa2e45c8217450cd7ea57a06ca3200fc4341","url":"https://doi.org/10.5281/zenodo.18044019","license":"CC-BY-4.0","attribution":"PAP_NER, Dinh-Dien La, Tien-Bang Tran, Ngoc-Huy Du, Ngoc-Hung Dang, Trung-Nghia Phung, Van-Khanh Tran (2026), DOI 10.1371/journal.pone.0353166; data DOI 10.5281/zenodo.18044019; GitHub mirror nghiemmmm/PhoBERT-Legal-NER.","evidence":"PAP_NER release CC BY 4.0; exact GitHub dataset blobs matched; preserve supplied annotations, not independently gold-certified.","approval":"redistribution","scope":"train-eval"}
def rows(p,split,counts):
    def emit(tokens,line):
        counts["source_sentences"]+=1
        if any(len(t)!=5 for t in tokens):counts["malformed"]+=1;return
        words=[t[0] for t in tokens]
        if len(words)<2 or not any(c.isalpha() for w in words for c in w):counts["short_or_nonlexical"]+=1;return
        text=" ".join(w.replace("_"," ") for w in words)
        counts["imported"]+=1
        counts["token_rows"]+=len(tokens)
        return {"id":f"{split}:{line}","doc_id":f"{split}:{line}","split":split,"text":text,"text_origin":"reconstructed-from-PAP_NER-token-rows","provenance":{"source_line":line,"document_id_known":False,"columns":["token","pos","chunk","ner","raw_col5"],"annotation_rows":tokens}}
    tokens=[];start=1
    with p.open(encoding="utf-8") as f:
        for i,line in enumerate(f,1):
            if not line.strip():
                if tokens:
                    r=emit(tokens,start)
                    if r:yield r
                    tokens=[]
                continue
            if not tokens:start=i
            tokens.append(line.split())
    if tokens:
        r=emit(tokens,start)
        if r:yield r

def main():
    p=argparse.ArgumentParser();p.add_argument("--db",required=True);p.add_argument("--input",type=Path,required=True);p.add_argument("--converter",required=True);p.add_argument("--lock",type=Path,required=True);p.add_argument("--ud-dir",type=Path);a=p.parse_args()
    lock={"source":SOURCE,"github_repository":"nghiemmmm/PhoBERT-Legal-NER","files":{}}
    for s,(n,sha) in FILES.items():
        f=a.input/f"{s}_data.txt";raw=f.read_bytes()
        checked=hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
        if len(raw)!=n or checked!=sha:raise ValueError("Git blob mismatch: "+s)
        lock["files"][s]={"bytes":n,"git_blob_sha1":sha,"sha256":hashlib.sha256(raw).hexdigest(),"path":f"Dataset/{s}_data.txt"}
    with TaskBank(a.db,create=True) as b,TextConverter(a.converter) as c:
        b.db.execute("PRAGMA cache_size=-131072")
        if a.ud_dir:
            ud=json.loads((ROOT/"registry/task-ud-vtb.json").read_text())
            for s,f in json.loads((ROOT/"registry/seed-lock.json").read_text())["ud_vtb"]["files"].items():
                q=a.ud_dir/f["path"]
                if sha256_file(q)!=f["sha256"]:raise ValueError("UD SHA mismatch")
                print("UD",s,b.import_corpus(ud,ud_rows(q,s),c,f["sha256"]),flush=True)
        for s,item in lock["files"].items():
            q=a.input/f"{s}_data.txt";counts=Counter()
            result=b.import_corpus(SOURCE,rows(q,s,counts),c,item["sha256"])
            item["import"]=result;item["statistics"]=dict(counts)
            print(s,result,dict(counts),flush=True)
        lock["converter_audit"]=c.audit
    a.lock.write_text(json.dumps(lock,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":main()
