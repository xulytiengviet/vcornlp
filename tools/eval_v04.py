"""Full independent benchmark and separately calibrated selective confidence."""
import argparse,json,sys,time,multiprocessing as mp
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from vcornlp.taskbank import TaskBank
from vcornlp.context_restore import ContextRestorer,unigram_oracle_ceiling
from vcornlp.restore import evaluate,words
from vcornlp.confidence import scored
from vcornlp.adapters import sha256_file
MODEL=None
MODES={"unigram":False,"bigram_viterbi":"bigram","context_viterbi":True}
THRESHOLDS=[0,.25,.5,1,1.5,2,3,4,5,6,8,10,12,16]
def worker(x):
 mode,rows=x
 return mode,evaluate(MODEL,rows,MODES[mode])
def selective(rows,mode,thresholds):
 totals={t:Counter() for t in thresholds}
 for r in rows:
  assert r["split"] in ("test","dev")
  outcomes=scored(MODEL,r["input"],mode)
  gold=[m.group() for m in words(r["target_cqn"])]
  if len(outcomes)!=len(gold):
   for c in totals.values():c["total"]+=len(gold);c["misaligned_abstained_units"]+=len(gold);c["misaligned_abstained_sentences"]+=1
   continue
  for (pred,margin),truth in zip(outcomes,gold):
   for t,c in totals.items():
    c["total"]+=1
    if margin>=t:
     c["accepted"]+=1;c["correct"]+=pred==truth
 return {t:{**dict(c),"coverage":c["accepted"]/c["total"],"accuracy":c["correct"]/c["accepted"] if c["accepted"] else 0.,"correct_over_all":c["correct"]/c["total"]} for t,c in totals.items()}
def main():
 global MODEL
 p=argparse.ArgumentParser();p.add_argument("--db",required=True);p.add_argument("--model",required=True);p.add_argument("--report",type=Path,required=True);p.add_argument("--jobs",type=int,default=6);p.add_argument("--selective-only",action="store_true");a=p.parse_args()
 MODEL=ContextRestorer.load(a.model);print("LOADED",flush=True)
 with TaskBank(a.db) as b:
  b.db.execute("PRAGMA cache_size=-131072")
  dev=list(b.restoration("dev"));test=list(b.restoration("test"))
 report={"model_sha256":sha256_file(a.model),"method":"frozen train-only model; context weights chosen on dev, no test tuning"}
 if a.selective_only:
  report=json.loads(a.report.read_text())
  if report["model_sha256"]!=sha256_file(a.model):raise ValueError("Report/model mismatch")
 for label,data in ([] if a.selective_only else [("expanded_test",test),("ud_test",[r for r in test if r["source_id"].startswith("ud-vtb")]),("pap_test",[r for r in test if r["source_id"].startswith("pap-ner")])]):
  if not data:continue
  totals={m:Counter() for m in MODES};jobs=min(a.jobs,8)
  with mp.get_context("fork").Pool(jobs) as pool:
   for mode,r in pool.imap_unordered(worker,[(m,data[i::jobs]) for m in MODES for i in range(jobs)]):
    totals[mode].update({k:r.get(k,0) for k in ("sentences","sentence_correct","units","unknown_units","unit_correct","unit_count_mismatches")})
  result={m:{**dict(c),"unit_accuracy":c["unit_correct"]/c["units"],"sentence_exact":c["sentence_correct"]/c["sentences"],"unknown_rate":c["unknown_units"]/c["units"]} for m,c in totals.items()}
  result["oracle_unigram"]=unigram_oracle_ceiling(data);report[label]=result
  print(label,json.dumps(result,ensure_ascii=False),flush=True)
  a.report.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
 def sample(rows,n):return rows[::max(1,len(rows)//n)][:n]
 dr,tr=sample(dev,1500),sample(test,2000)
 report["selective"]={"dev_sentences":len(dr),"test_sentences":len(tr),"calibration_target":.985,"note":"separate sampled metric; abstentions reduce coverage; every unit in misaligned sentences abstained and counted in denominator; not full test accuracy"}
 for mode in ["unigram","viterbi"]:
  cal=selective(dr,mode,THRESHOLDS)
  eligible=[t for t,r in cal.items() if r["accuracy"]>=.985 and r["accepted"]>=100]
  if eligible:
   t=max(eligible,key=lambda t:cal[t]["coverage"]);report["selective"][mode]={"threshold":t,"dev":cal[t],"heldout_test":selective(tr,mode,[t])[t]}
  else:report["selective"][mode]={"threshold":None,"reason":"No threshold meets calibration target at minimum support"}
  print("SELECTIVE",mode,report["selective"][mode],flush=True)
  a.report.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
 report["full_test_both_over_98"]=all(report["expanded_test"][m]["unit_accuracy"]>.98 for m in ["unigram","context_viterbi"])
 a.report.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
if __name__=="__main__":main()
