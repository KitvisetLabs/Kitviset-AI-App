#!/usr/bin/env python3
"""Emulated binary16/32 rounded dot reduction, exact norms isolate accumulation."""
import json,struct
from fractions import Fraction as F
def rnd(x,fmt):return struct.unpack("<"+fmt,struct.pack("<"+fmt,x))[0]
def stored(v):return tuple(rnd(x,"e") for x in v)
def exact(a,b):return sum(F.from_float(x)*F.from_float(y) for x,y in zip(a,b))
def emu(a,b,order,fmt):
    s=0.
    for i in order:s=rnd(s+rnd(a[i]*b[i],fmt),fmt)
    return F.from_float(s)
def ss(dot,den):return dot*abs(dot)/den
def packet():
    q=stored((.5,.5,.5));vs={"a":stored((.5,2**-13,-.5)),"b":stored((.5,2**-12,-.5))}
    den={i:exact(q,q)*exact(v,v) for i,v in vs.items()}
    er={i:ss(exact(q,v),den[i]) for i,v in vs.items()}
    def order(s):return sorted(s,key=lambda i:(-s[i],i))
    rows=[]
    for fmt in ("e","f"):
        for seq in [(0,1,2),(0,2,1)]:
            dots={i:emu(q,v,seq,fmt) for i,v in vs.items()};scores={i:ss(dot,den[i]) for i,dot in dots.items()}
            rows.append(dict(accumulator_format=fmt,reduction_order=seq,dot={i:str(v) for i,v in dots.items()},signed_squared_cosine={i:str(v) for i,v in scores.items()},rank=order(scores),rank_matches_exact=order(scores)==order(er)))
    assert [r["rank_matches_exact"] for r in rows]==[False,True,True,True]
    assert rows[0]["dot"]=={"a":"0","b":"0"}
    assert rows[1]["dot"]=={"a":"1/16384","b":"1/8192"}
    return dict(evidence_class="ACTUAL_HOST_EMULATED_DOT_ACCUMULATION_SCOPE",exact_stored_dot={i:str(exact(q,v)) for i,v in vs.items()},exact_stored_rank=order(er),rows=rows,exact_norms_isolate_dot_error=True,rounding_via_python_struct_not_native_kernel=True,model_inference=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
