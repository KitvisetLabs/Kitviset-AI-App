#!/usr/bin/env python3
"""Toy independent expiry ceiling vs stable context signature."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def packet():
    a=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=a.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-100",purpose="fixture-A",authority="synthetic-test-double",expires=105)
    stable=lambda x:hashlib.sha256(raw({k:x[k] for k in ("head","generation","purpose","authority")})).digest()
    scope=stable(p)
    def old(x):return stable(x)==scope and bound(pub,raw(x),a.sign(raw(x)),x,key)
    def exact(x,ceiling):return type(ceiling) is int and type(x["expires"]) is int and x["expires"]<=ceiling and old(x)
    assert exact(p,110) and exact({**p,"expires":110},110)
    assert not exact({**p,"expires":100},110) and not exact({**p,"expires":111},110)
    extended={**p,"expires":10000};assert old(extended) and not exact(extended,110) and exact(extended,10000)
    assert not exact(p,110.0)
    return dict(evidence_class="ACTUAL_HOST_STABLE_CONTEXT_EXPIRY_CEILING",baseline_and_ceiling_valid=True,expired_and_ceiling_plus_one_denied=True,stable_context_extension_accepted_without_ceiling=True,independent_ceiling_denies_extension=True,caller_replaced_ceiling_revives=True,float_ceiling_denied=True,public_fixture_key=True,protected_clock_or_ceiling_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
