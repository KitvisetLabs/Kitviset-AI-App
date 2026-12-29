#!/usr/bin/env python3
"""Bind local session checks to actual signed revision/model route fixture."""
import hashlib
import importlib.util
import json
from pathlib import Path
def load_modules():
    root=Path(__file__).resolve().parents[1];out=[]
    for name,p in (("controller","signed-revision-local-consent-v1/controller.py"),
                   ("session","local-session-lifecycle-v1/session.py")):
        s=importlib.util.spec_from_file_location(name,root/p);m=importlib.util.module_from_spec(s)
        s.loader.exec_module(m);out.append(m)
    return out
def require(ok,msg):
    if not ok:raise ValueError(msg)
def packet(controller,session,mods):
    c=controller.Controller(mods);i=c.insp
    key=i.Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    key2=i.Ed25519PrivateKey.from_private_bytes(bytes(range(1,33)))
    c.ledger.trust("one","fixture publisher",key.public_key(),True)
    data=b"synthetic nonmodel binding";digest=hashlib.sha256(data).hexdigest()
    c.models.install({"id":"fixture","revision":"r1","publisher":"fixture","source":"synthetic",
        "digest":digest,"size":len(data),"license":None},data)
    payload=i.canonical({"kind":"text","text":"fixture"});pkg="fixture.chat"
    manifest={"schema":"fixture-1","package_id":pkg,"version":"1.0.0","publisher":"fixture publisher",
        "key_id":"one","runtime":"declarative-ui-v1","entrypoint":"ui.json","capabilities":["model.inference.local"],
        "payload_sha256":hashlib.sha256(payload).hexdigest(),"payload_size":len(payload),"license":None}
    def activate(m,k):
        raw=i.canonical(m);return c.activate(raw,k.sign(raw),payload,True)
    def grant(ident):c.approve_local(pkg,ident,"fixture","r1",True)
    def create(ident):
        def permit():
            try:return hashlib.sha256(c.verify_route(pkg,ident,"fixture","r1")).hexdigest()==digest
            except ValueError:return False
        return session.Session(session.AdapterFixture(),permit)
    def load(s):s.load(data,digest,"fixture-local")
    pos=[];neg=[]
    def reject(label,fn):
        try:fn()
        except ValueError:neg.append(label);return
        raise AssertionError(label)
    def denied_running(label,s):
        hits=s.adapter.calls;reject(label,s.tick)
        require(s.adapter.calls==hits and not s.history and not s.partial and s.state=="ready","denied session side effect")
    one=activate(manifest,key);s=create(one)
    reject("signed activation lacks consent",lambda:load(s))
    grant(one);load(s);s.start("fixture upgrade",3);s.tick()
    two=activate(dict(manifest,version="1.0.1"),key)
    denied_running("upgrade retires prior streaming identity",s)
    reject("old session cannot start",lambda:s.start("fixture",1))
    t=create(two);reject("new revision cannot load without fresh consent",lambda:load(t))
    grant(two);load(t);t.start("fixture valid",1);require(t.tick()=="bounded","valid stream")
    pos.append("current signed revision and model consent reached bounded fixture")
    t.delete_history();t.start("fixture revoked",3);t.tick();c.revoke_key("one",True)
    denied_running("publisher revocation stops active stream",t)
    c.ledger.trust("two","fixture publisher",key2.public_key(),True)
    three=activate(dict(manifest,version="1.0.2",key_id="two"),key2);r=create(three);grant(three);load(r)
    r.start("fixture dependency",3);r.tick();c.models.uninstall_client(three)
    denied_running("model dependency removal stops stream",r)
    grant(three);r.start("fixture retry",1);require(r.tick()=="bounded","retry")
    pos.append("fresh reference after approval permits retry")
    require(c.calls==0,"guard must not invoke controller sentinel")
    return {"evidence_class":"HOST_SIGNED_ROUTE_SESSION_COMPOSITION_FIXTURE","positive":pos,"negative":neg,
        "controller_dispatch_calls":c.calls,"actual_generated_tokens":0,"physical_devices":0,
        "actual_network_capture":False,"async_thread_safety":False}
if __name__=="__main__":
    c,s=load_modules();print(json.dumps(packet(c,s,c.load_modules()),indent=2))
