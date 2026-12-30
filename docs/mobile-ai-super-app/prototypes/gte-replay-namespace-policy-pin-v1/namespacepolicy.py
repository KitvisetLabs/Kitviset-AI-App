#!/usr/bin/env python3
"""Toy independently pinned replay namespace policy."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    a=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=a.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-105",purpose="fixture-A",authority="synthetic-test-double",expires=105)
    q={**p,"purpose":"fixture-B"};scope=lambda x:pin(raw({k:x[k] for k in ("head","generation","purpose","authority")}))
    source=raw(dict(scopes=sorted([scope(p),scope(q)]),namespace="global"));expected=pin(source)
    alt=raw(dict(scopes=sorted([scope(p),scope(q)]),namespace="scoped"))
    def admit(x,used,b,expect):
        if pin(b)!=expect:return False
        d=json.loads(b)
        if x["purpose"] not in ("fixture-A","fixture-B") or scope(x) not in d["scopes"] or not bound(pub,raw(x),a.sign(raw(x)),x,key):return False
        k=x["nonce"] if d["namespace"]=="global" else (scope(x),x["nonce"])
        if k in used:return False
        used.add(k);return True
    used=set();assert admit(p,used,source,expected) and not admit(q,used,source,expected)
    assert not admit(p,used,alt,expected) and admit(p,used,alt,pin(alt))
    return dict(evidence_class="ACTUAL_HOST_REPLAY_NAMESPACE_POLICY_PIN",global_replay_denied=True,independent_namespace_policy_denies_switch=True,co_replaced_namespace_policy_revives_prior_ticket=True,namespace_transition_unvalidated=True,protected_replay_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
