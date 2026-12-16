"""CLI for VCorNLP task bank v2 and reproducible restoration."""
import argparse
import itertools
import json
from pathlib import Path
from .taskbank import TaskBank, TextConverter, vcor_rows, ud_rows, squad_rows
from .adapters import jsonl,sha256_file
from .restore import Restorer,evaluate

def emit(o):print(json.dumps(o,indent=2,ensure_ascii=False))
def main():
    p=argparse.ArgumentParser(prog="vcornlp-task")
    p.add_argument("--db",required=True)
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("init")
    sub.add_parser("release-general-fixtures")
    sub.add_parser("release-faq100")
    imp=sub.add_parser("import")
    imp.add_argument("input");imp.add_argument("--format",choices=["vcorplus","conllu","squad","qa-jsonl","sentence-jsonl"],required=True)
    imp.add_argument("--split",choices=["train","dev","validation","test"],required=True)
    imp.add_argument("--source",required=True);imp.add_argument("--sha256",required=True);imp.add_argument("--converter",required=True)
    exp=sub.add_parser("export");exp.add_argument("--task",choices=["restore","qa"],required=True)
    exp.add_argument("--split",choices=["train","dev","test"],required=True);exp.add_argument("--out",required=True);exp.add_argument("--public",action="store_true")
    aud=sub.add_parser("audit");aud.add_argument("--out");aud.add_argument("--require-million",action="store_true")
    train=sub.add_parser("train-restorer");train.add_argument("--model",required=True);train.add_argument("--report",required=True);train.add_argument("--beam",type=int,default=12)
    qa=sub.add_parser("answer");qa.add_argument("question");qa.add_argument("--mode",choices=["cqn","cvnss"],default="cqn")
    pred=sub.add_parser("restore");pred.add_argument("--model",required=True);pred.add_argument("--confidence-threshold",type=float);pred.add_argument("--mode",choices=["viterbi","unigram"],default="viterbi");pred.add_argument("text")
    a=p.parse_args()
    if a.cmd=="init":
        with TaskBank(a.db,create=True):emit({"schema":2,"status":"created"})
        return
    with TaskBank(a.db) as b:
        if a.cmd=="release-general-fixtures":
            emit({"released":b.release_general_fixtures(),"policy":"local-user-waiver","gold":False})
        elif a.cmd=="release-faq100":
            emit({"released":b.release_faq100(),"policy":"local-user-waiver","gold":False})
        elif a.cmd=="import":
            if sha256_file(a.input)!=a.sha256:p.error("Input SHA mismatch")
            src=json.loads(Path(a.source).read_text(encoding="utf-8"))
            is_qa=a.format in {"squad","qa-jsonl"}
            if a.format=="vcorplus":rows=vcor_rows(a.input,a.split)
            elif a.format=="conllu":rows=ud_rows(a.input,a.split)
            elif a.format=="squad":rows=squad_rows(a.input,a.split,src["id"])
            else:rows=jsonl(a.input)
            def verified():
                for r in rows:
                    if r["split"]!=a.split:raise ValueError("Unexpected split")
                    yield {**r,"provenance":{**r.get("provenance",{}),"input_sha256":a.sha256}}
            with TextConverter(a.converter) as c:
                emit((b.import_qa if is_qa else b.import_corpus)(src,verified(),c,a.sha256))
        elif a.cmd=="audit":
            report=b.audit()
            if a.out:Path(a.out).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            emit(report)
            if not report["structural_pass"] or (a.require_million and not report["million_target_pass"]):raise SystemExit(1)
        elif a.cmd=="export":
            result=b.restoration(a.split,a.public) if a.task=="restore" else b.questions(a.split,a.public)
            path=Path(a.out);temp=path.with_name(path.name+".tmp");count=0
            try:
                with temp.open("w",encoding="utf-8") as f:
                    for r in result:f.write(json.dumps(r,ensure_ascii=False)+"\n");count+=1
                temp.replace(path)
            finally:temp.unlink(missing_ok=True)
            emit({"task":a.task,"split":a.split,"rows":count})
        elif a.cmd=="train-restorer":
            model=Restorer(a.beam);count=model.fit(b.sentences("train"));model.save(a.model)
            report={"training_sentences":count,"unigram_types":len(model.uni),"bigram_types":sum(map(len,model.bi.values())),
                    "method":"train-only syllable unigram and interpolated bigram Viterbi",
                    "evaluation":{s:{"unigram":evaluate(model,b.restoration(s),False),"viterbi":evaluate(model,b.restoration(s),True)} for s in ("dev","test")}}
            Path(a.report).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            emit(report)
        elif a.cmd=="answer":emit(b.answer(a.question,a.mode))
        else:
            if str(a.model).endswith(".gz"):
                from .context_restore import ContextRestorer
                model=ContextRestorer.load(a.model)
            else:model=Restorer.load(a.model)
            if a.confidence_threshold is not None:
                if not str(a.model).endswith(".gz"):p.error("Selective confidence requires context model")
                from .confidence import restore_selective
                emit({"input":a.text,**restore_selective(model,a.text,a.confidence_threshold,a.mode)})
            else:
                out,n=model.restore(a.text,a.mode=="viterbi");emit({"input":a.text,"restored":out,"unknown_units":n})
if __name__=="__main__":main()
