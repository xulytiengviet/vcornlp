"""Source-aligned token labels without erasing native schemes."""
import json

def annotations(bank,occurrence_id,converter):
    r=bank.db.execute("""SELECT t.cqn,t.cvnss,o.provenance,d.source_id
      FROM occurrence o JOIN text t ON t.id=o.text_id JOIN doc d ON d.id=o.doc_id
      WHERE o.id=? AND o.role='corpus'""",(occurrence_id,)).fetchone()
    if r is None:raise KeyError(occurrence_id)
    p=json.loads(r["provenance"])
    if "annotation_rows" in p:
        tokens=[{"token_cqn":w.replace("_"," "),"token_original":w,"pos":ps,"chunk":ch,"ner":ne,"raw_col5":raw,"scheme":"PAP_NER-source"} for w,ps,ch,ne,raw in p["annotation_rows"]]
    elif "ud_tokens" in p:
        tokens=[{"token_cqn":t["form"],"token_original":t["form"],"labels":t["labels"],"metadata":t.get("metadata",{}),"scheme":"UD-VTB"} for t in p["ud_tokens"]]
    else:
        return {"source_id":r["source_id"],"cqn":r["cqn"],"cvnss":r["cvnss"],"status":"source-token-labels-not-embedded","tokens":[]}
    codes=converter.texts([t["token_cqn"] for t in tokens])
    for token,code in zip(tokens,codes):token["token_cvnss"]=code
    return {"source_id":r["source_id"],"cqn":r["cqn"],"cvnss":r["cvnss"],"status":"native-labels-preserved","tokens":tokens}
