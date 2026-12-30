#!/usr/bin/env python3
"""Toy global-to-scoped replay state transition, conservative tombstone."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    a=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=a.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-106",purpose="fixture-A",authority="synthetic-test-double",expires=105);q={**p,"purpose":"fixture-B"};fresh={**q,"nonce":"toy-106-fresh"}
    scope=lambda x:pin(raw({k:x[k] for k in ("head","generation","purpose","authority")}))
    source=raw(dict(old_mode="global",new_mode="scoped",used_global=[p["nonce"]],scopes=sorted([scope(p),scope(q)])));expected=pin(source)
    def migrate(b,expect):
        if pin(b)!=expect:return None
        d=json.loads(b)
        if (d["old_mode"],d["new_mode"])!=("global","scoped"):return None
        return set((s,n) for s in d["scopes"] for n in d["used_global"])
    def admit(x,used):
        k=(scope(x),x["nonce"])
        if k in used or not bound(pub,raw(x),a.sign(raw(x)),x,key):return False
        used.add(k);return True
    naive=set();assert admit(p,naive)
    migrated=migrate(source,expected);assert len(migrated)==2 and not admit(p,migrated) and not admit(q,migrated) and admit(fresh,migrated)
    altered=raw(dict(old_mode="global",new_mode="scoped",used_global=[],scopes=sorted([scope(p),scope(q)])))
    assert migrate(altered,expected) is None and admit(p,migrate(altered,pin(altered)))
    return dict(evidence_class="ACTUAL_HOST_REPLAY_NAMESPACE_TRANSITION_SCOPE",naive_empty_transition_revives=True,conservative_tombstones=2,prior_nonce_denied_both_contexts=True,fresh_nonce_valid=True,independent_migration_source_denies_reset=True,co_replaced_source_revives=True,protected_migration_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
