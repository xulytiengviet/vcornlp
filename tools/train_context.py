"""Frozen, train-only A/B/C restoration comparison. Tune only on dev."""
import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from vcornlp.taskbank import TaskBank
from vcornlp.restore import Restorer,evaluate
from vcornlp.context_restore import ContextRestorer,unigram_oracle_ceiling
def main():
    p=argparse.ArgumentParser();p.add_argument("--db",required=True);p.add_argument("--seed-db",required=True);p.add_argument("--seed-model",required=True);p.add_argument("--model",required=True);p.add_argument("--report",required=True);p.add_argument("--dev-sample",type=int,default=1000);a=p.parse_args()
    seed=Restorer.load(a.seed_model);amb={k for k,c in seed.index.items() if len(c)>1}
    model=ContextRestorer();started=time.perf_counter()
    with TaskBank(a.seed_db) as initial:
        fixed={x["id"] for x in initial.restoration("test")}
    with TaskBank(a.db) as b:
        n=model.fit(b.sentences("train"),ambiguous=amb)
        print("TRAIN COMPLETE",n,len(model.uni),len(model.bi),len(model.tri),flush=True)
        dev=list(b.restoration("dev"))
        # Deterministic hash-order sample. Fit weights using dev only.
        sample=dev[::max(1,len(dev)//a.dev_sample)][:a.dev_sample]
        tune=[]
        for cw,tw in [(0.,0.),(.35,.5),(.65,.8),(1.,1.),(.75,0.),(.35,1.2)]:
            model.cw=cw;model.tw=tw
            score=evaluate(model,sample,True)
            tune.append({"context_weight":cw,"trigram_weight":tw,"metric":score["unit_accuracy"]})
            print("DEV",tune[-1],flush=True)
        best=max(tune,key=lambda r:r["metric"]);model.cw=best["context_weight"];model.tw=best["trigram_weight"]
        model.save(a.model)
        report={"training_sentences":n,"unigram_types":len(model.uni),"bigram_types":sum(map(len,model.bi.values())),"context_trigrams":len(model.tri),"tune_sample":len(sample),"dev_tuning":tune,"chosen":best,"scope":"train-only; synthetic noaccent; full sentence separately scored"}
        test=list(b.restoration("test"));held=[r for r in test if r["id"] in fixed]
        report["original_test_count"]=len(fixed);report["original_test_retained"]=len(held)
        for name,rows in [("original_test_intersection",held),("expanded_test",test)]:
            print("EVAL",name,len(rows),flush=True)
            report[name]={"unigram":evaluate(model,rows,False),"bigram_viterbi":evaluate(model,rows,"bigram"),"context_viterbi":evaluate(model,rows,True),"oracle_unigram":unigram_oracle_ceiling(rows)}
            print(json.dumps(report[name],ensure_ascii=False),flush=True)
        report["training_and_eval_seconds"]=time.perf_counter()-started
        report["both_over_90_percent"]=all(report["expanded_test"][x]["unit_accuracy"]>.9 for x in ["unigram","context_viterbi"])
        Path(a.report).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":main()
