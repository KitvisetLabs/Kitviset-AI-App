#!/usr/bin/env python3
"""Synthetic cache result envelope; exact key alone does not authenticate value."""
import hashlib,json,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"dory-cache-byte-binding-v1"))
from binding import key,pin,digest,MODEL,RUNTIME
H=struct.Struct("<4sQI32s32s")
def envelope(k,epoch,body):return H.pack(b"KCV1",epoch,len(body),bytes.fromhex(k),hashlib.sha256(body).digest())+body
def inspect(blob,k,epoch,expected_body):
    if type(epoch) is not int or epoch<1 or expected_body is None or len(blob)<H.size:return False
    magic,e,n,kk,bh=H.unpack_from(blob);body=blob[H.size:]
    return magic==b"KCV1" and e==epoch and n==len(body) and kk.hex()==k and bh.hex()==expected_body and digest(body)==expected_body
def packet():
    data={"artifact":b"fixture model bytes","runtime":b"fixture runtime bytes","tokenizer":b"fixture tokenizer bytes","history":b"invented history A","prompt":b"invented prompt"}
    expected=pin(data);p=dict(model_revision=MODEL,runtime_revision=RUNTIME,loops=2,cache_mode="per_loop",language="en",prompt_tokens=128,history_tokens=256,output_limit=512,context_limit=4096,prompt_fingerprint=expected["prompt"])
    k=key(p,data,expected)[1];assert k
    changed={**data,"history":b"invented history B"};k2=key(p,changed,pin(changed))[1];assert k2!=k
    body=b"synthetic opaque cache result";other=b"alternate synthetic cache result";bp=digest(body);good=envelope(k,2,body)
    cases=[
      ("exact",good,k,2,bp,True),("mutated-body",good[:-1]+b"x",k,2,bp,False),
      ("rehashed-candidate",envelope(k,2,other),k,2,bp,False),("stale-epoch",good,k,3,bp,False),
      ("changed-history-key",good,k2,2,bp,False),("unknown-expected-body",good,k,2,None,False),
      ("trailing",good+b"x",k,2,bp,False),("short",good[:-1],k,2,bp,False),
      ("independently-new-fixture",envelope(k2,3,other),k2,3,digest(other),True),
    ]
    rows=[]
    for label,b,expected_key,epoch,pin_body,want in cases:
        ok=inspect(b,expected_key,epoch,pin_body);assert ok==want
        rows.append(dict(case=label,synthetic_value_eligible=ok,actual_cache_authorized=False))
    return dict(evidence_class="ACTUAL_HOST_DORY_CACHE_RESULT_BINDING",rows=rows,header_bytes=H.size,synthetic_payload_bytes=len(body),synthetic_total_bytes=len(good),actual_runtime_cache=False,actual_model_inference=0,native_devices=0,actual_weight_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
