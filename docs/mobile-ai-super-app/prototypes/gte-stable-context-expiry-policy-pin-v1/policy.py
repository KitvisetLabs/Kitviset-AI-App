#!/usr/bin/env python3
"""Toy stable-context policy digest separately binds expiry ceiling."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    a=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=a.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-101",purpose="fixture-A",authority="synthetic-test-double",expires=105)
    scope=lambda x:pin(raw({k:x[k] for k in ("head","generation","purpose","authority")}))
    policy=dict(scope=scope(p),ceiling=110,key=key);expected=pin(raw(policy))
    def admit(x,declared,expected_pin):
        return pin(raw(declared))==expected_pin and declared["scope"]==scope(x) and type(declared["ceiling"]) is int and x["expires"]<=declared["ceiling"] and bound(pub,raw(x),a.sign(raw(x)),x,declared["key"])
    extended={**p,"expires":10000};other={**p,"purpose":"fixture-B"};alter={**policy,"ceiling":10000};other_policy={**policy,"scope":scope(other)}
    assert admit(p,policy,expected) and not admit(extended,alter,expected) and not admit(other,other_policy,expected)
    assert admit(extended,alter,pin(raw(alter))) and admit(other,other_policy,pin(raw(other_policy)))
    assert not admit(extended,policy,expected)
    return dict(evidence_class="ACTUAL_HOST_STABLE_CONTEXT_EXPIRY_POLICY_PIN",baseline_valid=True,independent_policy_pin_denies_altered_ceiling_and_context=True,unchanged_policy_denies_extension=True,co_replaced_pins_revive=True,public_fixture_key=True,actual_protected_policy_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
