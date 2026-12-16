"""100 authored FAQs x 3 representations: operational retrieval, not factual gold."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from vcornlp.taskbank import TaskBank
from vcornlp.converter import SHA256

def main():
 p=argparse.ArgumentParser();p.add_argument("--db",required=True);p.add_argument("--report",type=Path,required=True);a=p.parse_args()
 with TaskBank(a.db) as b:
  rows=[r for r in b.questions("train") if r["task"]=="general" and r["review_waiver"]]
  assert len(rows)==100,len(rows)
  hits={"cqn":0,"plain":0,"cvnss":0};fails=[]
  for r in rows:
   for k,mode in [("cqn","cqn"),("plain","cqn"),("cvnss","cvnss")]:
    got=b.answer(r["question_"+k],mode)
    ok=got["status"]=="matched" and got["answer"]==r["answers"][0]["text"] and got["answer_cvnss"]==r["answers"][0]["cvnss"]
    hits[k]+=ok
    if not ok:fails.append({"id":r["stable_id"],"mode":k})
  r={"faq_count":len(rows),"mode_pass":hits,"total_tests":300,"total_pass":sum(hits.values()),"abstain_unseen":b.answer("Câu hỏi kiểm tra hoàn toàn không có trong kho xyz123?")["status"]=="abstain","cvnss_converter_sha256":SHA256,"test_kind":"exact operational retrieval regression; authored local fixtures, not independent QA accuracy or factual verification","failed":fails}
  a.report.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n");print(r)
  if fails or not r["abstain_unseen"]:sys.exit(1)
if __name__=="__main__":main()
