#!/usr/bin/env python3
"""Synthetic near-tie storage precision effect with fixed passage IDs/qrels."""
import hashlib,json,math,struct
IDS=["a","b","c","d"];QRELS={"b":2,"c":1}
def packet_rows(vals,fmt):
    return {i:struct.pack("<"+fmt*2,v,math.sqrt(1-v*v)) for i,v in zip(IDS,vals)}
def rank(rows,fmt):
    return sorted(rows,key=lambda i:(-struct.unpack("<"+fmt*2,rows[i])[0],i))
def metrics(order):
    def dcg(g):return sum((2**v-1)/math.log2(i+2) for i,v in enumerate(g))
    return dict(ndcg_at10=dcg([QRELS.get(i,0) for i in order])/dcg([2,1]),recall_at100=1.0,diagnostic_recall_at1=float(order[0] in QRELS))
def packet():
    cases=[("clear",(0.6,0.71,0.65,0.5)),("near-tie",(0.70001,0.70002,0.65,0.5)),("reverse-near-tie",(0.70002,0.70001,0.65,0.5))]
    out=[]
    for name,vals in cases:
        d={}
        for fmt in ("f","e"):
            rows=packet_rows(vals,fmt);order=rank(rows,fmt)
            assert rank(dict(reversed(list(rows.items()))),fmt)==order
            d[fmt]=dict(order=order,metric=metrics(order),raw_vector_bytes=sum(map(len,rows.values())),score_a=struct.unpack("<"+fmt*2,rows["a"])[0],score_b=struct.unpack("<"+fmt*2,rows["b"])[0],row_id_digest={i:hashlib.sha256(i.encode()+b"\0"+v).hexdigest() for i,v in rows.items()})
        out.append(dict(case=name,fp32=d["f"],fp16=d["e"]))
    assert out[0]["fp32"]["order"]==out[0]["fp16"]["order"]
    assert out[1]["fp32"]["order"][0]=="b" and out[1]["fp16"]["order"][0]=="a"
    assert out[1]["fp16"]["score_a"]==out[1]["fp16"]["score_b"]
    assert out[1]["fp16"]["metric"]["ndcg_at10"]<out[1]["fp32"]["metric"]["ndcg_at10"]
    assert out[2]["fp32"]["order"]==out[2]["fp16"]["order"]
    return dict(evidence_class="ACTUAL_HOST_SYNTHETIC_FP16_NEAR_TIE_RANKING",rows=out,synthetic_qrels=QRELS,stable_id_tie_break=True,actual_miracl_benchmark=False,model_inference=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
