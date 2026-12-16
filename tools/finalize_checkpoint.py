"""Finalize user-approved general fixtures and count source corpus only."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from vcornlp.taskbank import TaskBank
def main():
    p=argparse.ArgumentParser();p.add_argument("--db",required=True);p.add_argument("--report",required=True);a=p.parse_args()
    with TaskBank(a.db) as b:
        b.db.execute("PRAGMA cache_size=-262144");b.db.execute("PRAGMA temp_store=MEMORY")
        print("waiver",b.release_general_fixtures(),flush=True)
        r=b.audit()
        r["target_600k_pass"]=r["structural_pass"] and r["usable_unique_corpus_sentences"]>=600000
        r["source_breakdown"]= [dict(x) for x in b.db.execute("""SELECT s.id source_id, CASE WHEN s.id LIKE 'vcorplus%' THEN json_extract(o.provenance,'$.source') ELSE s.id END upstream, count(*) raw_occurrences
           FROM occurrence o JOIN doc d ON d.id=o.doc_id JOIN source s ON s.id=d.source_id WHERE o.role='corpus' GROUP BY 1,2""")]
        r["verified_corpus_import_batches"]=b.db.execute("SELECT count(*) FROM import_batch WHERE role='corpus'").fetchone()[0]
        r["verified_vcorplus_shards"]=b.db.execute("SELECT count(*) FROM import_batch WHERE role='corpus' AND source_id LIKE 'vcorplus%'").fetchone()[0]
        r["qa_general_retrieval_smoke"]=b.answer("Thu do cua Viet Nam la thanh pho nao?")
        Path(a.report).write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
        print(json.dumps(r,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
