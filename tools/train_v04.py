"""Train fresh on clean v0.4 train; select weights on dev; evaluate held-out separately."""
import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from vcornlp.taskbank import TaskBank
from vcornlp.restore import evaluate
from vcornlp.context_restore import ContextRestorer
from vcornlp.adapters import sha256_file

def main():
 p=argparse.ArgumentParser();p.add_argument("--db",required=True);p.add_argument("--model",required=True);p.add_argument("--report",type=Path,required=True);p.add_argument("--dev-sample",type=int,default=1200);a=p.parse_args()
 begin=time.monotonic()
 model=ContextRestorer()
 with TaskBank(a.db) as b:
  b.db.execute("PRAGMA cache_size=-131072")
  def training():
   for n,r in enumerate(b.sentences("train"),1):
    if n%100000==0:print("TRAIN",n,flush=True)
    yield r
  n=model.fit(training(),ambiguous=None)
  print("TRAIN COMPLETE",n,len(model.uni),len(model.tri),flush=True)
  dev=list(b.restoration("dev"));sample=dev[::max(1,len(dev)//a.dev_sample)][:a.dev_sample]
  tune=[]
  for cw,tw in [(0.,0.),(.35,.5),(.65,.8),(1.,1.),(.75,0.),(.35,1.2),(.85,1.6),(1.3,1.5)]:
   model.cw=cw;model.tw=tw
   r=evaluate(model,sample,True);tune.append({"context_weight":cw,"trigram_weight":tw,"unit_accuracy":r["unit_accuracy"]});print("DEV",tune[-1],flush=True)
  best=max(tune,key=lambda x:x["unit_accuracy"]);model.cw=best["context_weight"];model.tw=best["trigram_weight"]
  model.save(a.model)
  result={"training_sentences":n,"unigram_types":len(model.uni),"bigram_types":sum(map(len,model.bi.values())),"context_trigrams":len(model.tri),"dev_sample":len(sample),"dev_tuning":tune,"chosen":best,"seconds":time.monotonic()-begin,"model_sha256":sha256_file(a.model),"model_bytes":Path(a.model).stat().st_size,"scope":"fresh train-only; all trigram candidates supported by train; dev-only tuning, no test tuning"}
  a.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
  print(result,flush=True)
if __name__=="__main__":main()
