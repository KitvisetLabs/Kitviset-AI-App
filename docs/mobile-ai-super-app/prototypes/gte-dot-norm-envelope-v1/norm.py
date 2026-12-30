#!/usr/bin/env python3
"""Dot and squared-norm emulated error envelopes; no sqrt/division kernel claim."""
import json,sys,itertools
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-dot-error-envelope-v1"))
from envelope import stored,exact,emu,ss,envelope
def score_interval(dot,de,qn,qe,vn,ve):
    qlo,qhi=qn-qe,qn+qe;vlo,vhi=vn-ve,vn+ve
    if qlo<=0 or vlo<=0:return None
    corners=[d*abs(d)/den for d in (dot-de,dot+de) for den in (qlo*vlo,qhi*vhi)]
    return max(F(-1),min(corners)),min(F(1),max(corners))
def packet():
    q=stored((.5,.5,.5))
    cases=[("cancel",q,{"a":stored((.5,2**-13,-.5)),"b":stored((.5,2**-12,-.5))}),("clear",q,{"a":stored((.5,-.5,.125)),"b":stored((.5,.5,.125))}),("tiny-norm",stored((2**-24,0.,0.)),{"a":stored((.5,-.5,.125)),"b":stored((.25,.5,.125))})]
    rows=[]
    for label,qq,vs in cases:
        truth={i:ss(exact(qq,v),exact(qq,qq)*exact(v,v)) for i,v in vs.items()}
        for fmt in ("e","f"):
            count=0;holds=0
            for seq in itertools.permutations(range(3)):
                qn=emu(qq,qq,seq,fmt);qe=envelope(qq,qq,fmt);assert abs(qn-exact(qq,qq))<=qe
                bounds={}
                for i,v in vs.items():
                    vn=emu(v,v,seq,fmt);ve=envelope(v,v,fmt);assert abs(vn-exact(v,v))<=ve
                    d=emu(qq,v,seq,fmt);de=envelope(qq,v,fmt);assert abs(d-exact(qq,v))<=de
                    bounds[i]=score_interval(d,de,qn,qe,vn,ve)
                    if bounds[i]:assert bounds[i][0]<=truth[i]<=bounds[i][1]
                if any(v is None for v in bounds.values()):holds+=1;continue
                winners=[i for i,b in bounds.items() if all(b[0]>o[1] for j,o in bounds.items() if i!=j)]
                if winners:assert winners[0]==max(truth,key=truth.get);count+=1
            rows.append(dict(case=label,format=fmt,orders=6,certified_orders=count,nonpositive_norm_lower_holds=holds))
    assert [r["certified_orders"] for r in rows[:4]]==[0,6,6,6]
    assert rows[4]["nonpositive_norm_lower_holds"]==6 and rows[5]["nonpositive_norm_lower_holds"]==0
    return dict(evidence_class="ACTUAL_HOST_DOT_NORM_ERROR_ENVELOPE",rows=rows,stored_component_truth_only=True,sqrt_and_final_division_rounding_not_certified=True,model_inference=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
