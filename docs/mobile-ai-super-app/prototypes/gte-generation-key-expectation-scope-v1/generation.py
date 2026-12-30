#!/usr/bin/env python3
"""Synthetic versioned key expectation vs unversioned trusted key set."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,bound,raw,HIST,Ed25519PrivateKey
def packet():
    a=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));b=Ed25519PrivateKey.from_private_bytes(bytes(reversed(range(32))))
    pa,pb=a.public_key(),b.public_key()
    p=dict(head=HIST,generation=3,nonce="toy-95",purpose="fixture-replay-test",authority="synthetic-test-double",expires=105)
    wire=raw(p);keys={fp(pa),fp(pb)}
    def unversioned(pub,sig):return fp(pub) in keys and bound(pub,wire,sig,p,fp(pub))
    expected=(3,fp(pb))
    def versioned(pub,sig,declared):return declared[0]==p["generation"] and bound(pub,wire,sig,p,declared[1])
    assert unversioned(pa,a.sign(wire)) and unversioned(pb,b.sign(wire))
    assert versioned(pb,b.sign(wire),expected) and not versioned(pa,a.sign(wire),expected)
    assert not versioned(pa,a.sign(wire),(2,fp(pa)))
    assert versioned(pa,a.sign(wire),(3,fp(pa)))
    return dict(evidence_class="ACTUAL_HOST_GENERATION_KEY_EXPECTATION_SCOPE",unversioned_set_admits_retired_key=True,independent_generation_key_pair_denies_retired=True,stale_generation_denied=True,caller_replaced_generation_key_pair_revives=True,public_fixture_keys=True,protected_rotation_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
