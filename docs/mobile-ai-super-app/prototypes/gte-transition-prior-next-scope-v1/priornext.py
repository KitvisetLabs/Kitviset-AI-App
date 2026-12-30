#!/usr/bin/env python3
"""Toy prior/next pair declaration and transition ancestry."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    private=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=private.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-110",purpose="fixture-A",authority="synthetic-test-double",expires=105);q={**p,"nonce":"fresh"}
    scope=lambda x:pin(raw({k:x[k] for k in ("head","generation","purpose","authority")}))
    prior=raw(dict(epoch=1,used_global=[]));next_good=raw(dict(epoch=2,used_global=[p["nonce"]]));next_bad=raw(dict(epoch=2,used_global=[]));scopes=raw(dict(epoch=2,scopes=[scope(p)]))
    def transition(old,new,s):return raw(dict(prior=pin(old),next=pin(new),scopes=pin(s),epoch=2))
    expected=pin(transition(prior,next_good,scopes))
    def admit(x,old,new,s,e):
        if pin(transition(old,new,s))!=e:return False
        od,nd,sd=map(json.loads,(old,new,s))
        if nd["epoch"]!=od["epoch"]+1 or sd["epoch"]!=nd["epoch"]:return False
        return x["nonce"] not in nd["used_global"] and scope(x) in sd["scopes"] and bound(pub,raw(x),private.sign(raw(x)),x,key)
    assert admit(q,prior,next_good,scopes,expected) and not admit(p,prior,next_good,scopes,expected)
    assert not admit(p,prior,next_bad,scopes,expected) and admit(p,prior,next_bad,scopes,pin(transition(prior,next_bad,scopes)))
    wrong_prior=raw(dict(epoch=0,used_global=[]));assert not admit(q,wrong_prior,next_good,scopes,pin(transition(wrong_prior,next_good,scopes)))
    return dict(evidence_class="ACTUAL_HOST_TRANSITION_PRIOR_NEXT_SCOPE",current_expected_transition_denies_alternate_same_epoch=True,co_replaced_prior_next_manifest_revives=True,wrong_prior_epoch_denied=True,correct_fresh_valid_old_denied=True,protected_transition_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
