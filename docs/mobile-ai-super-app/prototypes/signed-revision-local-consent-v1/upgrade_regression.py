#!/usr/bin/env python3
"""Synthetic upgrade failure regression for review/broker/reference state."""
import copy
import hashlib
import importlib.util
import json
import sqlite3
from pathlib import Path
def load_controller():
    p=Path(__file__).resolve().with_name("controller.py")
    s=importlib.util.spec_from_file_location("controller",p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def setup(controller,mods):
    c=controller.Controller(mods);i=c.insp
    key=i.Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    c.ledger.trust("one","fixture publisher",key.public_key(),True)
    data=b"synthetic upgrade regression";digest=hashlib.sha256(data).hexdigest()
    c.models.install({"id":"fixture","revision":"r1","publisher":"fixture","source":"synthetic",
                      "digest":digest,"size":len(data),"license":None},data)
    payload=i.canonical({"kind":"text","text":"fixture"});pkg="fixture.chat"
    manifest={"schema":"fixture-1","package_id":pkg,"version":"1.0.0","publisher":"fixture publisher",
       "key_id":"one","runtime":"declarative-ui-v1","entrypoint":"ui.json","capabilities":["model.inference.local"],
       "payload_sha256":hashlib.sha256(payload).hexdigest(),"payload_size":len(payload),"license":None}
    def activate(rev):
        raw=i.canonical(dict(manifest,version=rev));return c.activate(raw,key.sign(raw),payload,True)
    one=activate("1.0.0");c.approve_local(pkg,one,"fixture","r1",True)
    return c,pkg,one,activate
def state(c):
    return (copy.deepcopy(c.ledger.latest),copy.deepcopy(c.active),copy.deepcopy(c.broker.declared),
            copy.deepcopy(c.broker.grants),tuple(c.models.db.execute("SELECT * FROM dependency ORDER BY client,id,revision").fetchall()))
def packet(controller,mods):
    c,pkg,one,activate=setup(controller,mods);negative=[];positive=[]
    def reject(label,fn):
        before=state(c)
        try:fn()
        except (ValueError,sqlite3.IntegrityError):
            if state(c)!=before:raise AssertionError("partial upgrade state: "+label)
            negative.append(label);return
        raise AssertionError("unexpected success")
    orig=c.broker.register
    def after_register(*args):
        orig(*args);raise ValueError("synthetic fault after register")
    c.broker.register=after_register
    reject("registration fault after mutation",lambda:activate("1.0.1"))
    c.broker.register=orig
    c.models.db.execute("CREATE TRIGGER fail_retire BEFORE DELETE ON dependency BEGIN SELECT RAISE(ABORT,'fixture'); END")
    reject("dependency retirement SQL fault",lambda:activate("1.0.1"))
    c.models.db.execute("DROP TRIGGER fail_retire")
    assert c.call(pkg,one,"fixture","r1")=="LOCAL_FIXTURE_ONLY"
    positive.append("old access after failed upgrade")
    two=activate("1.0.1")
    assert one!=two and c.models.snapshot()==(1,1,0)
    reject("retired prior identity",lambda:c.call(pkg,one,"fixture","r1"))
    reject("replacement has no inherited consent",lambda:c.call(pkg,two,"fixture","r1"))
    c.approve_local(pkg,two,"fixture","r1",True)
    assert c.call(pkg,two,"fixture","r1")=="LOCAL_FIXTURE_ONLY"
    positive.append("new explicit consent after successful retry")
    return {"evidence_class":"HOST_UPGRADE_SIDE_EFFECT_ROLLBACK_REGRESSION","negative":negative,
            "positive":positive,"fixture_calls":c.calls,"physical_devices":0,"durable_atomicity":False}
if __name__=="__main__":
    c=load_controller();print(json.dumps(packet(c,c.load_modules()),indent=2))
