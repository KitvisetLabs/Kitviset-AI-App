#!/usr/bin/env python3
"""Artifact digest-only route and corruption-before/during-stream controls."""
import hashlib
import importlib.util
import json
from pathlib import Path
def load_modules():
    p=Path(__file__).resolve().with_name("composition.py");s=importlib.util.spec_from_file_location("composition",p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);c,session=m.load_modules();return c,session,c.load_modules()
def setup(controller,mods):
    c=controller.Controller(mods);i=c.insp;key=i.Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    c.ledger.trust("one","fixture publisher",key.public_key(),True)
    data=b"synthetic guard artifact";digest=hashlib.sha256(data).hexdigest()
    c.models.install({"id":"fixture","revision":"r1","publisher":"fixture","source":"synthetic",
        "digest":digest,"size":len(data),"license":None},data)
    payload=i.canonical({"kind":"text","text":"fixture"});pkg="fixture.chat"
    m={"schema":"fixture-1","package_id":pkg,"version":"1.0.0","publisher":"fixture publisher",
        "key_id":"one","runtime":"declarative-ui-v1","entrypoint":"ui.json","capabilities":["model.inference.local"],
        "payload_sha256":hashlib.sha256(payload).hexdigest(),"payload_size":len(payload),"license":None}
    raw=i.canonical(m);ident=c.activate(raw,key.sign(raw),payload,True);c.approve_local(pkg,ident,"fixture","r1",True)
    return c,pkg,ident,data,digest
def measure(controller,mods,old=False):
    c,pkg,ident,data,digest=setup(controller,mods)
    orig=hashlib.sha256;scans=[]
    def counted(b=b"",*a,**kw):
        scans.append(len(b));return orig(b,*a,**kw)
    hashlib.sha256=counted
    try:
        result=c.verify_route(pkg,ident,"fixture","r1")
        if old:assert hashlib.sha256(result).hexdigest()==digest
        else:assert result==digest
    finally:hashlib.sha256=orig
    return {"return_type":type(result).__name__,"artifact_hash_calls":len(scans),"artifact_bytes_hashed":sum(scans)}
def packet(controller,session,mods):
    c,pkg,ident,data,digest=setup(controller,mods);pos=[];neg=[]
    measurement=measure(controller,mods)
    assert measurement["return_type"]=="str" and measurement["artifact_hash_calls"]==1
    pos.append("verified digest exposed instead of model bytes")
    def permit():
        try:return c.verify_route(pkg,ident,"fixture","r1")==digest
        except ValueError:return False
    def corrupt():
        with c.models.db:c.models.db.execute("UPDATE artifact SET data=? WHERE digest=?",(b"x"*len(data),digest))
    def restore():
        with c.models.db:c.models.db.execute("UPDATE artifact SET data=? WHERE digest=?",(data,digest))
    def reject(label,s,fn):
        try:fn()
        except ValueError:
            assert s.state=="ready" and not s.partial and not s.history;neg.append(label);return
        raise AssertionError(label)
    s=session.Session(session.AdapterFixture(),permit);s.load(data,digest,"fixture-local")
    s.start("fixture",2);corrupt();calls=s.adapter.calls
    reject("corrupt stored artifact before next fragment",s,s.tick)
    assert s.adapter.calls==calls;restore()
    class Midcall:
        backend="fixture-local"
        def stream(self):
            corrupt();yield "synthetic"
    t=session.Session(Midcall(),permit);t.load(data,digest,"fixture-local");t.start("fixture",1)
    reject("corruption during fragment before history commit",t,t.tick);restore()
    s.start("fixture retry",1);assert s.tick()=="bounded"
    pos.append("restored synthetic bytes allow explicit fixture retry")
    return {"evidence_class":"HOST_DIGEST_ONLY_GUARD_CORRUPTION_FIXTURE",
        "positive":pos,"negative":neg,"direct_guard_measurement":measurement,
        "physical_devices":0,"actual_generated_tokens":0,"async_thread_safety":False}
if __name__=="__main__":print(json.dumps(packet(*load_modules()),indent=2))
