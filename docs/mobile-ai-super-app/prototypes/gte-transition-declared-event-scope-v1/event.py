#!/usr/bin/env python3
"""Toy independently declared transition event beyond monotonicity."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    private=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=private.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-113",purpose="fixture-A",authority="synthetic-test-double",expires=105);fresh={**p,"nonce":"fresh"}
    old=raw(dict(epoch=1,used_global=["previous"]));good=raw(dict(epoch=2,used_global=["previous",p["nonce"]]));missing=raw(dict(epoch=2,used_global=["previous"]))
    prior_pin=pin(old);event=raw(dict(epoch=2,consumed=p["nonce"]));event_pin=pin(event)
    def base(x,a,b):
        ad,bd=json.loads(a),json.loads(b)
        return pin(a)==prior_pin and bd["epoch"]==ad["epoch"]+1 and set(ad["used_global"])<=set(bd["used_global"]) and x["nonce"] not in bd["used_global"] and bound(pub,raw(x),private.sign(raw(x)),x,key)
    def exact(x,a,b,d,expected):
        if pin(d)!=expected:return False
        ad,bd,ed=map(json.loads,(a,b,d))
        return ed["epoch"]==bd["epoch"] and set(bd["used_global"])==set(ad["used_global"])|{ed["consumed"]} and base(x,a,b)
    assert base(p,old,missing) and not exact(p,old,missing,event,event_pin)
    assert exact(fresh,old,good,event,event_pin) and not exact(p,old,good,event,event_pin)
    other=raw(dict(epoch=2,consumed="previous"));assert not exact(p,old,missing,other,event_pin) and exact(p,old,missing,other,pin(other))
    return dict(evidence_class="ACTUAL_HOST_TRANSITION_DECLARED_EVENT_SCOPE",monotone_only_omission_revives=True,independent_declared_event_denies_missing=True,correct_next_fresh_valid_old_denied=True,co_replaced_event_revives=True,protected_event_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
