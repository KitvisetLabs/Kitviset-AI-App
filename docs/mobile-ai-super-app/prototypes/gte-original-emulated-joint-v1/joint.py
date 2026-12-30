#!/usr/bin/env python3
"""Joint enclosure of exact unrounded input cosine and stored emulated output."""
import json,math,sys,itertools
from fractions import Fraction as F
from pathlib import Path
root=Path(__file__).resolve().parent.parent
for d in ("gte-combined-final-envelope-v1","gte-fp16-signed-cosine-v1"):sys.path.insert(0,str(root/d))
from combined import interval,signed_square,stored,exact,emu,rnd,envelope
from cosine import interval as original_interval,reference
def packet():
    q=(.5,-.5,0.)
    cases=[("clear",q,{"a":(.6,.3,.1),"b":(.8,-.4,-.1)}),("near",q,{"a":(.70001,.3,.1),"b":(.70002,.3,-.1)}),("reverse",q,{"a":(.70002,.3,.1),"b":(.70001,.3,-.1)}),("tiny",(2**-24,0.,0.),{"a":(.5,-.5,.125),"b":(.25,.5,.125)})]
    rows=[]
    for label,qq,vs in cases:
        orig={i:original_interval(qq,v) for i,v in vs.items()};truth={i:reference(qq,v) for i,v in vs.items()}
        for i,o in orig.items():
            if o:assert o[0]<=truth[i]<=o[1]
        sq=stored(qq);sv={i:stored(v) for i,v in vs.items()}
        for fmt in ("e","f"):
            count=0;holds=0
            for sequence in itertools.permutations(range(3)):
                qn=emu(sq,sq,sequence,fmt);qe=envelope(sq,sq,fmt);joint={};scores={}
                for i,v in sv.items():
                    vn=emu(v,v,sequence,fmt);ve=envelope(v,v,fmt);d=emu(sq,v,sequence,fmt);de=envelope(sq,v,fmt)
                    z=interval(d,de,qn,qe,vn,ve,fmt)
                    if z is None or orig[i] is None:joint[i]=None;continue
                    den=rnd(rnd(math.sqrt(float(qn)),fmt)*rnd(math.sqrt(float(vn)),fmt),fmt);assert den>0
                    s=F.from_float(rnd(float(d)/den,fmt));scores[i]=signed_square(s)
                    assert z[0]<=s<=z[1]
                    joint[i]=(min(orig[i][0],signed_square(z[0])),max(orig[i][1],signed_square(z[1])))
                    assert joint[i][0]<=truth[i]<=joint[i][1] and joint[i][0]<=scores[i]<=joint[i][1]
                if any(v is None for v in joint.values()):holds+=1;continue
                winners=[i for i,b in joint.items() if all(b[0]>o[1] for j,o in joint.items() if i!=j)]
                if winners:assert winners[0]==max(truth,key=truth.get)==max(scores,key=scores.get);count+=1
            rows.append(dict(case=label,format=fmt,orders=6,certified_joint_orders=count,missing_interval_holds=holds))
    assert [r["certified_joint_orders"] for r in rows[:6]]==[6,6,0,0,0,0]
    assert rows[6]["missing_interval_holds"]==6
    return dict(evidence_class="ACTUAL_HOST_JOINT_ORIGINAL_EMULATED_COSINE",rows=rows,original_and_emulated_joint_hull=True,fixture_ids_fixed=True,no_native_or_model_inference=True)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
