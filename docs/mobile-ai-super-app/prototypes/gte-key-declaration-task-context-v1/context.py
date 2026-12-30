#!/usr/bin/env python3
"""Toy scope generation-key pin to immutable expected task context."""
import json,struct,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
H=struct.Struct("<4sI32s32s")
def pin(x):return hashlib.sha256(x).digest()
def packet():
    a=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=a.public_key();key=bytes.fromhex(fp(pub))
    p=dict(head=HIST,generation=3,nonce="toy-98",purpose="fixture-A",authority="synthetic-test-double",expires=105)
    q={**p,"purpose":"fixture-B"}
    def old(x):return bound(pub,raw(x),a.sign(raw(x)),x,key.hex())
    def decl(x):return H.pack(b"GKE2",x["generation"],key,pin(raw(x)))
    expected=pin(decl(p))
    def scoped(x,b,expected_pin):
        if len(b)!=H.size or pin(b)!=expected_pin:return False
        magic,g,k,context=H.unpack(b)
        return magic==b"GKE2" and g==x["generation"] and context==pin(raw(x)) and bound(pub,raw(x),a.sign(raw(x)),x,k.hex())
    assert old(p) and old(q)
    assert scoped(p,decl(p),expected) and not scoped(q,decl(p),expected)
    assert not scoped(q,decl(q),expected)
    assert scoped(q,decl(q),pin(decl(q)))
    return dict(evidence_class="ACTUAL_HOST_KEY_DECLARATION_TASK_CONTEXT",wire_bytes=H.size,unscoped_other_context_accepts=True,independent_context_pin_denies_replay_and_rescope=True,caller_co_replacement_revives=True,public_fixture_key=True,protected_authority_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
