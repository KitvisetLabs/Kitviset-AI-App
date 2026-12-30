#!/usr/bin/env python3
"""Synthetic cache byte binding: revisions and token counts alone insufficient."""
import hashlib,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"dory-loop-cache-scope-v1"))
from cache_scope import plan,MODEL,RUNTIME,sha
FIELDS=("artifact","runtime","tokenizer","history","prompt")
def digest(b):return hashlib.sha256(b).hexdigest()
def pin(data):return {k:digest(v) for k,v in data.items()}
def key(p,data,expected):
    status,old=plan(p)
    if old is None:return status,None
    if set(data)!=set(FIELDS) or set(expected)!=set(FIELDS):return "missing-byte-scope",None
    if any(not isinstance(expected[k],str) or not re.fullmatch(r"[0-9a-f]{64}",expected[k]) for k in FIELDS):return "invalid-byte-pin",None
    if p["prompt_fingerprint"]!=expected["prompt"] or pin(data)!=expected:return "consumed-byte-mismatch",None
    return "synthetic-key-only",sha(dict(plan_key=old,exact_bytes=expected))
def packet():
    data={"artifact":b"fixture model bytes","runtime":b"fixture runtime bytes","tokenizer":b"fixture tokenizer bytes","history":b"invented history A","prompt":b"invented prompt"}
    expected=pin(data);p=dict(model_revision=MODEL,runtime_revision=RUNTIME,loops=2,cache_mode="per_loop",language="en",prompt_tokens=128,history_tokens=256,output_limit=512,context_limit=4096,prompt_fingerprint=expected["prompt"])
    base=key(p,data,expected)[1];assert base
    rows=[]
    for field in ("artifact","runtime","tokenizer","history"):
        modified={**data,field:data[field]+b"x"}
        status,cross=key(p,modified,expected);assert status=="consumed-byte-mismatch" and cross is None
        status,new=key(p,modified,pin(modified));assert status=="synthetic-key-only" and new!=base
        rows.append(dict(case=field,prior_plan_key_same=True,changed_bytes_with_old_pin_denied=True,independent_fixture_pin_key_distinct=True,real_cache_authorized=False))
    assert key(p,{k:v for k,v in data.items() if k!="history"},expected)==("missing-byte-scope",None)
    assert key(p,data,{**expected,"artifact":"z"*64})==("invalid-byte-pin",None)
    bad_prompt={**p,"prompt_fingerprint":"z"*64};assert plan(bad_prompt)[1] and key(bad_prompt,data,expected)==("consumed-byte-mismatch",None)
    return dict(evidence_class="ACTUAL_HOST_DORY_CACHE_BYTE_BINDING",rows=rows,missing_history_denied=True,nonhex_pin_denied=True,prior_nonhex_prompt_acceptance_falsified=True,actual_artifact_bytes=0,actual_runtime_binary=None,actual_model_inference=0,native_devices=0,real_cache_authorized=False)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
