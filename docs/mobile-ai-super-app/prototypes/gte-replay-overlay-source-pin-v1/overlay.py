#!/usr/bin/env python3
"""Toy replay overlay source and independent scope expansion source."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    a=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=a.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-108",purpose="fixture-A",authority="synthetic-test-double",expires=105);q={**p,"purpose":"fixture-B"};r={**p,"purpose":"fixture-C"};fresh={**r,"nonce":"toy-108-fresh"}
    scope=lambda x:pin(raw({k:x[k] for k in ("head","generation","purpose","authority")}))
    overlay=raw(dict(used_global=[p["nonce"]]));expected_overlay=pin(overlay)
    auth=raw(dict(scopes=sorted([scope(p),scope(q),scope(r)])));expected_auth=pin(auth)
    def admit(x,o,op,a,ap):
        if pin(o)!=op or pin(a)!=ap:return False
        od,ad=json.loads(o),json.loads(a)
        return x["nonce"] not in od["used_global"] and scope(x) in ad["scopes"] and bound(pub,raw(x),private.sign(raw(x)),x,key)
    private=Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    assert not admit(r,overlay,expected_overlay,auth,expected_auth) and admit(fresh,overlay,expected_overlay,auth,expected_auth)
    empty=raw(dict(used_global=[]));assert not admit(r,empty,expected_overlay,auth,expected_auth) and admit(r,empty,pin(empty),auth,expected_auth)
    altered_auth=raw(dict(scopes=[scope(fresh)]));assert not admit(fresh,overlay,expected_overlay,altered_auth,expected_auth)
    return dict(evidence_class="ACTUAL_HOST_REPLAY_OVERLAY_SOURCE_PIN",retained_overlay_denies_old_nonce=True,fresh_declared_scope_valid=True,independent_overlay_pin_denies_reset=True,co_replaced_overlay_revives=True,independent_scope_pin_denies_change=True,protected_overlay_or_scope_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
