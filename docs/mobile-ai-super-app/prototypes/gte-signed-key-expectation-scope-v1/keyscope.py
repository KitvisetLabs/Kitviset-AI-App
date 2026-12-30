#!/usr/bin/env python3
"""Toy independent expected verification-key identity; two public fixture keys."""
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-wire-scope-v1"))
from wire import admit,raw,HIST,Ed25519PrivateKey
def fp(k):return hashlib.sha256(k.public_bytes_raw()).hexdigest()
def bound(pub,wire,sig,expected,key_pin):
    return fp(pub)==key_pin and admit(pub,wire,sig,expected)
def packet():
    p=dict(head=HIST,generation=2,nonce="toy-94",purpose="fixture-replay-test",authority="synthetic-test-double",expires=105)
    a=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));b=Ed25519PrivateKey.from_private_bytes(bytes(reversed(range(32))))
    wire=raw(p);pa,pb=a.public_key(),b.public_key();pin_a=fp(pa)
    assert bound(pa,wire,a.sign(wire),p,pin_a)
    assert admit(pb,wire,b.sign(wire),p)
    assert not bound(pb,wire,b.sign(wire),p,pin_a)
    assert bound(pb,wire,b.sign(wire),p,fp(pb))
    assert not bound(pa,wire,b.sign(wire),p,pin_a)
    return dict(evidence_class="ACTUAL_HOST_SIGNED_KEY_EXPECTATION_SCOPE",baseline_valid=True,caller_selected_other_key_valid=True,independent_expected_key_denies_other=True,caller_rehash_other_key_revives=True,signature_key_mismatch_denied=True,public_fixture_keys=True,actual_protected_key_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
