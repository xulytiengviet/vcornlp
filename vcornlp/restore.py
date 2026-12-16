"""Auditable unigram + smoothed bigram Viterbi baseline, train only."""
from collections import Counter,defaultdict
import json
import math
import re
import time
from .taskbank import strip_vietnamese,PROTECTED
WORD=re.compile(r"[^\W\d_]+",re.UNICODE)

def words(text):
    """Lexical spans outside protected strings, preserve every other character."""
    protected=list(PROTECTED.finditer(text));j=0
    for m in WORD.finditer(text):
        while j<len(protected) and protected[j].end()<=m.start():j+=1
        if j<len(protected) and protected[j].start()<m.end():continue
        yield m

def pattern(token,form):
    if token.isupper(): return form.upper()
    if token[:1].isupper() and token[1:].islower():return form[:1].upper()+form[1:].lower()
    if token.islower():return form.lower()
    return token  # mixed case requires explicit evidence

class Restorer:
    def __init__(self,beam=12):
        if beam<1:raise ValueError("Beam must be positive")
        self.beam=int(beam);self.uni=Counter();self.bi=defaultdict(Counter);self.index=defaultdict(list)
    def fit(self,rows):
        count=0
        for r in rows:
            if r["split"]!="train":raise ValueError("Train-only restoration")
            prev="<s>"
            for m in words(r["cqn"]):
                w=m.group().lower();self.uni[w]+=1;self.bi[prev][w]+=1;prev=w
            count+=1
        if count==0:raise ValueError("Empty training source")
        for w,n in self.uni.items():self.index[strip_vietnamese(w)].append((n,w))
        for key in self.index:self.index[key].sort(key=lambda pair:(-pair[0],pair[1]))
        self.bigram_totals={k:sum(v.values()) for k,v in self.bi.items()}
        self.total=sum(self.uni.values())
        return count
    def score(self,prev,w):
        # Interpolate observed conditional and unigram probabilities.
        u=(self.uni[w]+1)/(self.total+len(self.uni)+1)
        b=self.bi.get(prev,{}).get(w,0)/max(1,self.bigram_totals.get(prev,0))
        return math.log(.75*b+.25*u)
    def restore(self,text,use_context=True):
        if not self.index:raise ValueError("Train or load a model first")
        spans=list(words(text));paths={"<s>":(0.0,[])}
        unknown=0
        for m in spans:
            raw=m.group();key=raw.lower()
            if strip_vietnamese(raw)!=raw:
                candidates=[key]  # pre-existing accent is not changed
            else:
                candidates=[w for _,w in self.index.get(key,[])[:self.beam]]
                if not candidates:candidates=[key];unknown+=1
            new={}
            for w in candidates:
                if use_context:
                    score,seq=max(((score+self.score(prev,w),seq) for prev,(score,seq) in paths.items()),key=lambda x:x[0])
                else:
                    best=max(paths.values(),key=lambda x:x[0]);score,seq=best[0]+math.log(self.uni[w]+1),best[1]
                new[w]=(score,seq+[w])
            paths=dict(sorted(new.items(),key=lambda a:(-a[1][0],a[0]))[:self.beam])
        best=max(paths.values(),key=lambda x:x[0])[1]
        out=[];end=0
        for m,w in zip(spans,best):
            out.extend([text[end:m.start()],pattern(m.group(),w)]);end=m.end()
        out.append(text[end:])
        restored="".join(out)
        if strip_vietnamese(restored)!=strip_vietnamese(text):raise ValueError("Restoration changed protected skeleton")
        return restored,unknown
    def save(self,path):
        obj={"beam":self.beam,"unigrams":dict(self.uni),"bigrams":{k:dict(v) for k,v in self.bi.items()}}
        from pathlib import Path
        Path(path).write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    @classmethod
    def load(cls,path):
        from pathlib import Path
        obj=json.loads(Path(path).read_text(encoding="utf-8"))
        m=cls(obj["beam"]);m.uni=Counter(obj["unigrams"]);m.bi=defaultdict(Counter,{k:Counter(v) for k,v in obj["bigrams"].items()})
        m.total=sum(m.uni.values());m.bigram_totals={k:sum(v.values()) for k,v in m.bi.items()}
        for w,n in m.uni.items():m.index[strip_vietnamese(w)].append((n,w))
        for key in m.index:m.index[key].sort(key=lambda pair:(-pair[0],pair[1]))
        return m

def evaluate(model,rows,context=True):
    counts=Counter();start=time.perf_counter()
    for row in rows:
        if row["split"]=="train":raise ValueError("Evaluation must be held out")
        inp,truth=row["input"],row["target_cqn"]
        pred,unknown=model.restore(inp,context)
        a=[m.group() for m in words(pred)];b=[m.group() for m in words(truth)]
        counts["sentences"]+=1;counts["sentence_correct"]+=pred==truth
        counts["units"]+=len(b);counts["unknown_units"]+=unknown
        if len(a)!=len(b):counts["unit_count_mismatches"]+=1
        else:counts["unit_correct"]+=sum(x==y for x,y in zip(a,b))
    elapsed=time.perf_counter()-start
    r=dict(counts);n=counts["sentences"];u=counts["units"]
    r.update(sentence_exact=counts["sentence_correct"]/n if n else None,unit_accuracy=counts["unit_correct"]/u if u else None,
             unknown_rate=counts["unknown_units"]/u if u else None,elapsed_seconds=elapsed)
    return r
