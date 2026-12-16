"""Optional teacher integration. Never overwrite gold labels or guess aligned spans."""
import importlib.metadata
from .adapters import label

def label_aligned(db,source_id,model_version=None,limit=None):
    from underthesea import ner
    version=importlib.metadata.version("underthesea")
    if model_version is None: raise ValueError("Pin the local teacher model revision/hash")
    producer="underthesea.ner(deep=False)"
    run={"producer":producer,"version":f"{version}:{model_version}","kind":"pseudo","description":"Exact token alignment only"}
    counts={"annotated_sentences":0,"mismatched_sentences":0,"already_annotated":0,"invalid_bio_sentences":0}
    try:
        with db.conn:
            rid=db._run(source_id,run)
            for index,r in enumerate(db.conn.execute("""SELECT s.id,s.text_cqn FROM sentence s JOIN document d ON s.document_id=d.id WHERE d.source_id=? ORDER BY s.id""",(source_id,))):
                if limit is not None and index>=limit: break
                tokens=list(db.conn.execute("SELECT t.id,f.cqn FROM token t JOIN form f ON f.id=t.form_id WHERE t.sentence_id=? ORDER BY t.position",(r["id"],)))
                if db.conn.execute("SELECT 1 FROM annotation a JOIN token t ON t.id=a.token_id WHERE t.sentence_id=? AND a.run_id=? LIMIT 1",(r["id"],rid)).fetchone():
                    counts["already_annotated"]+=1;continue
                predicted=ner(r["text_cqn"],deep=False)
                if any(len(t)!=4 for t in predicted) or [t[0] for t in predicted]!=[t["cqn"] for t in tokens]:
                    counts["mismatched_sentences"]+=1;continue
                from re import fullmatch
                valid=True
                for col in (2,3):
                    previous="O"
                    for item in predicted:
                        tag=item[col]
                        if tag!="O" and (not fullmatch(r"[BI]-.+",tag) or (tag.startswith("I-") and previous not in {"B-"+tag[2:],tag})):
                            valid=False
                        previous=tag
                if not valid:
                    counts["invalid_bio_sentences"]+=1;continue
                for token,(_,pos,chunk,entity) in zip(tokens,predicted):
                    db._add_labels(token["id"],rid,[label("POS","UTS-POS",pos),label("CHUNK","UTS-CHUNK-IOB2",chunk),label("NER","UTS-NER-IOB2",entity)])
                counts["annotated_sentences"]+=1
    except BaseException:
        db.labels.clear();raise
    return counts
