"""Build verified seed from files checked out separately, no network or hidden downloads."""
import argparse
import json
from pathlib import Path
import sys
import itertools
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from vcornlp import Database,Converter
from vcornlp.adapters import conllu,vcorplus,sha256_file

def manifest(name): return json.loads((ROOT/"registry"/name).read_text(encoding="utf-8"))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",required=True,type=Path)
    p.add_argument("--ud-dir",required=True,type=Path)
    p.add_argument("--vcorplus-shard",type=Path)
    p.add_argument("--converter",required=True)
    p.add_argument("--report",type=Path)
    a=p.parse_args()
    lock=manifest("seed-lock.json")
    paths={s:a.ud_dir/info["path"] for s,info in lock["ud_vtb"]["files"].items()}
    for s,path in paths.items():
        if sha256_file(path)!=lock["ud_vtb"]["files"][s]["sha256"]: p.error(f"UD {s} hash mismatch")
    if a.vcorplus_shard and sha256_file(a.vcorplus_shard)!=lock["vcorplus"]["sha256"]: p.error("Vcorplus hash mismatch")
    if a.db.exists(): p.error("Output exists; use a new DB path")
    tmp=a.db.with_name(a.db.name+".building")
    if tmp.exists(): p.error("Temporary database exists; inspect it before retry")
    m=manifest("ud-vtb.json")
    try:
        with Database(tmp,create=True) as db, Converter(a.converter) as c:
            for split,path in paths.items():
                expected=lock["ud_vtb"]["files"][split]
                def stream():
                    for row in conllu(path,split):
                        yield {**row,"metadata":{**row["metadata"],"input_sha256":expected["sha256"]}}
                counts=db.ingest(m["source"],stream(),c,m["run"])
                if counts["inserted"]!=expected["sentences"] or counts["tokens"]!=expected["tokens"]:
                    raise ValueError("UD counts differ from locked files")
                print(split,counts)
            if a.vcorplus_shard:
                m=manifest("vcorplus.example.json")
                v=lock["vcorplus"]
                def rows():
                    for row in itertools.islice(vcorplus(a.vcorplus_shard,v["split"]),v["limit_sentences"]):
                        yield {**row,"metadata":{**row["metadata"],"input_sha256":v["sha256"]}}
                counts=db.ingest(m["source"],rows(),c,m["run"])
                if counts["inserted"]!=v["limit_sentences"]: raise ValueError("Incomplete Vcorplus sample")
                print("vcorplus",counts)
            audit=db.audit()
            if not audit["structural_pass"]: raise ValueError("Structural audit failed")
        tmp.replace(a.db)
    finally: tmp.unlink(missing_ok=True)
    if a.report: a.report.write_text(json.dumps(audit,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(audit,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
