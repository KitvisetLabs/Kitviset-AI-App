#!/usr/bin/env python3
"""Toy independent policy source distinct from exact challenge freshness."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    a=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=a.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-103",purpose="fixture-A",authority="synthetic-test-double",expires=105)
    scope=lambda x:pin(raw({k:x[k] for k in ("head","generation","purpose","authority")}))
    source=raw(dict(scope=scope(p),ceiling=110,key=key));expected=pin(source)
    def policy(x):
        d=json.loads(source);return pin(source)==expected and d["scope"]==scope(x) and x["expires"]<=d["ceiling"] and bound(pub,raw(x),a.sign(raw(x)),x,d["key"])
    q={**p,"nonce":"toy-103-other"};assert policy(p) and policy(q)
    def admit(x,challenge,used):
        if x["nonce"]!=challenge or challenge in used or not policy(x):return False
        used.add(challenge);return True
    used=set();assert admit(p,p["nonce"],used)
    assert not admit(p,p["nonce"],used) and not admit(q,p["nonce"],set())
    assert admit(p,p["nonce"],set()) and admit(q,q["nonce"],set())
    return dict(evidence_class="ACTUAL_HOST_POLICY_SOURCE_CHALLENGE_SCOPE",policy_alone_other_nonce_valid=True,independent_challenge_denies_wrong_nonce=True,used_state_denies_replay=True,used_state_rollback_revives=True,caller_replaced_challenge_revives=True,public_fixture_key=True,protected_challenge_or_replay_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
