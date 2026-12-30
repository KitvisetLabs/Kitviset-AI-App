#!/usr/bin/env python3
"""Combined emulated accumulation and final root/product/division envelope."""
import json,math,sys,itertools
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-dot-error-envelope-v1"))
from envelope import stored,exact,emu,ss,envelope
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-fp16-dot-accumulation-v1"))
from accum import rnd
def sqrt_cell(x):
    scale=1<<100;k=math.isqrt((x.numerator*scale*scale)//x.denominator)
    return F(k,scale),F(k+1,scale)
def expand(a,b,fmt):
    u,eta=(F(1,2**11),F(1,2**25)) if fmt=="e" else (F(1,2**24),F(1,2**150))
    e=u*max(abs(a),abs(b))+eta
    return a-e,b+e
def interval(d,de,qn,qe,vn,ve,fmt):
    qlo,qhi=qn-qe,qn+qe;vlo,vhi=vn-ve,vn+ve
    if min(qlo,vlo)<=0:return None
    qa,qb=expand(sqrt_cell(qlo)[0],sqrt_cell(qhi)[1],fmt)
    va,vb=expand(sqrt_cell(vlo)[0],sqrt_cell(vhi)[1],fmt)
    if min(qa,va)<=0:return None
    dlo,dhi=expand(qa*va,qb*vb,fmt)
    if dlo<=0:return None
    corners=[x/y for x in (d-de,d+de) for y in (dlo,dhi)]
    return expand(min(corners),max(corners),fmt)
def signed_square(x):return x*abs(x)
def packet():
    q=stored((.5,.5,.5));cases=[("cancel",q,{"a":stored((.5,2**-13,-.5)),"b":stored((.5,2**-12,-.5))}),("clear",q,{"a":stored((.5,-.5,.125)),"b":stored((.5,.5,.125))}),("tiny",stored((2**-24,0.,0.)),{"a":stored((.5,-.5,.125)),"b":stored((.25,.5,.125))})]
    rows=[]
    for label,qq,vs in cases:
        truth={i:ss(exact(qq,v),exact(qq,qq)*exact(v,v)) for i,v in vs.items()}
        for fmt in ("e","f"):
            count=0;holds=0
            for seq in itertools.permutations(range(3)):
                qn=emu(qq,qq,seq,fmt);qe=envelope(qq,qq,fmt);bounds={};scores={}
                for i,v in vs.items():
                    vn=emu(v,v,seq,fmt);ve=envelope(v,v,fmt);d=emu(qq,v,seq,fmt);de=envelope(qq,v,fmt)
                    z=interval(d,de,qn,qe,vn,ve,fmt);bounds[i]=z
                    if z is None:continue
                    den=rnd(rnd(math.sqrt(float(qn)),fmt)*rnd(math.sqrt(float(vn)),fmt),fmt);assert den>0
                    a=F.from_float(rnd(float(d)/den,fmt));assert z[0]<=a<=z[1];scores[i]=a
                    assert signed_square(z[0])<=truth[i]<=signed_square(z[1])
                if any(v is None for v in bounds.values()):holds+=1;continue
                winners=[i for i,b in bounds.items() if all(b[0]>o[1] for j,o in bounds.items() if i!=j)]
                if winners:assert winners[0]==max(truth,key=truth.get)==max(scores,key=scores.get);count+=1
            rows.append(dict(case=label,format=fmt,orders=6,certified_orders=count,nonpositive_intermediate_holds=holds))
    assert [r["certified_orders"] for r in rows[:4]]==[0,6,6,6]
    assert rows[4]["nonpositive_intermediate_holds"]==6
    return dict(evidence_class="ACTUAL_HOST_COMBINED_FINAL_COSINE_ENVELOPE",rows=rows,exact_stored_truth_only=True,finite_no_overflow_scope=True,original_component_uncertainty_not_included=True,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
