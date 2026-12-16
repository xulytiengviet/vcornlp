"""Evaluate a saved, frozen model on identical holdout rows. Optional Linux fork workers.
No tuning. Aggregate exact numerator/denominator, not averages of worker accuracy.
"""
import argparse,json,sys,time,multiprocessing as mp
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from vcornlp.taskbank import TaskBank
from vcornlp.restore import evaluate
from vcornlp.context_restore import ContextRestorer,unigram_oracle_ceiling
MODEL=None
MODES={"unigram":False,"bigram_viterbi":"bigram","context_viterbi":True}
def worker(item):
    name,rows=item
    return name,evaluate(MODEL,rows,MODES[name])
def main():
    global MODEL
    p=argparse.ArgumentParser();p.add_argument("--db",required=True);p.add_argument("--seed-db",required=True);p.add_argument("--model",required=True);p.add_argument("--report",required=True);p.add_argument("--jobs",type=int,default=4);a=p.parse_args()
    MODEL=ContextRestorer.load(a.model)
    print("LOADED",flush=True)
    with TaskBank(a.seed_db) as b:ids={x["id"] for x in b.restoration("test")}
    with TaskBank(a.db) as b:rows=list(b.restoration("test"))
    fixed=[r for r in rows if r["id"] in ids];result={"original_test_count":len(ids),"original_test_retained":len(fixed),"method":"frozen model, equivalent exact integer aggregation","model":Path(a.model).name}
    for label,data in (("original_test_intersection",fixed),("expanded_test",rows)):
        start=time.perf_counter();jobs=min(a.jobs,8)
        tasks=[(name,data[i::jobs]) for name in MODES for i in range(jobs)]
        totals={name:Counter() for name in MODES}
        if jobs>1 and "fork" in mp.get_all_start_methods():
            with mp.get_context("fork").Pool(jobs) as pool:
                for name,r in pool.imap_unordered(worker,tasks):
                    totals[name].update({k:v for k,v in r.items() if k in ("sentences","sentence_correct","units","unknown_units","unit_correct","unit_count_mismatches","elapsed_seconds")})
        else:
            for t in tasks:
                name,r=worker(t);totals[name].update({k:v for k,v in r.items() if k in ("sentences","sentence_correct","units","unknown_units","unit_correct","unit_count_mismatches","elapsed_seconds")})
        res={}
        for name,c in totals.items():
            n=c["sentences"];u=c["units"];res[name]={**dict(c),"unit_accuracy":c["unit_correct"]/u,"sentence_exact":c["sentence_correct"]/n,"unknown_rate":c["unknown_units"]/u}
        res["oracle_unigram"]=unigram_oracle_ceiling(data);res["wall_seconds"]=time.perf_counter()-start
        result[label]=res
        print(label,json.dumps(res,ensure_ascii=False),flush=True)
    result["both_over_90_percent"]=all(result["expanded_test"][k]["unit_accuracy"]>.9 for k in ("unigram","context_viterbi"))
    Path(a.report).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":main()
