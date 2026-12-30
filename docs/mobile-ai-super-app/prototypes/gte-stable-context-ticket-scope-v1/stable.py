#!/usr/bin/env python3
"""Toy stable context binding distinct from exact ticket-byte freshness."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(x):return hashlib.sha256(x).digest()
def packet():
    a=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=a.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-99",purpose="fixture-A",authority="synthetic-test-double",expires=105)
    q={**p,"nonce":"toy-99-next","expires":106};r={**q,"purpose":"fixture-B"}
    stable=lambda x:pin(raw({k:x[k] for k in ("head","generation","purpose","authority")}))
    exact=pin(raw(p));scope=stable(p)
    def scoped(x):return stable(x)==scope and bound(pub,raw(x),a.sign(raw(x)),x,key)
    assert scoped(p) and scoped(q) and not scoped(r)
    assert pin(raw(q))!=exact
    assert scoped({**p,"expires":10000})
    return dict(evidence_class="ACTUAL_HOST_STABLE_CONTEXT_TICKET_SCOPE",stable_scope_accepts_new_nonce_expiry=True,exact_ticket_pin_rejects_new_ticket=True,wrong_purpose_denied=True,public_fixture_key_can_extend_expiry=True,stable_context_not_freshness=True,protected_freshness_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
