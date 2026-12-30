#!/usr/bin/env python3
"""Verified zero-term skip shrinks execution envelope, original-cell bounds retained."""
import json,sys,math
from fractions import Fraction as F
from pathlib import Path
root=Path(__file__).resolve().parent.parent
for d in ("gte-combined-final-envelope-v1","gte-fp16-signed-cosine-v1"):sys.path.insert(0,str(root/d))
from combined import interval,signed_square,stored,exact,emu,rnd,envelope
from cosine import interval as original_interval,reference
def pad(v,n):return tuple(v)+(0.,)*(n-len(v))
def active(a,b,seq):return tuple(i for i in seq if a[i]!=0 and b[i]!=0)
def skipped(a,b,seq,fmt):
    ids=active(a,b,seq);got=emu(a,b,ids,fmt);full=emu(a,b,seq,fmt);assert got==full
    x=tuple(a[i] for i in ids);y=tuple(b[i] for i in ids)
    e=envelope(x,y,fmt)
    assert abs(got-exact(a,b))<=e
    return got,e,len(ids)
def packet():
    q=(.5,-.5,.25);vs={"a":(.70,.30,.25),"b":(.74,.30,.25)};rows=[]
    for n in (8,128,768):
        qq=pad(q,n);vv={i:pad(v,n) for i,v in vs.items()};truth={i:reference(qq,v) for i,v in vv.items()}
        orig={i:original_interval(qq,v) for i,v in vv.items()};sq=stored(qq);sv={i:stored(v) for i,v in vv.items()}
        for fmt in ("e","f"):
            count=0;maxwidth=F(0);active_counts=set()
            for seq in [tuple(range(n)),tuple(reversed(range(n)))]:
                qn,qe,qcount=skipped(sq,sq,seq,fmt);joint={};scores={}
                for i,v in sv.items():
                    vn,ve,vcount=skipped(v,v,seq,fmt);d,de,dcount=skipped(sq,v,seq,fmt)
                    active_counts.update((qcount,vcount,dcount))
                    z=interval(d,de,qn,qe,vn,ve,fmt);assert z and orig[i]
                    den=rnd(rnd(math.sqrt(float(qn)),fmt)*rnd(math.sqrt(float(vn)),fmt),fmt)
                    scores[i]=signed_square(F.from_float(rnd(float(d)/den,fmt)))
                    joint[i]=(min(orig[i][0],signed_square(z[0])),max(orig[i][1],signed_square(z[1])))
                    assert joint[i][0]<=truth[i]<=joint[i][1] and joint[i][0]<=scores[i]<=joint[i][1]
                    maxwidth=max(maxwidth,joint[i][1]-joint[i][0])
                winners=[i for i,b in joint.items() if all(b[0]>o[1] for j,o in joint.items() if i!=j)]
                if winners:assert winners[0]==max(truth,key=truth.get)==max(scores,key=scores.get);count+=1
            rows.append(dict(dimension=n,format=fmt,orders=2,certified_orders=count,max_joint_width=float(maxwidth),active_product_counts=sorted(active_counts),skipped_zero_terms=n-3))
    assert all(r["active_product_counts"]==[3] for r in rows)
    assert all(rows[i]["max_joint_width"]<=rows[i+2]["max_joint_width"] for i in (0,1,2,3))
    return dict(evidence_class="ACTUAL_HOST_VERIFIED_ZERO_TERM_ENVELOPE",rows=rows,all_skipped_and_full_emulated_sums_equal=True,original_zero_cells_not_removed=True,no_native_or_model_inference=True)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
