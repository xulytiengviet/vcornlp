"""Max-marginal Viterbi confidence; explicit abstention, never count as correct."""
import math
from .restore import words,pattern
from .context_restore import plain

def scored(model,text,mode):
    spans=list(words(text))
    raws=[m.group() for m in spans]
    if not raws:return []
    ps=["<s>",*[plain(x.lower()) for x in raws],"</s>"]
    allc=[];known=[]
    for raw in raws:
        key=raw.lower()
        if plain(raw)!=raw:cands=[key];ok=True
        else:
            cands=[w for _,w in model.index.get(key,[])[:model.beam]]
            ok=bool(cands)
            if not ok:cands=[key]
        allc.append(cands);known.append(ok)
    if mode=="unigram":
        result=[]
        for raw,cands,ok in zip(raws,allc,known):
            scores=sorted(((math.log(model.uni[w]+.5),w) for w in cands),key=lambda p:(-p[0],p[1]))
            margin=float("inf") if len(scores)==1 else scores[0][0]-scores[1][0]
            result.append((pattern(raw,scores[0][1]),margin if ok else -float("inf")))
        return result
    if mode!="viterbi":raise ValueError("Unknown confidence mode")
    em=[model._emission(ps[i],ps[i+2],c) if len(c)>1 else {c[0]:0.} for i,c in enumerate(allc)]
    fw=[];prev={"<s>":0.}
    for c,e in zip(allc,em):
        scores={w:max(s+model.score(p,w) for p,s in prev.items())+e[w] for w in c}
        fw.append(scores);prev=scores
    bw=[None]*len(allc);bw[-1]={w:0. for w in allc[-1]}
    for i in range(len(allc)-2,-1,-1):
        bw[i]={w:max(model.score(w,v)+em[i+1][v]+bw[i+1][v] for v in allc[i+1]) for w in allc[i]}
    result=[]
    for i,(raw,ok) in enumerate(zip(raws,known)):
        scores=sorted(((fw[i][w]+bw[i][w],w) for w in allc[i]),key=lambda p:(-p[0],p[1]))
        margin=float("inf") if len(scores)==1 else scores[0][0]-scores[1][0]
        result.append((pattern(raw,scores[0][1]),margin if ok else -float("inf")))
    return result

def restore_selective(model,text,threshold,mode="viterbi"):
    """Return partial restoration and explicit unresolved units (not a guarantee)."""
    if not math.isfinite(threshold) or threshold<0:raise ValueError("Invalid threshold")
    predictions=scored(model,text,mode);out=[];end=0;accepted=0;unresolved=[]
    for span,(guess,margin) in zip(words(text),predictions):
        ok=margin>=threshold
        out.extend([text[end:span.start()],guess if ok else span.group()]);end=span.end()
        if ok:accepted+=1
        else:unresolved.append({"start":span.start(),"end":span.end(),"input":span.group(),"suggestion":guess,"margin":margin if math.isfinite(margin) else None})
    out.append(text[end:])
    return {"restored":"".join(out),"accepted_units":accepted,"total_units":len(predictions),"coverage":accepted/max(1,len(predictions)),"unresolved":unresolved,"threshold":threshold,"mode":mode}
