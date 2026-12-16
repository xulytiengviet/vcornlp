"""Context-conditioned candidate emissions + bigram Viterbi.
Train only on source train split. Unigram is explicitly context-free.
All candidates retain the same accent-stripped lexical skeleton.
"""
from collections import Counter,defaultdict
from functools import lru_cache
import math,json,gzip,time
from pathlib import Path
from .restore import Restorer,words,pattern
from .taskbank import strip_vietnamese

plain=lru_cache(maxsize=250000)(strip_vietnamese)
class ContextRestorer(Restorer):
    def __init__(self,beam=16,context_weight=.65,tri_weight=.8):
        super().__init__(beam);self.cw=context_weight;self.tw=tri_weight
        self.ids={};self.forms={};self.tri=Counter();self.left=defaultdict(Counter);self.right=defaultdict(Counter)
    def _id(self,w):
        if w not in self.ids:self.ids[w]=len(self.ids)+1
        i=self.ids[w]
        if i>=2**20:raise ValueError("Vocabulary ID bound exceeded")
        return i
    @staticmethod
    def key(l,w,r):return (l<<40)|(w<<20)|r
    def fit(self,rows,ambiguous=None):
        # ambiguous is an optional train-only set of plain tokens; context counts
        # are restricted to these to keep memory bounded; other forms use bigrams.
        if self.uni:raise ValueError("Fit a fresh ContextRestorer instance")
        self.score.cache_clear()
        count=0;start=self._id("<s>");end=self._id("</s>")
        for row in rows:
            if row["split"]!="train":raise ValueError("Train required")
            seq=[m.group().lower() for m in words(row["cqn"])]
            ps=["<s>",*[plain(w) for w in seq],"</s>"]
            pids=[self._id(p) for p in ps]
            prev="<s>"
            for i,w in enumerate(seq,1):
                self.uni[w]+=1;self.bi[prev][w]+=1;prev=w
                if ambiguous is None or ps[i] in ambiguous:
                    self.tri[self.key(pids[i-1],self._id(w),pids[i+1])]+=1
            self.bi[prev]["</s>"]+=1;count+=1
        if not count:raise ValueError("Empty training")
        self.tri=Counter({k:v for k,v in self.tri.items() if v>=2})
        self._finish()
        return count
    def _finish(self):
        self.index=defaultdict(list);self.left=defaultdict(Counter);self.right=defaultdict(Counter)
        for w,n in self.uni.items():self.index[plain(w)].append((n,w))
        for key in self.index:self.index[key].sort(key=lambda q:(-q[0],q[1]))
        self.bigram_totals={k:sum(v.values()) for k,v in self.bi.items()};self.total=sum(self.uni.values())
        # Aggregate actual accented adjacent pairs by the other token's plain form.
        for l,counts in self.bi.items():
            lp=plain(l)
            for r,n in counts.items():
                if r!="</s>":self.left[lp][r]+=n
                if l!="<s>":self.right[plain(r)][l]+=n
    @lru_cache(maxsize=500000)
    def score(self,prev,w):
        return super().score(prev,w)
    def _emission(self,l,r,cands):
        ns=[self.uni[w]+.5 for w in cands];total=sum(ns)
        pri=[n/total for n in ns]
        L=[self.left.get(l,{}).get(w,0) for w in cands]
        R=[self.right.get(r,{}).get(w,0) for w in cands]
        T=[self.tri.get(self.key(self.ids.get(l,0),self.ids.get(w,0),self.ids.get(r,0)),0) for w in cands]
        sl,sr,st=sum(L),sum(R),sum(T)
        # Penalize unsupported contextual hypotheses; back off gracefully to the prior.
        out={}
        for i,w in enumerate(cands):
            pl=(L[i]+4*pri[i])/(sl+4);pr=(R[i]+4*pri[i])/(sr+4)
            pt=(T[i]+4*pri[i])/(st+4)
            out[w]=self.cw*(math.log(pl)+math.log(pr)-2*math.log(pri[i]))+self.tw*(math.log(pt)-math.log(pri[i]))
        return out
    def restore(self,text,use_context=True):
        if use_context is False:
            out=[];end=0;unknown=0
            for m in words(text):
                raw=m.group();key=raw.lower()
                if plain(raw)!=raw:w=key
                elif self.index.get(key):w=self.index[key][0][1]
                else:w=key;unknown+=1
                out.extend((text[end:m.start()],pattern(raw,w)));end=m.end()
            out.append(text[end:]);result="".join(out)
            if plain(result)!=plain(text):raise ValueError("Skeleton changed")
            return result,unknown
        if use_context=="bigram":return super().restore(text,True)
        spans=list(words(text));raws=[m.group() for m in spans]
        ps=["<s>",*[plain(x.lower()) for x in raws],"</s>"]
        paths={"<s>":(0.,[])};unknown=0
        for i,raw in enumerate(raws,1):
            key=raw.lower()
            if plain(raw)!=raw:cands=[key]
            else:
                cands=[w for _,w in self.index.get(key,[])[:self.beam]]
                if not cands:cands=[key];unknown+=1
            emission=self._emission(ps[i-1],ps[i+1],cands) if len(cands)>1 else {cands[0]:0.}
            new={}
            for w in cands:
                score,seq=max(((s+self.score(prev,w),a) for prev,(s,a) in paths.items()),key=lambda v:v[0])
                new[w]=(score+emission[w],seq+[w])
            paths=dict(sorted(new.items(),key=lambda a:(-a[1][0],a[0]))[:self.beam])
        best=max(paths.values(),key=lambda x:x[0])[1]
        out=[];end=0
        for m,w in zip(spans,best):
            out.extend((text[end:m.start()],pattern(m.group(),w)));end=m.end()
        out.append(text[end:]);result="".join(out)
        if plain(result)!=plain(text):raise ValueError("Skeleton changed")
        return result,unknown
    def save(self,path):
        obj={"format":"context-v1","beam":self.beam,"context_weight":self.cw,"tri_weight":self.tw,
             "unigrams":dict(self.uni),"bigrams":{k:dict(v) for k,v in self.bi.items()},"ids":self.ids,
             "trigrams":{str(k):v for k,v in self.tri.items()}}
        with gzip.open(path,"wt",encoding="utf-8",compresslevel=3) as f:json.dump(obj,f,ensure_ascii=False,separators=(",",":"))
    @classmethod
    def load(cls,path):
        with gzip.open(path,"rt",encoding="utf-8") as f:o=json.load(f)
        m=cls(o["beam"],o["context_weight"],o["tri_weight"]);m.uni=Counter(o["unigrams"]);m.bi=defaultdict(Counter,{k:Counter(v) for k,v in o["bigrams"].items()});m.ids=o["ids"];m.tri=Counter({int(k):v for k,v in o["trigrams"].items()});m._finish();return m

def unigram_oracle_ceiling(rows):
    """Diagnostic only: most-frequent gold per exact plain surface on evaluation.
    Optimistic ceiling for deterministic, context-free token mappings. Never
    writes or feeds gold-derived counts into a model.
    """
    grouped=defaultdict(Counter);total=0;aligned=0
    for row in rows:
        a=[m.group() for m in words(row["input"])];b=[m.group() for m in words(row["target_cqn"])]
        total+=len(b)
        if len(a)!=len(b):continue
        aligned+=len(b)
        for x,y in zip(a,b):grouped[x][y]+=1
    # Misaligned tokens optimistically count as correct, not zero.
    best=sum(max(c.values()) for c in grouped.values())+(total-aligned)
    return {"units":total,"aligned_units":aligned,"oracle_correct_upper_bound":best,"oracle_accuracy_upper_bound":best/max(1,total),
      "ambiguous_plain_surfaces":sum(len(c)>1 for c in grouped.values()),"diagnostic_only":True}
