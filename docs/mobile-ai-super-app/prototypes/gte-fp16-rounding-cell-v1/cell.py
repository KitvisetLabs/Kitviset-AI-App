#!/usr/bin/env python3
"""Exact binary16 rounding-cell overlap and top-1 precision admission."""
import json,struct
from fractions import Fraction as F
def bits(x):return struct.unpack("<H",struct.pack("<e",x))[0]
def val(x):return F.from_float(struct.unpack("<e",struct.pack("<H",x))[0])
def cell(x):
    if not 0<x<0x3c00:raise ValueError("fixture requires interior positive [0,1]")
    return ((val(x-1)+val(x))/2,(val(x)+val(x+1))/2)
def certify(source):
    rounded={i:bits(x) for i,x in source.items()}
    order=sorted(rounded,key=lambda i:(-rounded[i],i));cells={i:cell(x) for i,x in rounded.items()}
    win=order[0];lower=cells[win][0];other=max(cells[i][1] for i in order[1:])
    return dict(rounded_order=order,reference_order=sorted(source,key=lambda i:(-source[i],i)),bounds={i:[str(a),str(b)] for i,(a,b) in cells.items()},top1_certified=lower>other,certified_id=win if lower>other else None,gap_lower_bound=str(lower-other))
def packet():
    cases=[("clear",dict(a=.6,b=.71,c=.65)),("near",dict(a=.70001,b=.70002,c=.65)),("reverse",dict(a=.70002,b=.70001,c=.65)),("adjacent",dict(a=float(val(0x3999)),b=float(val(0x399a)),c=.65))]
    rows=[]
    for label,src in cases:
        z=certify(src);assert certify(dict(reversed(list(src.items()))))==z
        for i,x in src.items():
            lo,hi=cell(bits(x));assert lo<=F.from_float(x)<=hi
        if z["top1_certified"]:assert z["certified_id"]==z["reference_order"][0]
        rows.append(dict(case=label,**z))
    assert [r["top1_certified"] for r in rows]==[True,False,False,False]
    assert rows[1]["rounded_order"]==rows[2]["rounded_order"] and rows[1]["reference_order"]!=rows[2]["reference_order"]
    assert rows[3]["gap_lower_bound"]=="0"
    return dict(evidence_class="ACTUAL_HOST_FP16_ROUNDING_CELL_TOP1_ADMISSION",rows=rows,conservative_closed_intervals=True,original_scores_not_recovered=True,model_inference=0,actual_miracl_benchmark=False,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
