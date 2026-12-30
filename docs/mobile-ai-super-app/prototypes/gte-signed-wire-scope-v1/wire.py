#!/usr/bin/env python3
"""Toy canonical payload signature vs original JSON bytes."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-fixture-type-scope-v1"))
from typescope import typed,raw,HIST,Ed25519PrivateKey
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate")
        out[k]=v
    return out
def admit(public,wire,signature,expected):
    try:p=json.loads(wire,object_pairs_hook=unique)
    except (ValueError,UnicodeError):return False
    return type(p) is dict and raw(p)==wire and typed(public,p,signature,expected,100,set())
def packet():
    p=dict(head=HIST,generation=2,nonce="toy-93",purpose="fixture-replay-test",authority="synthetic-test-double",expires=105)
    private=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));public=private.public_key()
    wire=raw(p);sig=private.sign(wire)
    assert admit(public,wire,sig,p)
    dup=wire.replace(b'"generation":2',b'"generation":1,"generation":2')
    alias=wire+b" "
    for w in (dup,alias):
        assert typed(public,json.loads(w),sig,p,100,set())
        assert not admit(public,w,sig,p)
    assert not admit(public,dup,private.sign(dup),p)
    assert not admit(public,b"[]",sig,p)
    return dict(evidence_class="ACTUAL_HOST_SIGNED_WIRE_SCOPE",canonical_valid=True,parsed_duplicate_and_whitespace_alias_accepted=True,canonical_wire_scope_denies_both=True,duplicate_signed_raw_denied=True,non_map_denied=True,public_fixture_key=True,protected_freshness=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
