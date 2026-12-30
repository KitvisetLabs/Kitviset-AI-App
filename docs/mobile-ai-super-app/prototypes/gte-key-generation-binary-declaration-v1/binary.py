#!/usr/bin/env python3
"""Toy binary generation-key declaration, independent exact expected bytes."""
import json,struct,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
H=struct.Struct("<4sI32s")
def packet():
    a=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=a.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-97",purpose="fixture-replay-test",authority="synthetic-test-double",expires=105);wire=raw(p);sig=a.sign(wire)
    d=H.pack(b"GKE1",3,bytes.fromhex(key));pin=hashlib.sha256(d).digest()
    def admit(b,expected):
        if len(b)!=H.size or hashlib.sha256(b).digest()!=expected:return False
        magic,n,k=H.unpack(b)
        return magic==b"GKE1" and n==p["generation"] and bound(pub,wire,sig,p,k.hex())
    assert admit(d,pin)
    bad=[d+b"x",d[:-1],H.pack(b"GKE2",3,bytes.fromhex(key)),H.pack(b"GKE1",2,bytes.fromhex(key)),H.pack(b"GKE1",3,b"0"*32)]
    assert all(not admit(x,hashlib.sha256(x).digest()) for x in bad)
    assert not admit(d,b"0"*32)
    return dict(evidence_class="ACTUAL_HOST_KEY_GENERATION_BINARY_DECLARATION",declaration_bytes=H.size,exact_valid=True,rehashed_malformed_wrong_scope_denied=len(bad),wrong_expected_pin_denied=True,fixture_pin_not_protected_authority=True,protected_rotation_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
