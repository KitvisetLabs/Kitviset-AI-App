#!/usr/bin/env python3
"""Toy policy derived from independently pinned source bytes, not caller hash."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    a=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=a.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-102",purpose="fixture-A",authority="synthetic-test-double",expires=105)
    scope=lambda x:pin(raw({k:x[k] for k in ("head","generation","purpose","authority")}))
    source=raw(dict(scope=scope(p),ceiling=110,key=key));expected=pin(source)
    extended={**p,"expires":10000}
    altered=raw(dict(scope=scope(p),ceiling=10000,key=key))
    def admit(x,source_bytes,expected_source):
        if pin(source_bytes)!=expected_source:return False
        try:d=json.loads(source_bytes)
        except ValueError:return False
        if type(d) is not dict or set(d)!={"scope","ceiling","key"} or raw(d)!=source_bytes:return False
        return d["scope"]==scope(x) and type(d["ceiling"]) is int and x["expires"]<=d["ceiling"] and bound(pub,raw(x),a.sign(raw(x)),x,d["key"])
    assert admit(p,source,expected) and not admit(extended,altered,expected)
    assert admit(extended,altered,pin(altered))
    assert not admit(p,source+b" ",pin(source+b" ")) and not admit(p,b"[]",pin(b"[]"))
    return dict(evidence_class="ACTUAL_HOST_EXPIRY_POLICY_SOURCE_SCOPE",baseline_valid=True,independent_source_pin_denies_altered_policy=True,co_replaced_source_pin_revives=True,rehashed_noncanonical_and_nonmap_denied=True,public_fixture_key=True,actual_protected_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
