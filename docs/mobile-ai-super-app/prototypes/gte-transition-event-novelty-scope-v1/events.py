#!/usr/bin/env python3
"""Toy ordered event declaration must also be novel relative to prior ledger."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    private=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=private.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-115",purpose="fixture-A",authority="synthetic-test-double",expires=105);fresh={**p,"nonce":"fresh"}
    prior=raw(dict(epoch=1,used_global=["previous"]));next_state=raw(dict(epoch=2,used_global=["previous",p["nonce"],"second"]))
    e=raw(dict(epoch=2,events=[p["nonce"],"second"]));expected=pin(e)
    redundant=raw(dict(epoch=2,events=["previous",p["nonce"],"second"]))
    def ordered(x,b,expect):
        d=json.loads(b);a=json.loads(prior);n=json.loads(next_state);events=d["events"]
        return pin(b)==expect and d["epoch"]==n["epoch"] and len(events)==len(set(events)) and set(n["used_global"])==set(a["used_global"])|set(events) and x["nonce"] not in n["used_global"] and bound(pub,raw(x),private.sign(raw(x)),x,key)
    def strict(x,b,expect):
        return ordered(x,b,expect) and not set(json.loads(b)["events"])&set(json.loads(prior)["used_global"])
    assert strict(fresh,e,expected) and not strict(p,e,expected)
    assert ordered(fresh,redundant,pin(redundant)) and not strict(fresh,redundant,pin(redundant))
    assert not ordered(fresh,redundant,expected)
    return dict(evidence_class="ACTUAL_HOST_EVENT_NOVELTY_SCOPE",unique_ordered_rehash_allows_redundant_prior_event=True,independent_event_pin_denies=True,prior_disjointness_denies_even_rehash=True,correct_fresh_valid_old_denied=True,protected_event_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
