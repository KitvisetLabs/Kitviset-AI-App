#!/usr/bin/env python3
"""Synthetic exact row-ID binding and retrieval metric scope, no inference."""
import hashlib,json,math,struct
# Original synthetic two-dimensional vectors and fixed qrels.
IDS=["a","b","c","d"]
VECTORS=[(1.0,0.0),(0.8,0.6),(0.6,0.8),(0.6,0.8)]
QRELS={"a":2,"b":1}
def fp16(v):return struct.pack("<"+"e"*len(v),*v)
def bind(ident,v):return hashlib.sha256(ident.encode()+b"\0"+v).hexdigest()
def contract(ids,rows,pins):
    return len(ids)==len(rows)==len(pins) and len(set(ids))==len(ids) and set(ids)==set(pins) and all(bind(i,v)==pins[i] for i,v in zip(ids,rows))
def rank(ids,rows):
    if len(ids)!=len(rows) or len(set(ids))!=len(ids):raise ValueError("identity")
    return [i for i,_ in sorted(((i,struct.unpack("<ee",v)[0]) for i,v in zip(ids,rows)),key=lambda x:(-x[1],x[0]))]
def metrics(order):
    def dcg(grades):return sum((2**g-1)/math.log2(i+2) for i,g in enumerate(grades))
    nd=dcg([QRELS.get(i,0) for i in order[:10]])/dcg(sorted(QRELS.values(),reverse=True))
    return dict(ndcg_at10=nd,recall_at100=len(set(order[:100])&set(QRELS))/len(QRELS),diagnostic_recall_at2=len(set(order[:2])&set(QRELS))/len(QRELS))
def packet():
    raw=list(map(fp16,VECTORS));pins={i:bind(i,v) for i,v in zip(IDS,raw)}
    perm=[2,0,3,1];ids=[IDS[i] for i in perm];rows=[raw[i] for i in perm]
    bad=raw[::-1]
    cases=[("original",IDS,raw,True),("reordered-paired",ids,rows,True),("reordered-with-wrong-ids",IDS,bad,False)]
    out=[]
    for name,ii,vv,want in cases:
        ok=contract(ii,vv,pins);assert ok==want
        order=rank(ii,vv);out.append(dict(case=name,bound_rows_accepted=ok,diagnostic_rank=order,metrics=metrics(order)))
    assert out[0]["diagnostic_rank"]==out[1]["diagnostic_rank"]==["a","b","c","d"]
    assert out[2]["metrics"]["ndcg_at10"]<out[0]["metrics"]["ndcg_at10"]
    assert out[2]["metrics"]["recall_at100"]==out[0]["metrics"]["recall_at100"]==1
    assert not contract(["a","a","c","d"],raw,pins) and not contract(IDS[:-1],raw[:-1],pins)
    return dict(evidence_class="ACTUAL_HOST_GTE_ROW_ID_METRIC_SCOPE",rows=out,duplicate_and_missing_id_denied=True,fp16_tie_break_by_passage_id=True,synthetic_qrels=QRELS,actual_miracl_benchmark=False,model_inference=0,corpus_downloaded=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
