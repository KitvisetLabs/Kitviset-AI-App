#!/usr/bin/env python3
"""Final root/multiply/divide rounding scope using exact stored components."""
import json,math,struct,sys
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-fp16-dot-accumulation-v1"))
from accum import stored,exact,rnd
def cell(x,fmt):
    bitsfmt="H" if fmt=="e" else "I"
    b=struct.unpack("<"+bitsfmt,struct.pack("<"+fmt,x))[0]
    def val(i):return F.from_float(struct.unpack("<"+fmt,struct.pack("<"+bitsfmt,i))[0])
    assert b>0 and x<2
    return (val(b-1)+val(b))/2,(val(b)+val(b+1))/2
def assert_cell(x,y,fmt,square=False):
    lo,hi=cell(y,fmt);assert (lo*lo if square else lo)<=x<=(hi*hi if square else hi)
def packet():
    q=stored((.5,0.));cases=[("near",{"a":stored((.5,2**-12)),"b":stored((.5,2**-13))}),("clear",{"a":stored((.5,.5)),"b":stored((.5,.125))})]
    rows=[]
    for name,vs in cases:
        qn=exact(q,q);vn={i:exact(v,v) for i,v in vs.items()};d={i:exact(q,v) for i,v in vs.items()};truth={i:d[i]**2/(qn*vn[i]) for i in vs}
        rank=lambda scores:sorted(scores,key=lambda i:(-scores[i],i))
        for fmt in ("e","f"):
            rootq=rnd(math.sqrt(float(qn)),fmt);assert_cell(qn,rootq,fmt,True)
            direct={};staged={}
            for i in vs:
                direct[i]=rnd(math.sqrt(float(truth[i])),fmt);assert_cell(truth[i],direct[i],fmt,True)
                rootv=rnd(math.sqrt(float(vn[i])),fmt);assert_cell(vn[i],rootv,fmt,True)
                den=rnd(rootq*rootv,fmt);assert_cell(F.from_float(rootq)*F.from_float(rootv),den,fmt)
                staged[i]=rnd(float(d[i])/den,fmt);assert_cell(d[i]/F.from_float(den),staged[i],fmt)
            rows.append(dict(case=name,format=fmt,exact_signed_squared_scores={i:str(s) for i,s in truth.items()},exact_rank=rank(truth),direct_final_round_scores=direct,direct_rank=rank(direct),staged_root_mul_div_scores=staged,staged_rank=rank(staged)))
    assert rows[0]["exact_rank"]==["b","a"] and rows[0]["direct_rank"]==rows[0]["staged_rank"]==["a","b"]
    assert all(r["direct_rank"]==r["staged_rank"]==r["exact_rank"] for r in rows[2:])
    return dict(evidence_class="ACTUAL_HOST_FINAL_COSINE_ROUNDING_SCOPE",rows=rows,all_local_rounding_cells_verified=True,exact_stored_sums_only=True,double_rounding_not_generalized=True,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
