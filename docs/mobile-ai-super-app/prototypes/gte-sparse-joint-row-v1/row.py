#!/usr/bin/env python3
"""Sparse higher-dimensional joint uncertainty with stored row identity pins."""
import hashlib,json,math,struct,sys
from fractions import Fraction as F
from pathlib import Path
root=Path(__file__).resolve().parent.parent
for d in ("gte-combined-final-envelope-v1","gte-fp16-signed-cosine-v1"):sys.path.insert(0,str(root/d))
from combined import interval,signed_square,stored,exact,emu,rnd,envelope
from cosine import interval as original_interval,reference
def bind(i,v):
    return hashlib.sha256(i.encode()+b"\0"+struct.pack("<I",len(v))+struct.pack("<"+"e"*len(v),*v)).hexdigest()
def contract(rows,pins,n):
    ids=[i for i,v in rows]
    return len(ids)==len(set(ids))==len(pins) and set(ids)==set(pins) and all(len(v)==n and bind(i,v)==pins[i] for i,v in rows)
def packet():
    q=(.5,-.5,0.,.25,0.,0.,0.,0.)
    cases=[("clear",{"a":(.6,.3,.1,0.,0.,0.,0.,0.),"b":(.8,-.4,-.1,.25,0.,0.,0.,0.)}),("near",{"a":(.70001,.3,.1,.25,0.,0.,0.,0.),"b":(.70002,.3,.1,.25,0.,0.,0.,0.)}),("reverse",{"a":(.70002,.3,.1,.25,0.,0.,0.,0.),"b":(.70001,.3,.1,.25,0.,0.,0.,0.)})]
    rows=[];pinsets={}
    for label,vs in cases:
        sv={i:stored(v) for i,v in vs.items()};sq=stored(q);pins={i:bind(i,v) for i,v in sv.items()};pinsets[label]=pins
        assert contract(list(sv.items()),pins,8) and contract(list(reversed(list(sv.items()))),pins,8)
        assert not contract([("a",sv["a"]),("a",sv["b"])],pins,8)
        assert not contract([("a",sv["a"][:-1]),("b",sv["b"])],pins,8)
        swap=contract([("a",sv["b"]),("b",sv["a"])],pins,8)
        truth={i:reference(q,v) for i,v in vs.items()};orig={i:original_interval(q,v) for i,v in vs.items()}
        for fmt in ("e","f"):
            count=0
            for seq in [tuple(range(8)),tuple(reversed(range(8))),(0,4,1,5,2,6,3,7)]:
                qn=emu(sq,sq,seq,fmt);qe=envelope(sq,sq,fmt);joint={};scores={}
                for i,v in sv.items():
                    vn=emu(v,v,seq,fmt);ve=envelope(v,v,fmt);d=emu(sq,v,seq,fmt);de=envelope(sq,v,fmt)
                    z=interval(d,de,qn,qe,vn,ve,fmt);assert z and orig[i]
                    den=rnd(rnd(math.sqrt(float(qn)),fmt)*rnd(math.sqrt(float(vn)),fmt),fmt);scores[i]=signed_square(F.from_float(rnd(float(d)/den,fmt)))
                    joint[i]=(min(orig[i][0],signed_square(z[0])),max(orig[i][1],signed_square(z[1])))
                    assert joint[i][0]<=truth[i]<=joint[i][1] and joint[i][0]<=scores[i]<=joint[i][1]
                winners=[i for i,b in joint.items() if all(b[0]>o[1] for j,o in joint.items() if i!=j)]
                if winners:assert winners[0]==max(truth,key=truth.get)==max(scores,key=scores.get);count+=1
            rows.append(dict(case=label,format=fmt,orders=3,certified_joint_orders=count,swapped_stored_rows_pass=swap,original_rank=sorted(truth,key=lambda i:-truth[i]),raw_vector_bytes=32))
    assert [r["certified_joint_orders"] for r in rows]==[3,3,0,0,0,0]
    assert not rows[0]["swapped_stored_rows_pass"] and all(r["swapped_stored_rows_pass"] for r in rows[2:])
    assert pinsets["near"]==pinsets["reverse"] and rows[2]["original_rank"]!=rows[4]["original_rank"]
    return dict(evidence_class="ACTUAL_HOST_SPARSE_JOINT_ROW_ID_BINDING",rows=rows,dimension=8,near_reverse_same_pins=True,fixture_pins_not_external_authority=True,duplicate_and_wrong_width_denied=True,model_inference=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
