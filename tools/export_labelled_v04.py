"""Stream token-aligned CVNSS4.0 supervised records; preserve scheme and split."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from vcornlp.taskbank import TaskBank,TextConverter
from vcornlp.annotation import annotations

def bio_ok(tokens):
    prev={"chunk":"O","ner":"O"}
    for t in tokens:
        for k in prev:
            label=t.get(k)
            if label is None:continue
            if label.startswith("I-") and prev[k] not in (label,"B-"+label[2:]):return False
            prev[k]=label
    return True

def main():
 p=argparse.ArgumentParser();p.add_argument("--db",required=True);p.add_argument("--converter",required=True);p.add_argument("--split",choices=["train","dev","test"],required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--public",action="store_true");p.add_argument("--limit",type=int);a=p.parse_args()
 count=0;invalid=0;missing=0
 tmp=a.output.with_name(a.output.name+".tmp")
 try:
  with TaskBank(a.db) as b,TextConverter(a.converter) as c,tmp.open("w",encoding="utf-8") as f:
   for r in b.sentences(a.split,public=a.public):
    if not r["source_id"].startswith(("pap-ner","ud-vtb")):continue
    data=annotations(b,r["occurrence_id"],c)
    if not data["tokens"]:missing+=1;continue
    if not bio_ok(data["tokens"]):invalid+=1;continue
    data.update({"id":r["text_sha"],"split":a.split,"license":r["license"],"attribution":r["attribution"],"source_url":r["url"],"source_doc":r["doc_id"],"annotation_origin":"upstream supplied; no inferred tags"})
    f.write(json.dumps(data,ensure_ascii=False)+"\n");count+=1
    if a.limit and count>=a.limit:break
  tmp.replace(a.output)
 finally:tmp.unlink(missing_ok=True)
 print(json.dumps({"records":count,"invalid_bio_skipped":invalid,"missing_annotations_skipped":missing,"split":a.split,"public_only":a.public}))
if __name__=="__main__":main()
