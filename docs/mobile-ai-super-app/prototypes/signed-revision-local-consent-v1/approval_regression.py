#!/usr/bin/env python3
"""Regression for failed consent side effects; fixture, not durable atomicity."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
def load_controller():
    p=Path(__file__).resolve().with_name("controller.py")
    s=importlib.util.spec_from_file_location("controller",p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def setup(controller,mods,capabilities):
    c=controller.Controller(mods);i=c.insp
    key=i.Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    c.ledger.trust("one","fixture publisher",key.public_key(),True)
    data=b"synthetic consent regression";digest=hashlib.sha256(data).hexdigest()
    for rev in ("r1","r2"):
        c.models.install({"id":"fixture","revision":rev,"publisher":"fixture","source":"synthetic",
                          "digest":digest,"size":len(data),"license":None},data)
    payload=i.canonical({"kind":"text","text":"fixture"})
    manifest={"schema":"fixture-1","package_id":"fixture.chat","version":"1.0.0","publisher":"fixture publisher",
        "key_id":"one","runtime":"declarative-ui-v1","entrypoint":"ui.json","capabilities":capabilities,
        "payload_sha256":hashlib.sha256(payload).hexdigest(),"payload_size":len(payload),"license":None}
    raw=i.canonical(manifest);ident=c.activate(raw,key.sign(raw),payload,True)
    return c,ident
def snapshot(c):
    return (tuple(c.models.db.execute("SELECT * FROM dependency ORDER BY client,id,revision").fetchall()),
            copy.deepcopy(c.broker.grants),c.calls)
def packet(controller,mods):
    from sqlite3 import IntegrityError
    checks=[];passed=[]
    def reject(label,c,fn):
        before=snapshot(c)
        try:fn()
        except (ValueError,IntegrityError):
            if snapshot(c)!=before:raise AssertionError("side effect leaked: "+label)
            checks.append(label);return
        raise AssertionError("unexpected success: "+label)
    c,ident=setup(controller,mods,[])
    reject("undeclared local capability leaves no reference",c,
           lambda:c.approve_local("fixture.chat",ident,"fixture","r1",True))
    c,ident=setup(controller,mods,["model.inference.local"])
    reject("missing model revision leaves no grant",c,
           lambda:c.approve_local("fixture.chat",ident,"fixture","missing",True))
    original=c.broker.grant
    def fail_after_grant(*args,**kwargs):
        original(*args,**kwargs);raise ValueError("injected broker fault")
    c.broker.grant=fail_after_grant
    reject("broker fault after mutation compensates new grant and ref",c,
           lambda:c.approve_local("fixture.chat",ident,"fixture","r1",True))
    c.broker.grant=original
    c.approve_local("fixture.chat",ident,"fixture","r1",True)
    assert c.call("fixture.chat",ident,"fixture","r1")=="LOCAL_FIXTURE_ONLY"
    passed.append("retry succeeded")
    c.broker.grant=fail_after_grant
    reject("failed additional ref preserves existing grant/ref",c,
           lambda:c.approve_local("fixture.chat",ident,"fixture","r2",True))
    assert c.call("fixture.chat",ident,"fixture","r1")=="LOCAL_FIXTURE_ONLY"
    passed.append("existing access survives failed additional ref")
    return {"evidence_class":"HOST_CONSENT_SIDE_EFFECT_ROLLBACK_REGRESSION","negative_no_side_effect":checks,
            "positive":passed,"fixture_calls":c.calls,"physical_devices":0,
            "durable_atomicity":False,"concurrent_processes":False}
if __name__=="__main__":
    c=load_controller();print(json.dumps(packet(c,c.load_modules()),indent=2))
