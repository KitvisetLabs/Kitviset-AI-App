#!/usr/bin/env python3
"""Toy independently declared count cannot detect equal-length event replacement."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    private=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=private.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-117",purpose="fixture-A",authority="synthetic-test-double",expires=105);fresh={**p,"nonce":"fresh"}
    prior=raw(dict(epoch=1,used_global=["previous"]))
    e=raw(dict(epoch=2,events=[p["nonce"],"second"]));n=raw(dict(epoch=2,used_global=["previous",p["nonce"],"second"]))
    miss=raw(dict(epoch=2,events=["toy-118","second"]));nmiss=raw(dict(epoch=2,used_global=["previous","toy-118","second"]))
    def gate(x,event,post,event_pin,next_pin,count):
        d=json.loads(event);a=json.loads(prior);z=json.loads(post);ev=d["events"]
        return len(ev)==count and pin(event)==event_pin and pin(post)==next_pin and d["epoch"]==z["epoch"]==a["epoch"]+1 and len(ev)==len(set(ev)) and not set(ev)&set(a["used_global"]) and set(z["used_global"])==set(a["used_global"])|set(ev) and x["nonce"] not in z["used_global"] and bound(pub,raw(x),private.sign(raw(x)),x,key)
    assert gate(fresh,e,n,pin(e),pin(n),2) and not gate(p,e,n,pin(e),pin(n),2)
    assert len(miss)==len(e) and len(nmiss)==len(n)
    assert gate(p,miss,nmiss,pin(miss),pin(nmiss),2)
    assert not gate(p,miss,nmiss,pin(e),pin(nmiss),2) and not gate(p,miss,nmiss,pin(miss),pin(n),2)
    return dict(evidence_class="ACTUAL_HOST_EVENT_EQUAL_LENGTH_SCOPE",independent_count=2,event_bytes=len(e),next_bytes=len(n),replacement_same_count_and_bytes=True,co_replaced_pins_revive=True,independent_event_or_next_pin_denies=True,correct_fresh_valid_old_denied=True,protected_event_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
