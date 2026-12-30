#!/usr/bin/env python3
"""Toy declared event list order/uniqueness versus next-state set."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    private=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=private.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-114",purpose="fixture-A",authority="synthetic-test-double",expires=105);fresh={**p,"nonce":"fresh"}
    prior=raw(dict(epoch=1,used_global=["previous"]));next_state=raw(dict(epoch=2,used_global=["previous",p["nonce"],"second"]))
    e=raw(dict(epoch=2,events=[p["nonce"],"second"]));expected=pin(e)
    rev=raw(dict(epoch=2,events=["second",p["nonce"]]));dup=raw(dict(epoch=2,events=[p["nonce"],"second",p["nonce"]]))
    def set_scope(x,b):
        d=json.loads(b);a=json.loads(prior);n=json.loads(next_state)
        return d["epoch"]==n["epoch"] and set(n["used_global"])==set(a["used_global"])|set(d["events"]) and x["nonce"] not in n["used_global"] and bound(pub,raw(x),private.sign(raw(x)),x,key)
    def strict(x,b,expect):
        if pin(b)!=expect:return False
        events=json.loads(b)["events"]
        return len(events)==len(set(events)) and set_scope(x,b)
    assert strict(fresh,e,expected) and not strict(p,e,expected)
    assert set_scope(fresh,rev) and set_scope(fresh,dup)
    assert not strict(fresh,rev,expected) and not strict(fresh,dup,pin(dup))
    assert strict(fresh,rev,pin(rev))
    return dict(evidence_class="ACTUAL_HOST_TRANSITION_EVENT_LIST_SCOPE",set_projection_loses_order_and_duplicates=True,independent_ordered_event_pin_denies_reorder=True,duplicate_event_denied_even_rehash=True,caller_replaced_order_pin_revives=True,correct_fresh_valid_old_denied=True,protected_event_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
