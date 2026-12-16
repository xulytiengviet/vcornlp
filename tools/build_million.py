"""Resumable 1M target: verify manifest files, ingest shards, audit exact unique count.
No silent data generation or duplicate inflation. No downloads or license grants.
"""
import argparse
import json
import hashlib
import gzip
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from vcornlp.taskbank import TaskBank,TextConverter,vcor_rows,ud_rows,squad_rows,TARGET
from vcornlp.adapters import sha256_file,jsonl

def read(name):return json.loads((ROOT/"registry"/name).read_text(encoding="utf-8"))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",required=True,type=Path);p.add_argument("--converter",required=True)
    p.add_argument("--vcorplus-root",type=Path,required=True,help="Directory data/v1 from pinned Vcorplus revision")
    p.add_argument("--ud-dir",type=Path,required=True)
    p.add_argument("--extra-input",type=Path,help="Authorized sentence JSONL (one true source sentence per row)")
    p.add_argument("--extra-source",type=Path,help="Reviewed source terms, version, rights and allowlist")
    p.add_argument("--extra-sha256",help="Reviewed extra file SHA-256")
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--require-million",action="store_true")
    a=p.parse_args()
    v=read("task-vcorplus-lock.json");u=read("seed-lock.json")["ud_vtb"]
    if bool(a.extra_input)!=bool(a.extra_source) or bool(a.extra_input)!=bool(a.extra_sha256):p.error("Extra input requires reviewed manifest and SHA-256")
    if a.extra_input and sha256_file(a.extra_input)!=a.extra_sha256:p.error("Extra input hash mismatch")
    # Validate every source artifact before writing. Each shard import is a transaction
    # and recorded in import_batch so an interruption resumes safely.
    for f in v["files"]:
        path=a.vcorplus_root/f["path"]
        if path.stat().st_size!=f["bytes"] or sha256_file(path)!=f["sha256"]:p.error(f"Vcorplus mismatch: {path}")
        with gzip.open(path,"rb") as raw:
            h=hashlib.sha256(); count=0
            for line in raw:h.update(line);count+=1
        if h.hexdigest()!=f["jsonl_sha256"] or count!=f["rows"]:p.error(f"Vcorplus uncompressed manifest mismatch: {path}")
    for split,f in u["files"].items():
        if sha256_file(a.ud_dir/f["path"])!=f["sha256"]:p.error(f"UD mismatch: {split}")
    with TaskBank(a.db,create=True) as b,TextConverter(a.converter) as c:
        for split,f in u["files"].items():
            count=b.import_corpus(read("task-ud-vtb.json"),ud_rows(a.ud_dir/f["path"],split),c,f["sha256"])
            if count["rows"]!=f["sentences"]:raise ValueError("UD input counts differ from pinned stats")
            print(split,count,flush=True)
        for f in v["files"]:
            path=a.vcorplus_root/f["path"]
            s=f["path"].split("/")[0]
            result=b.import_corpus(read("task-vcorplus.json"),vcor_rows(path,s),c,f["sha256"])
            print(f["path"],result,flush=True)
        if a.extra_input:
            source=json.loads(a.extra_source.read_text(encoding="utf-8"))
            print(b.import_corpus(source,jsonl(a.extra_input),c,a.extra_sha256),flush=True)
        r=b.audit()
    a.report.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(r,ensure_ascii=False,indent=2))
    if not r["structural_pass"] or (a.require_million and not r["million_target_pass"]):raise SystemExit(1)
if __name__=="__main__":main()
