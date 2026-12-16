"""Complete the local taskbank and run an exact, independent integrity audit."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from vcornlp.taskbank import TaskBank,TextConverter,squad_rows
from vcornlp.adapters import jsonl,sha256_file
from merge_pap import merge

def main():
 p=argparse.ArgumentParser();p.add_argument("--db",required=True);p.add_argument("--public-db",required=True);p.add_argument("--converter",required=True);p.add_argument("--checkpoint",type=Path,required=True);p.add_argument("--extra-faq",type=Path,required=True);p.add_argument("--report",type=Path,required=True);a=p.parse_args()
 merge(a.db,a.public_db)
 def source(name):return json.loads((ROOT/"registry"/name).read_text())
 with TaskBank(a.db) as b,TextConverter(a.converter) as c:
  b.db.execute("PRAGMA cache_size=-131072")
  for q,m,format_ in [(a.checkpoint/"xquad.vi.json","task-xquad.json","squad"),(a.checkpoint/"qa-smoke.jsonl","task-qa-smoke.json","qa"),(a.extra_faq,"task-faq100-extension.json","qa")]:
   src=source(m);print("QA",q.name,b.import_qa(src,squad_rows(q,"test",src["id"]) if format_=="squad" else jsonl(q),c,sha256_file(q)),flush=True)
  print("RELEASE",b.release_faq100(),flush=True)
  r=b.audit();r["converter_audit"]=c.audit
  r["sources"]=[dict(x) for x in b.db.execute("SELECT d.source_id,d.split,count(*) AS rows FROM occurrence o JOIN doc d ON d.id=o.doc_id WHERE o.role='corpus' GROUP BY d.source_id,d.split")]
  a.report.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
  print(json.dumps(r,ensure_ascii=False),flush=True)
  if not r["structural_pass"] or not r["million_target_pass"]:sys.exit(1)
if __name__=="__main__":main()
