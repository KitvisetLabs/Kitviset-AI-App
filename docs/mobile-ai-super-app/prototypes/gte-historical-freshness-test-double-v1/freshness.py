#!/usr/bin/env python3
"""Synthetic detached freshness test double, historical anchor not authorization."""
import json,hashlib
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature
HIST="cc48cede6734953795625e080e7d19b38aa81cc54f7e825781a4a23dbb56d7aa"
def raw(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def verify(public,payload,signature,expected,now,used):
    try:public.verify(signature,raw(payload))
    except InvalidSignature:return False
    if set(payload)!={"head","generation","nonce","purpose","expires","authority"}:return False
    if any(payload[k]!=expected[k] for k in ("head","generation","nonce","purpose","authority")):return False
    if type(payload["expires"]) is not int or now>=payload["expires"] or payload["nonce"] in used:return False
    used.add(payload["nonce"]);return True
def packet():
    # Publicly reproducible fixture key is intentionally not protected/current authority.
    priv=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=priv.public_key()
    expected=dict(head=HIST,generation=2,nonce="toy-challenge-91",purpose="fixture-replay-test",authority="synthetic-test-double")
    p={**expected,"expires":105};sig=priv.sign(raw(p));used=set();assert verify(pub,p,sig,expected,100,used)
    assert not verify(pub,p,sig,expected,100,used)
    # An ordinary replay state rollback revives the synthetic ticket; true freshness is not established.
    assert verify(pub,p,sig,expected,100,set())
    assert not verify(pub,p,sig,expected,105,set())
    negatives=[]
    for field,val in [("head","0"*64),("generation",1),("nonce","other"),("purpose","publish"),("authority","other")]:
        altered={**p,field:val};assert not verify(pub,altered,priv.sign(raw(altered)),expected,100,set());negatives.append(field)
    assert not verify(pub,{**p,"expires":106},sig,expected,100,set())
    # Public fixture secret permits newly signed expiry extensions; this is a negative authority control.
    extension={**p,"expires":200};assert verify(pub,extension,priv.sign(raw(extension)),expected,106,set())
    return dict(evidence_class="ACTUAL_HOST_HISTORICAL_FRESHNESS_TEST_DOUBLE",historical_head=HIST,synthetic_signature_valid=True,replay_denied=True,rollback_used_state_revives=True,expiry_denied=True,resigned_wrong_fields_denied=negatives,tampered_signature_denied=True,public_fixture_key_can_extend_ticket=True,actual_protected_freshness_capability=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
