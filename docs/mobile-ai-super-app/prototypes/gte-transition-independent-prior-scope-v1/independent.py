#!/usr/bin/env python3
"""Toy independently declared prior history distinct from transition self hash."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    private=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=private.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-112",purpose="fixture-A",authority="synthetic-test-double",expires=105);fresh={**p,"nonce":"fresh"}
    old=raw(dict(epoch=1,used_global=[p["nonce"]]));next_good=raw(dict(epoch=2,used_global=[p["nonce"],"other"]));next_bad=raw(dict(epoch=2,used_global=["other"]));alt=raw(dict(epoch=1,used_global=[]))
    expected_prior=pin(old)
    def admit(x,a,b,prior_pin):
        if pin(a)!=prior_pin:return False
        ad,bd=json.loads(a),json.loads(b)
        return bd["epoch"]==ad["epoch"]+1 and set(ad["used_global"])<=set(bd["used_global"]) and x["nonce"] not in bd["used_global"] and bound(pub,raw(x),private.sign(raw(x)),x,key)
    assert admit(fresh,old,next_good,expected_prior) and not admit(p,old,next_good,expected_prior)
    assert not admit(p,old,next_bad,expected_prior) and not admit(p,alt,next_bad,expected_prior)
    assert admit(p,alt,next_bad,pin(alt))
    return dict(evidence_class="ACTUAL_HOST_TRANSITION_INDEPENDENT_PRIOR_SCOPE",monotone_denies_drop_with_correct_prior=True,independent_prior_pin_denies_alternate_history=True,co_replaced_prior_revives=True,correct_fresh_valid_old_denied=True,actual_protected_prior_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
