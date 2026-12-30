#!/usr/bin/env python3
"""Order-independent absolute dot rounding envelope for original small fixtures."""
import json,sys,itertools
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-fp16-dot-accumulation-v1"))
from accum import stored,exact,emu,ss
def envelope(q,v,fmt):
    u,eta=(F(1,2**11),F(1,2**25)) if fmt=="e" else (F(1,2**24),F(1,2**150))
    p=sum(abs(F.from_float(a)*F.from_float(b)) for a,b in zip(q,v));n=len(q)
    e=u*p+n*eta
    for _ in range(n):e+=u*(p+e)+eta
    return e
def packet():
    q=stored((.5,.5,.5))
    cases=[("cancel",{"a":stored((.5,2**-13,-.5)),"b":stored((.5,2**-12,-.5))}),("clear",{"a":stored((.5,-.5,.125)),"b":stored((.5,.5,.125))})]
    rows=[]
    for label,vs in cases:
        den={i:exact(q,q)*exact(v,v) for i,v in vs.items()};truth={i:ss(exact(q,v),den[i]) for i,v in vs.items()}
        for fmt in ("e","f"):
            eps={i:envelope(q,v,fmt) for i,v in vs.items()};count=0;worst=F(0)
            for seq in itertools.permutations(range(3)):
                dots={i:emu(q,v,seq,fmt) for i,v in vs.items()}
                for i,d in dots.items():
                    actual_error=abs(d-exact(q,vs[i]));assert actual_error<=eps[i];worst=max(worst,actual_error)
                bounds={i:(ss(d-eps[i],den[i]),ss(d+eps[i],den[i])) for i,d in dots.items()}
                winners=[i for i,b in bounds.items() if all(b[0]>o[1] for j,o in bounds.items() if i!=j)]
                if winners:assert winners[0]==max(truth,key=truth.get);count+=1
            rows.append(dict(case=label,format=fmt,all_reduction_orders=6,certified_orders=count,max_actual_dot_error=str(worst),absolute_error_envelopes={i:str(v) for i,v in eps.items()}))
    assert [r["certified_orders"] for r in rows]==[0,6,6,6]
    return dict(evidence_class="ACTUAL_HOST_ORDER_INDEPENDENT_DOT_ERROR_ENVELOPE",rows=rows,no_overflow_fixture_only=True,exact_norms_only=True,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
