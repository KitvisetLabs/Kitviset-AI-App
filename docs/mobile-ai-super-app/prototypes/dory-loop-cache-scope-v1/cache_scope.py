#!/usr/bin/env python3
"""Source-scoped Dory planning and synthetic cache key partition; no inference."""
import hashlib,json
MODEL="c54007852fd390fc32b80d2174e755cc09a29484"
RUNTIME="c7a2009584dce855eb7dece379010e89f1ceb521"
def sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def plan(p):
    if p.get("model_revision")!=MODEL or p.get("runtime_revision")!=RUNTIME:return "pin-mismatch",None
    if type(p.get("loops")) is not int or not 1<=p["loops"]<=4:return "loop-scope",None
    if p.get("cache_mode") not in ("per_loop","last_loop"):return "cache-mode-unknown",None
    if p.get("language")!="en":return "language-evidence-unavailable",None
    keys=("prompt_tokens","history_tokens","output_limit","context_limit")
    if any(type(p.get(k)) is not int or p[k]<0 for k in keys):return "invalid-token-budget",None
    if p["context_limit"]<=0 or p["context_limit"]>262144 or sum(p[k] for k in keys[:3])>p["context_limit"]:return "context-budget",None
    if not isinstance(p.get("prompt_fingerprint"),str) or len(p["prompt_fingerprint"])!=64:return "prompt-scope",None
    # Synthetic cache identity, not actual runtime cache format or real artifact digest.
    return "documented-plan-only",sha({k:p[k] for k in ("model_revision","runtime_revision","loops","cache_mode","language","prompt_fingerprint","prompt_tokens","history_tokens","output_limit","context_limit")})
def packet():
    base=dict(model_revision=MODEL,runtime_revision=RUNTIME,loops=2,cache_mode="per_loop",language="en",prompt_tokens=128,history_tokens=256,output_limit=512,context_limit=4096,prompt_fingerprint=sha("invented prompt"))
    cases=[
      ("exact",base,"documented-plan-only"),("four-loops",{**base,"loops":4},"documented-plan-only"),("last-loop",{**base,"cache_mode":"last_loop"},"documented-plan-only"),
      ("different-context",{**base,"context_limit":8192},"documented-plan-only"),("runtime-unpinned",{**base,"runtime_revision":None},"pin-mismatch"),
      ("wrong-model",{**base,"model_revision":"a"*40},"pin-mismatch"),("invalid-loop",{**base,"loops":5},"loop-scope"),("boolean-loop",{**base,"loops":True},"loop-scope"),
      ("thai-unverified",{**base,"language":"th"},"language-evidence-unavailable"),("cache-unknown",{**base,"cache_mode":None},"cache-mode-unknown"),("context-overrun",{**base,"output_limit":4096},"context-budget"),
    ]
    rows=[];keys=[]
    for name,p,want in cases:
        status,key=plan(p);assert status==want
        if key:keys.append(key)
        rows.append(dict(case=name,status=status,synthetic_cache_key=key,naive_prompt_key=p["prompt_fingerprint"],actual_device_eligible=False))
    assert len(keys)==len(set(keys))==4 and len(set(r["naive_prompt_key"] for r in rows))==1
    return dict(evidence_class="ACTUAL_HOST_DORY_LOOP_CACHE_SCOPE",rows=rows,source_documented_plan_only=True,actual_artifact_hash=None,actual_runtime_binary=None,actual_cache_behavior=None,actual_model_inference=0,native_devices=0,weights_downloaded=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
