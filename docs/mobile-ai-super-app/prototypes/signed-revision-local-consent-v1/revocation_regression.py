#!/usr/bin/env python3
"""Fail-closed key revocation with explicit pending cleanup fixture."""
import hashlib
import importlib.util
import json
from pathlib import Path
def load_controller():
    p=Path(__file__).resolve().with_name("controller.py")
    s=importlib.util.spec_from_file_location("controller",p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def setup(module,mods):
    c=module.Controller(mods);i=c.insp
    key=i.Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    c.ledger.trust("one","fixture publisher",key.public_key(),True)
    data=b"synthetic revocation";digest=hashlib.sha256(data).hexdigest()
    c.models.install({"id":"fixture","revision":"r1","publisher":"fixture","source":"synthetic",
                      "digest":digest,"size":len(data),"license":None},data)
    payload=i.canonical({"kind":"text","text":"fixture"});pairs=[]
    for pkg in ("fixture.one","fixture.two"):
        m={"schema":"fixture-1","package_id":pkg,"version":"1.0.0","publisher":"fixture publisher",
           "key_id":"one","runtime":"declarative-ui-v1","entrypoint":"ui.json","capabilities":["model.inference.local"],
           "payload_sha256":hashlib.sha256(payload).hexdigest(),"payload_size":len(payload),"license":None}
        raw=i.canonical(m);ident=c.activate(raw,key.sign(raw),payload,True)
        c.approve_local(pkg,ident,"fixture","r1",True);pairs.append((pkg,ident))
    return c,pairs
DDL="CREATE TRIGGER fail_cleanup BEFORE DELETE ON dependency BEGIN SELECT RAISE(ABORT,'fixture'); END"
def packet(module,mods):
    c,pairs=setup(module,mods);c.models.db.execute(DDL)
    result=c.revoke_key("one",True)
    assert len(result["cleanup_failures"])==2 and set(result["pending_retire"])=={ident for _,ident in pairs}
    assert "one" in c.ledger.revoked and "one" not in c.ledger.trusted
    assert not c.active and not c.broker.declared and c.models.snapshot()[2]==2
    negative=[];positive=[]
    def deny(label,fn):
        hits=c.calls
        try:fn()
        except (ValueError,__import__("sqlite3").IntegrityError):
            assert c.calls==hits;negative.append(label);return
        raise AssertionError(label)
    for pkg,ident in pairs:
        deny("revoked identity "+pkg,lambda:c.call(pkg,ident,"fixture","r1"))
    ident=pairs[0][1]
    deny("cleanup retry still fails",lambda:c.retry_retire(ident))
    assert len(c.pending_retire)==2 and c.models.snapshot()[2]==2
    c.models.db.execute("DROP TRIGGER fail_cleanup")
    for _,ident in pairs:c.retry_retire(ident);positive.append("cleanup retry "+ident.split(":")[0])
    assert not c.pending_retire and c.models.snapshot()==(1,1,0) and "one" in c.ledger.revoked
    deny("not-pending identity cannot be deleted",lambda:c.retry_retire("unrelated"))
    return {"evidence_class":"HOST_REVOCATION_FAIL_CLOSED_PENDING_CLEANUP_FIXTURE",
      "negative":negative,"positive":positive,"revoked_key_restored":False,"fixture_adapter_calls":c.calls,
      "remaining_cleanup":len(c.pending_retire),"physical_devices":0,"durable_pending_state":False}
if __name__=="__main__":
    c=load_controller();print(json.dumps(packet(c,c.load_modules()),indent=2))
