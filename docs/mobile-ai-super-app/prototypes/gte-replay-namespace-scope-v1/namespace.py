#!/usr/bin/env python3
"""Toy replay identifier namespace, global versus context-scoped policy."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    a=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=a.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-104",purpose="fixture-A",authority="synthetic-test-double",expires=105);q={**p,"purpose":"fixture-B"}
    scope=lambda x:pin(raw({k:x[k] for k in ("head","generation","purpose","authority")}))
    expected={scope(p),scope(q)}
    def admit(x,used,namespace):
        if scope(x) not in expected or not bound(pub,raw(x),a.sign(raw(x)),x,key):return False
        ident=x["nonce"] if namespace=="global" else (scope(x),x["nonce"])
        if ident in used:return False
        used.add(ident);return True
    global_used=set();assert admit(p,global_used,"global") and not admit(q,global_used,"global")
    context_used=set();assert admit(p,context_used,"scoped") and admit(q,context_used,"scoped")
    assert not admit(p,context_used,"scoped") and not admit(q,context_used,"scoped")
    assert admit(p,set(),"scoped")
    return dict(evidence_class="ACTUAL_HOST_REPLAY_NAMESPACE_SCOPE",global_nonce_blocks_second_context=True,scoped_namespace_accepts_two_declared_contexts=True,per_context_replays_denied=True,rollback_revives=True,namespace_policy_not_interchangeable=True,protected_replay_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
