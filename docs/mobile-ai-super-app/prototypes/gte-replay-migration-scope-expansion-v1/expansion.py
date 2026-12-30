#!/usr/bin/env python3
"""Toy replay migration scope expansion retains global tombstone overlay."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import fp,raw,HIST,Ed25519PrivateKey,bound
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    a=Ed25519PrivateKey.from_private_bytes(bytes(range(32)));pub=a.public_key();key=fp(pub)
    p=dict(head=HIST,generation=3,nonce="toy-107",purpose="fixture-A",authority="synthetic-test-double",expires=105)
    q={**p,"purpose":"fixture-B"};r={**p,"purpose":"fixture-C"};fresh={**r,"nonce":"toy-107-fresh"}
    scope=lambda x:pin(raw({k:x[k] for k in ("head","generation","purpose","authority")}))
    source=raw(dict(scopes=sorted([scope(p),scope(q)]),used_global=[p["nonce"]]));expected=pin(source)
    def migrate(b,expect):
        if pin(b)!=expect:return None
        d=json.loads(b);return set((s,n) for s in d["scopes"] for n in d["used_global"]),set(d["used_global"])
    scoped,global_old=migrate(source,expected);authorized={scope(x) for x in (p,q,r)}
    def admit(x,seen,overlay):
        k=(scope(x),x["nonce"])
        if k[0] not in authorized or k in seen or x["nonce"] in overlay or not bound(pub,raw(x),a.sign(raw(x)),x,key):return False
        seen.add(k);return True
    assert admit(r,set(scoped),set()) and not admit(r,scoped,global_old) and admit(fresh,scoped,global_old)
    assert not admit(p,scoped,global_old) and not admit(q,scoped,global_old)
    return dict(evidence_class="ACTUAL_HOST_REPLAY_MIGRATION_SCOPE_EXPANSION",old_tombstones_count=2,scope_expansion_tombstone_only_revives=True,retained_global_overlay_denies_old_nonce_new_scope=True,fresh_nonce_valid=True,prior_scopes_still_deny=True,protected_migration_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
