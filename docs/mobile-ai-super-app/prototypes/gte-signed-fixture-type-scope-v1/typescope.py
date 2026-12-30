#!/usr/bin/env python3
"""Synthetic signed ticket JSON equality type ambiguity and exact type gate."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-historical-freshness-test-double-v1"))
from freshness import verify,raw,HIST,Ed25519PrivateKey
def typed(public,payload,signature,expected,now,used):
    fields={"head":str,"generation":int,"nonce":str,"purpose":str,"expires":int,"authority":str}
    if set(payload)!=set(fields) or any(type(payload[k]) is not t for k,t in fields.items()):return False
    return verify(public,payload,signature,expected,now,used)
def packet():
    p=dict(head=HIST,generation=2,nonce="toy-92",purpose="fixture-replay-test",authority="synthetic-test-double",expires=105)
    private=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));public=private.public_key()
    def call(fn,v):return fn(public,v,private.sign(raw(v)),p,100,set())
    assert call(typed,p)
    alias={**p,"generation":2.0}
    assert call(verify,alias) and not call(typed,alias)
    p1={**p,"generation":1};b={**p1,"generation":True}
    assert verify(public,b,private.sign(raw(b)),p1,100,set()) and not typed(public,b,private.sign(raw(b)),p1,100,set())
    negatives=[{**p,"generation":"2"},{**p,"expires":105.0},{**p,"expires":True},{**p,"extra":None}]
    assert all(not call(typed,x) for x in negatives)
    return dict(evidence_class="ACTUAL_HOST_SIGNED_FIXTURE_TYPE_SCOPE",strict_valid=True,legacy_float_integer_alias_accepted=True,legacy_boolean_integer_alias_accepted=True,strict_aliases_denied=True,other_typed_negatives=len(negatives),public_fixture_key=True,protected_freshness=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
