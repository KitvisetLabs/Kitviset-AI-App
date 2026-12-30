#!/usr/bin/env python3
"""Exact signed-square cosine interval ranking from rounded component cells."""
import json,math,sys
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-fp16-signed-dot-cell-v1"))
from dot import cell,bound,actual
def sqnorm(v):
    lo=F(0);hi=F(0)
    for x in v:
        a,b=cell(x);lo+=0 if a<=0<=b else min(a*a,b*b);hi+=max(a*a,b*b)
    return lo,hi
def ss(x):return x*abs(x)
def interval(q,v):
    ql,qh=sqnorm(q);vl,vh=sqnorm(v)
    if ql<=0 or vl<=0:return None
    a,b=bound(q,v)
    corners=[ss(x)/d for x in (a,b) for d in (ql*vl,qh*vh)]
    return max(F(-1),min(corners)),min(F(1),max(corners))
def reference(q,v):
    den=actual(q,q)*actual(v,v)
    return ss(actual(q,v))/den if den else None
def packet():
    q=(.5,-.5,0.0)
    cases=[("clear",q,dict(a=(.6,.3,.1),b=(.8,-.4,-.1))),("near",q,dict(a=(.70001,.3,.1),b=(.70002,.3,-.1))),("reverse",q,dict(a=(.70002,.3,.1),b=(.70001,.3,-.1))),("negative",q,dict(a=(-.6,.3,.1),b=(-.1,.3,.1))),("zero-passage",q,dict(a=(0.,0.,0.),b=(.8,-.4,-.1))),("zero-query",(0.,0.,0.),dict(a=(.6,.3,.1),b=(.8,-.4,-.1)))]
    rows=[]
    for label,qq,vs in cases:
        bounds={i:interval(qq,v) for i,v in vs.items()};refs={i:reference(qq,v) for i,v in vs.items()}
        for i,b in bounds.items():
            if b is not None:assert b[0]<=refs[i]<=b[1]
        winners=[] if any(v is None for v in bounds.values()) else [i for i,v in bounds.items() if all(v[0]>b[1] for j,b in bounds.items() if i!=j)]
        if winners:assert winners[0]==max(refs,key=refs.get)
        rows.append(dict(case=label,certified_id=winners[0] if winners else None,signed_squared_cosine_interval={i:list(map(str,v)) if v else None for i,v in bounds.items()},reference_order=sorted(refs,key=lambda i:-refs[i]) if all(v is not None for v in refs.values()) else None))
    assert [r["certified_id"] for r in rows]==["b",None,None,"b",None,None]
    assert rows[1]["reference_order"]!=rows[2]["reference_order"]
    return dict(evidence_class="ACTUAL_HOST_SIGNED_COSINE_INTERVAL_ADMISSION",rows=rows,zero_lower_norm_denied=True,signed_square_monotone=True,accumulation_rounding_not_certified=True,model_inference=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
