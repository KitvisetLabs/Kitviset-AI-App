#!/usr/bin/env python3
"""Toy monotone overlay transition vs source provenance."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    private=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=private.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-111",purpose="fixture-A",authority="synthetic-test-double",expires=105);fresh={**p,"nonce":"fresh"}
    scope=lambda x:pin(raw({k:x[k] for k in ("head","generation","purpose","authority")}))
    old=raw(dict(epoch=1,used_global=[p["nonce"]]));good=raw(dict(epoch=2,used_global=[p["nonce"],"other"]));bad=raw(dict(epoch=2,used_global=["other"]));altold=raw(dict(epoch=1,used_global=[]));scopes=raw(dict(epoch=2,scopes=[scope(p)]))
    def manifest(a,b):return pin(raw(dict(prior=pin(a),next=pin(b),scopes=pin(scopes))))
    expected=manifest(old,good)
    def admit(x,a,b,e):
        if manifest(a,b)!=e:return False
        ad,bd=json.loads(a),json.loads(b)
        return bd["epoch"]==ad["epoch"]+1 and set(ad["used_global"])<=set(bd["used_global"]) and x["nonce"] not in bd["used_global"] and scope(x) in json.loads(scopes)["scopes"] and bound(pub,raw(x),private.sign(raw(x)),x,key)
    assert admit(fresh,old,good,expected) and not admit(p,old,good,expected)
    assert not admit(p,old,bad,manifest(old,bad))
    assert not admit(p,altold,bad,expected) and admit(p,altold,bad,manifest(altold,bad))
    return dict(evidence_class="ACTUAL_HOST_TRANSITION_MONOTONE_OVERLAY_SCOPE",correct_fresh_valid_old_denied=True,monotone_check_denies_dropped_prior_nonce_even_rehash=True,independent_expected_pin_denies_co_replaced_prior_next=True,co_replaced_prior_next_revives=True,protected_transition_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
