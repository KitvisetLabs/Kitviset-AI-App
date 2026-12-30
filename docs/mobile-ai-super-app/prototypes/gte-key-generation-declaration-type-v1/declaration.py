#!/usr/bin/env python3
"""Toy independently declared key generation pair requires exact types."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-generation-key-expectation-scope-v1"))
from generation import fp,bound,raw,HIST,Ed25519PrivateKey
def packet():
    a=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=a.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-96",purpose="fixture-replay-test",authority="synthetic-test-double",expires=105)
    wire=raw(p);sig=a.sign(wire)
    def old(pair):return pair[0]==p["generation"] and bound(pub,wire,sig,p,pair[1])
    def strict(pair):
        return type(pair) is tuple and len(pair)==2 and type(pair[0]) is int and type(pair[1]) is str and old(pair)
    good=(3,key);alias=(3.0,key)
    assert old(alias) and not strict(alias) and strict(good)
    assert old([3,key]) and not strict([3,key])
    negatives=[(2,key),(3,key.upper()),(3,key,"extra"),(3,),None]
    assert all(not strict(x) for x in negatives)
    return dict(evidence_class="ACTUAL_HOST_KEY_GENERATION_DECLARATION_TYPE",exact_pair_valid=True,legacy_float_and_list_aliases_accepted=True,strict_aliases_denied=True,other_negatives=len(negatives),public_fixture_key=True,protected_rotation_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
