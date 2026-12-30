#!/usr/bin/env python3
"""Toy transition pair manifest versus independently valid mismatched snapshots."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    private=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=private.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-109",purpose="fixture-A",authority="synthetic-test-double",expires=105);q={**p,"purpose":"fixture-B"};fresh={**q,"nonce":"fresh"}
    scope=lambda x:pin(raw({k:x[k] for k in ("head","generation","purpose","authority")}))
    o1=raw(dict(epoch=1,used_global=[]));o2=raw(dict(epoch=2,used_global=[p["nonce"]]))
    s1=raw(dict(epoch=1,scopes=[scope(p)]));s2=raw(dict(epoch=2,scopes=sorted([scope(p),scope(q)])))
    def manifest(o,s,epoch):return raw(dict(epoch=epoch,overlay=pin(o),scopes=pin(s)))
    expected=pin(manifest(o2,s2,2))
    def independent(x,o,s,op,sp):
        if pin(o)!=op or pin(s)!=sp:return False
        od,sd=json.loads(o),json.loads(s)
        return x["nonce"] not in od["used_global"] and scope(x) in sd["scopes"] and bound(pub,raw(x),private.sign(raw(x)),x,key)
    def paired(x,o,s,epoch,m):
        if pin(manifest(o,s,epoch))!=m or json.loads(o)["epoch"]!=epoch or json.loads(s)["epoch"]!=epoch:return False
        return independent(x,o,s,pin(o),pin(s))
    assert independent(q,o1,s2,pin(o1),pin(s2))
    assert not paired(q,o1,s2,2,expected) and not paired(q,o1,s2,2,pin(manifest(o1,s2,2)))
    assert paired(fresh,o2,s2,2,expected) and not paired(q,o2,s2,2,expected)
    return dict(evidence_class="ACTUAL_HOST_REPLAY_TRANSITION_PAIRED_SOURCE_SCOPE",independent_old_overlay_new_scope_false_accept=True,independent_pair_pin_denies_mix=True,epoch_consistency_denies_self_rehashed_mix=True,paired_fresh_valid=True,paired_old_nonce_denied=True,protected_transition_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
