import argparse
import json
from pathlib import Path
from . import Database,Converter
from .adapters import conllu,tagged,vcorplus,jsonl,sha256_file
from .teacher import label_aligned
from .lls import project

def print_json(val): print(json.dumps(val,ensure_ascii=False,indent=2))
def positive(n):
    n=int(n)
    if n<1: raise argparse.ArgumentTypeError("must be positive")
    return n

def main():
    p=argparse.ArgumentParser(prog="vcornlp")
    p.add_argument("--db",required=True)
    subs=p.add_subparsers(dest="cmd",required=True)
    subs.add_parser("init")
    imp=subs.add_parser("import")
    imp.add_argument("input")
    imp.add_argument("--format",choices=["conllu","tagged","vcorplus","jsonl"],required=True)
    imp.add_argument("--split",choices=["train","dev","test","validation","unsplit"],required=True)
    imp.add_argument("--source",required=True,help="Reviewed source JSON (includes run, rights and revision)")
    imp.add_argument("--converter",required=True)
    imp.add_argument("--sha256",required=True,help="Expected SHA-256 of actual input file")
    imp.add_argument("--columns",default="word,pos,chunk,ner")
    imp.add_argument("--separator",choices=["tab","whitespace"],default="tab")
    imp.add_argument("--scheme",default="VLSP")
    imp.add_argument("--limit",type=positive)
    look=subs.add_parser("lookup")
    look.add_argument("query")
    look.add_argument("--representation",choices=["cvnss","cqn"],default="cvnss")
    look.add_argument("--limit",type=positive,default=100)
    exp=subs.add_parser("export")
    exp.add_argument("--split",choices=["train","dev","test"],required=True)
    exp.add_argument("--source-id")
    exp.add_argument("--output",required=True)
    exp.add_argument("--limit",type=positive)
    exp.add_argument("--profile",help="JSON task scheme + permitted annotation kinds")
    exp.add_argument("--representation",choices=["cvnss","cqn"],default="cvnss")
    exp.add_argument("--public",action="store_true",help="Exclude sources approved only for local use")
    aud=subs.add_parser("audit")
    aud.add_argument("--output")
    sent=subs.add_parser("sentence")
    sent.add_argument("id")
    teacher=subs.add_parser("teacher")
    teacher.add_argument("--source-id",required=True)
    teacher.add_argument("--model-version",required=True)
    teacher.add_argument("--limit",type=positive)
    a=p.parse_args()
    if a.cmd=="init":
        with Database(a.db,create=True) as db: print_json({"schema":1,"db":a.db})
        return
    with Database(a.db) as db:
        if a.cmd=="import":
            import itertools
            if sha256_file(a.input)!=a.sha256: p.error("Input SHA-256 mismatch")
            manifest=json.loads(Path(a.source).read_text(encoding="utf-8"))
            run=manifest["run"]
            source=manifest["source"]
            if a.format=="conllu":
                rows=conllu(a.input,a.split)
            elif a.format=="tagged":
                rows=tagged(a.input,a.split,a.scheme,a.columns,a.separator,run["kind"])
            elif a.format=="vcorplus":
                rows=vcorplus(a.input,a.split)
            else:
                rows=jsonl(a.input)
            def verified():
                for r in rows:
                    if r["split"]!=a.split: raise ValueError("Unexpected input split")
                    yield {**r,"metadata":{**r.get("metadata",{}),"input_sha256":a.sha256}}
            stream=verified()
            with Converter(a.converter) as converter:
                print_json(db.ingest(source,itertools.islice(stream,a.limit) if a.limit else stream,converter,run))
        elif a.cmd=="lookup": print_json(db.lookup(a.query,a.representation,a.limit))
        elif a.cmd=="sentence": print_json(db.sentence(a.id))
        elif a.cmd=="teacher": print_json(label_aligned(db,a.source_id,a.model_version,a.limit))
        elif a.cmd=="audit":
            r=db.audit()
            if a.output: Path(a.output).write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            print_json(r)
            if not r["structural_pass"]: raise SystemExit(1)
        else:
            path=Path(a.output)
            tmp=path.with_name(path.name+".tmp")
            count=0
            profile=json.loads(Path(a.profile).read_text(encoding="utf-8")) if a.profile else None
            try:
                with tmp.open("w",encoding="utf-8") as f:
                    for row in db.iter_lls(a.split,a.source_id,a.limit,public=a.public):
                        if profile: row=project(row,profile,a.representation)
                        f.write(json.dumps(row,ensure_ascii=False)+"\n");count+=1
                tmp.replace(path)
            finally: tmp.unlink(missing_ok=True)
            print_json({"exported":count,"split":a.split,"file":str(path)})

if __name__=="__main__": main()
