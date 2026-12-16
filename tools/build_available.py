"""Resumable locked-shard import; verify compressed and decompressed SHA and input count.
Import only files actually present. Optional wait allows downloading shards concurrently.
Never counts generated text or blindly claims target completion.
"""
import argparse,gzip,hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from vcornlp.taskbank import TaskBank,TextConverter,vcor_rows
from vcornlp.adapters import sha256_file
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",required=True);p.add_argument("--root",required=True,type=Path)
    p.add_argument("--converter",required=True);p.add_argument("--wait-seconds",type=int,default=0)
    p.add_argument("--report",required=True,type=Path);p.add_argument("--min-unique",type=int,default=600000)
    a=p.parse_args();lock=json.loads((ROOT/"registry/task-vcorplus-lock.json").read_text());src=json.loads((ROOT/"registry/task-vcorplus.json").read_text());deadline=time.monotonic()+a.wait_seconds
    pending={f["path"]:f for f in lock["files"]}; imports=[]
    with TaskBank(a.db,create=True) as b,TextConverter(a.converter) as c:
        b.db.execute("PRAGMA journal_mode=WAL");b.db.execute("PRAGMA synchronous=NORMAL")
        b.db.execute("PRAGMA cache_size=-262144");b.db.execute("PRAGMA temp_store=MEMORY")
        while pending:
            progress=False
            for rel,f in list(pending.items()):
                path=a.root/rel
                if not path.is_file():continue
                if path.stat().st_size!=f["bytes"] or sha256_file(path)!=f["sha256"]:raise ValueError(f"Hash/size mismatch: {rel}")
                h=hashlib.sha256();count=0
                with gzip.open(path,"rb") as raw:
                    for line in raw:h.update(line);count+=1
                if count!=f["rows"] or h.hexdigest()!=f["jsonl_sha256"]:raise ValueError(f"Decompressed mismatch: {rel}")
                r=b.import_corpus(src,vcor_rows(path,rel.split("/")[0]),c,f["sha256"])
                imports.append({"path":rel,**r});del pending[rel];progress=True
                print(json.dumps({"shards":len(imports),"path":rel,**r}),flush=True)
            if not pending or time.monotonic()>deadline:break
            if not progress:time.sleep(2)
        report=b.audit();report["verified_shards"]=len(imports);report["source_shards"]=len(lock["files"]);report["missing_shards"]=list(pending);report["target_600k_pass"]=report["structural_pass"] and report["usable_unique_corpus_sentences"]>=a.min_unique
        a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
        print(json.dumps(report,ensure_ascii=False),flush=True)
        b.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    if not report["target_600k_pass"]:raise SystemExit(1)
if __name__=="__main__":main()
