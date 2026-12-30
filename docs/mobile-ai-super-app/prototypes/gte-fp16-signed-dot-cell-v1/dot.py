#!/usr/bin/env python3
"""Exact signed component rounding cells propagated into dot products."""
import json,struct,itertools
from fractions import Fraction as F
def bits(x):return struct.unpack("<H",struct.pack("<e",x))[0]
def val(x):return F.from_float(struct.unpack("<e",struct.pack("<H",x))[0])
def cell(x):
    b=bits(x);a=b&0x7fff
    if a==0:return -F(1,2**25),F(1,2**25)
    if a>=0x3c00:raise ValueError("interior only")
    lo,hi=(val(a-1)+val(a))/2,(val(a)+val(a+1))/2
    return (-hi,-lo) if b&0x8000 else (lo,hi)
def bound(q,v):
    ranges=[]
    for a,b in zip(q,v):
        aa,bb=cell(a),cell(b)
        products=[x*y for x,y in itertools.product(aa,bb)]
        ranges.append((min(products),max(products)))
    return sum(a for a,b in ranges),sum(b for a,b in ranges)
def actual(q,v):return sum(F.from_float(a)*F.from_float(b) for a,b in zip(q,v))
def certify(q,vs):
    scores={i:actual(q,v) for i,v in vs.items()};bounds={i:bound(q,v) for i,v in vs.items()}
    assert all(bounds[i][0]<=s<=bounds[i][1] for i,s in scores.items())
    winners=[i for i,(lo,_) in bounds.items() if all(lo>other[1] for j,other in bounds.items() if j!=i)]
    assert len(winners)<=1
    if winners:assert winners[0]==max(scores,key=scores.get)
    return dict(reference_order=sorted(scores,key=lambda i:(-scores[i],i)),bounds={i:[str(a),str(b)] for i,(a,b) in bounds.items()},certified_id=winners[0] if winners else None)
def packet():
    q=(.5,-.5,0.0)
    cases=[("clear",dict(a=(.6,.3,.1),b=(.8,-.4,-.1))),("near",dict(a=(.70001,.3,.1),b=(.70002,.3,-.1))),("reverse",dict(a=(.70002,.3,.1),b=(.70001,.3,-.1)))]
    rows=[]
    for label,vs in cases:
        z=certify(q,vs);assert z==certify(q,dict(reversed(list(vs.items()))))
        rows.append(dict(case=label,**z))
    assert [r["certified_id"] for r in rows]==["b",None,None]
    assert rows[1]["reference_order"]!=rows[2]["reference_order"] and rows[1]["bounds"]==rows[2]["bounds"]
    lo,hi=bound((0.0,),(-.5,));assert lo<0<hi
    return dict(evidence_class="ACTUAL_HOST_SIGNED_FP16_DOT_CELL_ADMISSION",rows=rows,zero_sign_crossing_bound=[str(lo),str(hi)],conservative_closed_intervals=True,cosine_normalization_or_accumulation_not_certified=True,model_inference=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
