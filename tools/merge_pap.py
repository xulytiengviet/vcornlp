"""Merge verified public PAP/UD task bank into the private corpus without duplicate UD."""
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from vcornlp.taskbank import TaskBank

def merge(dst,src):
    with TaskBank(dst) as b:
        q=b.db;q.execute("PRAGMA cache_size=-131072")
        q.execute("ATTACH DATABASE ? AS pap",(str(Path(src).resolve()),))
        with q:
            q.execute("INSERT OR IGNORE INTO source SELECT * FROM pap.source WHERE id='pap-ner@c530fa2e'")
            q.execute("INSERT OR IGNORE INTO text(text_sha,cqn,cvnss,plain,norm_sha,cvnss_sha,plain_sha,changed) SELECT text_sha,cqn,cvnss,plain,norm_sha,cvnss_sha,plain_sha,changed FROM pap.text t WHERE EXISTS(SELECT 1 FROM pap.occurrence o JOIN pap.doc d ON d.id=o.doc_id WHERE o.text_id=t.id AND d.source_id='pap-ner@c530fa2e')")
            q.execute("INSERT OR IGNORE INTO doc(source_id,external_id,split) SELECT source_id,external_id,split FROM pap.doc WHERE source_id='pap-ner@c530fa2e'")
            q.execute("""INSERT OR IGNORE INTO occurrence(doc_id,external_id,text_id,license,attribution,url,text_origin,role,provenance)
            SELECT nd.id,o.external_id,nt.id,o.license,o.attribution,o.url,o.text_origin,o.role,o.provenance
            FROM pap.occurrence o JOIN pap.doc d ON o.doc_id=d.id JOIN doc nd ON nd.source_id=d.source_id AND nd.external_id=d.external_id
            JOIN pap.text pt ON pt.id=o.text_id JOIN text nt ON nt.text_sha=pt.text_sha WHERE d.source_id='pap-ner@c530fa2e'""")
            q.execute("INSERT OR IGNORE INTO import_batch SELECT * FROM pap.import_batch WHERE source_id='pap-ner@c530fa2e'")
            ud=list(q.execute("""SELECT d.external_id,o.external_id,o.provenance FROM pap.occurrence o JOIN pap.doc d ON d.id=o.doc_id WHERE d.source_id='ud-vtb@fa713086'"""))
            for doc,ext,prov in ud:
                q.execute("UPDATE occurrence SET provenance=? WHERE external_id=? AND doc_id=(SELECT id FROM doc WHERE source_id='ud-vtb@fa713086' AND external_id=?)",(prov,ext,doc))
        print("merged",q.execute("SELECT count(*) FROM occurrence o JOIN doc d ON d.id=o.doc_id WHERE d.source_id='pap-ner@c530fa2e'").fetchone()[0])
        q.execute("DETACH DATABASE pap")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("destination");p.add_argument("source");a=p.parse_args();merge(a.destination,a.source)
