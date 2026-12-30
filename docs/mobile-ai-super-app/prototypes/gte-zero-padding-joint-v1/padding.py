#!/usr/bin/env python3
"""Zero padding dimension transfer; exact cosine unchanged, uncertainty envelopes change."""
import json,sys,math
from fractions import Fraction as F
from pathlib import Path
root=Path(__file__).resolve().parent.parent
for d in ("gte-combined-final-envelope-v1","gte-fp16-signed-cosine-v1"):sys.path.insert(0,str(root/d))
from combined import interval,signed_square,stored,exact,emu,rnd,envelope
from cosine import interval as original_interval,reference
def pad(v,n):return tuple(v)+(0.,)*(n-len(v))
def packet():
    q=(.5,-.5,.25);vs={"a":(.70,.30,.25),"b":(.74,.30,.25)}
    rows=[];truth0={i:reference(q,v) for i,v in vs.items()}
    for n in (8,128,768):
        qq=pad(q,n);vv={i:pad(v,n) for i,v in vs.items()};truth={i:reference(qq,v) for i,v in vv.items()};assert truth==truth0
        orig={i:original_interval(qq,v) for i,v in vv.items()};sq=stored(qq);sv={i:stored(v) for i,v in vv.items()}
        for fmt in ("e","f"):
            count=0;holds=0;maxwidth=F(0)
            for seq in [tuple(range(n)),tuple(reversed(range(n)))]:
                qn=emu(sq,sq,seq,fmt);qe=envelope(sq,sq,fmt);joint={};scores={}
                for i,v in sv.items():
                    vn=emu(v,v,seq,fmt);ve=envelope(v,v,fmt);d=emu(sq,v,seq,fmt);de=envelope(sq,v,fmt);z=interval(d,de,qn,qe,vn,ve,fmt)
                    if z is None or orig[i] is None:joint[i]=None;continue
                    den=rnd(rnd(math.sqrt(float(qn)),fmt)*rnd(math.sqrt(float(vn)),fmt),fmt)
                    scores[i]=signed_square(F.from_float(rnd(float(d)/den,fmt)))
                    joint[i]=(min(orig[i][0],signed_square(z[0])),max(orig[i][1],signed_square(z[1])))
                    assert joint[i][0]<=truth[i]<=joint[i][1] and joint[i][0]<=scores[i]<=joint[i][1]
                    maxwidth=max(maxwidth,joint[i][1]-joint[i][0])
                if any(v is None for v in joint.values()):holds+=1;continue
                winners=[i for i,b in joint.items() if all(b[0]>o[1] for j,o in joint.items() if i!=j)]
                if winners:assert winners[0]==max(truth,key=truth.get)==max(scores,key=scores.get);count+=1
            rows.append(dict(dimension=n,format=fmt,orders=2,certified_orders=count,missing_holds=holds,max_joint_width=float(maxwidth),raw_two_vectors_fp16_bytes=4*n))
    hypothesis=(rows[0]["certified_orders"]==2 and rows[4]["certified_orders"]==0)
    assert all(0<=r["certified_orders"]<=r["orders"] for r in rows)
    assert all(rows[i]["max_joint_width"]<rows[i+2]["max_joint_width"] for i in (0,1,2,3) if rows[i+2]["missing_holds"]==0)
    return dict(evidence_class="ACTUAL_HOST_ZERO_PADDING_JOINT_TRANSFER",rows=rows,predeclared_fp16_transition_hypothesis=hypothesis,exact_original_rank=sorted(truth0,key=lambda i:-truth0[i]),exact_original_cosine_invariant=True,zero_padding_not_actual_model_embedding_dimension=True,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
