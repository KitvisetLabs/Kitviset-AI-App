#!/usr/bin/env python3
"""Synthetic CLS axis/ID contract and raw FP16 storage arithmetic; no model inference."""
import json,math
WIDTH=768
def normalize(row):
    norm=math.hypot(*row)
    if not math.isfinite(norm) or norm<=0:return None
    out=[x/norm for x in row]
    if not all(math.isfinite(v) for v in out):return None
    return out
def contract(rows,ids,expected_ids,d,expected_vectors):
    if len(rows)!=len(expected_ids) or ids!=expected_ids or len(set(ids))!=len(ids):return False
    for ident,row in zip(ids,rows):
        if row is None or len(row)!=d or not all(math.isfinite(v) for v in row):return False
        if abs(math.hypot(*row)-1)>1e-12 or row!=expected_vectors[ident]:return False
    return True
def packet():
    rows=[]
    for batch in (3,130):
        for d in (128,256,768):
            ids=[f"fixture-passage-{i}" for i in range(batch)]
            cls=[[float(1+(j+i)%17) for j in range(WIDTH)] for i in range(batch)]
            good=[normalize(row[:d]) for row in cls];bad=[normalize(row) for row in cls[:d]]
            expected=dict(zip(ids,good))
            assert contract(good,ids,ids,d,expected)
            badids=ids[:d];accepted=contract(bad,badids,ids,d,expected)
            assert accepted==(d==WIDTH and batch<=d)
            wrong_id=ids[::-1];assert not contract(good,wrong_id,ids,d,expected)
            corrupted=list(good);corrupted[0]=normalize([0.0]*d);assert not contract(corrupted,ids,ids,d,expected)
            corrupted[0]=[float("nan")]+good[0][1:];assert not contract(corrupted,ids,ids,d,expected)
            rows.append(dict(batch=batch,requested_width=d,prior_axis_rows=len(bad),prior_axis_width=len(bad[0]),prior_axis_accepted=accepted,correct_rows=len(good),correct_width=len(good[0]),stable_passage_ids=True,finite_unit_norm=True,wrong_id_zero_nonfinite_denied=3))
    corpus=542166
    return dict(evidence_class="ACTUAL_HOST_GTE_DENSE_AXIS_THAI_BUDGET",rows=rows,external_metadata=dict(miracl_th_dev_queries=733,corpus_passages=corpus,anserini_bm25_ndcg_at10=0.4838,anserini_bm25_recall_at100=0.8874,local_benchmark_ran=False),raw_fp16_only=[dict(width=d,bytes=corpus*d*2) for d in (128,256,768)],actual_corpus_downloaded=0,actual_model_inference=0,native_devices=0,actual_weight_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
