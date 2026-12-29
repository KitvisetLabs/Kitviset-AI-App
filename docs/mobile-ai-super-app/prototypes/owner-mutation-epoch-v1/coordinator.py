#!/usr/bin/env python3
"""Fixture coordinator fences all registered gates before owner mutation."""
import hashlib
import importlib.util
import json
import threading
from pathlib import Path
def load_modules():
    root=Path(__file__).resolve().parents[1];out=[]
    for name,p in (("gate","owner-thread-route-gate-v1/rendezvous.py"),("controller","signed-revision-local-consent-v1/controller.py")):
        s=importlib.util.spec_from_file_location(name,root/p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);out.append(m)
    return out
class Coordinator:
    def __init__(self):self.owner=threading.get_ident();self.gates=[]
    def register(self,gate):
        if threading.get_ident()!=self.owner:raise ValueError("not owner")
        self.gates.append(gate)
    def apply(self,action):
        if threading.get_ident()!=self.owner:raise ValueError("not owner")
        for gate in self.gates:gate.invalidate()
        return action()
def setup(controller,mods):
    c=controller.Controller(mods);i=c.insp;key=i.Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    c.ledger.trust("one","fixture publisher",key.public_key(),True)
    data=b"synthetic route mutation";digest=hashlib.sha256(data).hexdigest()
    c.models.install({"id":"fixture","revision":"r1","publisher":"fixture","source":"synthetic",
                       "digest":digest,"size":len(data),"license":None},data)
    payload=i.canonical({"kind":"text","text":"fixture"});pkg="fixture.chat"
    manifest={"schema":"fixture-1","package_id":pkg,"version":"1.0.0","publisher":"fixture publisher",
       "key_id":"one","runtime":"declarative-ui-v1","entrypoint":"ui.json","capabilities":["model.inference.local"],
       "payload_sha256":hashlib.sha256(payload).hexdigest(),"payload_size":len(payload),"license":None}
    def activate(version):
        raw=i.canonical(dict(manifest,version=version));return c.activate(raw,key.sign(raw),payload,True)
    ident=activate("1.0.0");c.approve_local(pkg,ident,"fixture","r1",True)
    return c,ident,activate,lambda:c.verify_route(pkg,ident,"fixture","r1")==digest
def delayed(gate):
    answer=[];t=threading.Thread(target=lambda:answer.append(gate()),daemon=True);t.start()
    req=gate.requests.get(timeout=5);allowed=gate.check();assert allowed
    return t,answer,req,allowed
def finish(gate,pending,wanted):
    t,answer,req,allowed=pending;gate.publish(req,allowed);t.join(5)
    assert not t.is_alive() and answer==[wanted],answer
def packet(gate_mod,controller,mods):
    c,ident,activate,verify=setup(controller,mods);g=gate_mod.OwnerGate(verify,1)
    p=delayed(g);activate("1.0.1");finish(g,p,True)
    baseline={"direct_mutation_without_invalidation_stale_true":True}
    pos=[];neg=[]
    for label in ("upgrade","dependency removal","revocation","failed mutation"):
        c,ident,activate,verify=setup(controller,mods);g=gate_mod.OwnerGate(verify,1);co=Coordinator();co.register(g)
        p=delayed(g)
        if label=="upgrade":co.apply(lambda:activate("1.0.1"))
        elif label=="dependency removal":co.apply(lambda:c.models.uninstall_client(ident))
        elif label=="revocation":co.apply(lambda:c.revoke_key("one",True))
        else:
            try:co.apply(lambda:activate("0.0.1"))
            except ValueError:pass
            else:raise AssertionError("bad version accepted")
        finish(g,p,False);neg.append(label+" invalidates delayed reply")
        if label=="failed mutation":
            fresh=delayed(g);finish(g,fresh,True);pos.append("fresh verification after failed mutation")
    return {"evidence_class":"HOST_OWNER_MUTATION_EPOCH_COORDINATOR_FIXTURE","baseline":baseline,
            "positive":pos,"negative":neg,"physical_devices":0,"actual_generated_tokens":0,
            "atomic_native_dispatch":False,"all_production_mutations_covered":False}
if __name__=="__main__":
    g,c=load_modules();print(json.dumps(packet(g,c,c.load_modules()),indent=2))
