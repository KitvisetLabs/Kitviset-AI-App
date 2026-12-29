#!/usr/bin/env python3
"""Verified-review ledger with fixture publisher continuity and antirollback."""
import hashlib
import importlib.util
import json
from pathlib import Path
def load_modules():
    base=Path(__file__).resolve().parents[1]
    out=[]
    for name,p in (("signed","signed-mini-app-inspection-v1/inspect_fixture.py"),("broker","mini-app-policy-v1/broker.py")):
        s=importlib.util.spec_from_file_location(name,base/p);m=importlib.util.module_from_spec(s)
        s.loader.exec_module(m);out.append(m)
    return out
def require(x,msg):
    if not x:raise ValueError(msg)
class ReviewLedger:
    def __init__(self,inspector):
        self.inspector=inspector;self.trusted={};self.revoked=set();self.latest={}
    def trust(self,kid,publisher,public_key,approved=False):
        require(approved is True and kid not in self.trusted and kid not in self.revoked,"no approved new trust")
        self.trusted[kid]=(publisher,public_key)
    def revoke(self,kid,approved=False):
        require(approved is True and kid in self.trusted,"no approved revocation")
        del self.trusted[kid];self.revoked.add(kid)
    def review(self,raw,sig,payload):
        decision=self.inspector.inspect(raw,sig,payload,self.trusted)
        m=json.loads(raw);version=tuple(int(x) for x in m["version"].split("."))
        require(".".join(map(str,version))==m["version"],"noncanonical version")
        package=m["package_id"];digest=hashlib.sha256(raw).hexdigest()
        old=self.latest.get(package)
        if old:
            require(old[0]==m["publisher"],"publisher changed")
            require(version>=old[1],"rollback")
            require(version!=old[1] or digest==old[2],"same version equivocation")
        self.latest[package]=(m["publisher"],version,digest)
        return decision
def packet(mods):
    insp,broker_mod=mods; ledger=ReviewLedger(insp);broker=broker_mod.Broker()
    # Public fixture seeds; never production publisher credentials.
    key=insp.Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    key2=insp.Ed25519PrivateKey.from_private_bytes(bytes(range(1,33)))
    key3=insp.Ed25519PrivateKey.from_private_bytes(bytes(range(2,34)))
    payload=insp.canonical({"kind":"text","text":"fixture"})
    base={"schema":"fixture-1","package_id":"fixture.chat","version":"1.0.0","publisher":"fixture owner",
         "key_id":"one","runtime":"declarative-ui-v1","entrypoint":"ui.json","capabilities":["model.inference.local"],
         "payload_sha256":hashlib.sha256(payload).hexdigest(),"payload_size":len(payload),"license":None}
    def review(obj,k):
        raw=insp.canonical(obj);return ledger.review(raw,k.sign(raw),payload)
    passed=[];rejected=[]
    def ok(label,fn):
        require(fn()["decision"]=="INSPECT_ONLY_NOT_INSTALL",label);passed.append(label)
    def reject(label,fn):
        before=(dict(ledger.latest),dict(ledger.trusted),set(ledger.revoked))
        try:fn()
        except ValueError:
            require(before==(ledger.latest,ledger.trusted,ledger.revoked),"rejected changed state");rejected.append(label);return
        raise AssertionError(label)
    reject("trust without approval",lambda:ledger.trust("one","fixture owner",key.public_key()))
    ledger.trust("one","fixture owner",key.public_key(),True)
    ok("first inspection",lambda:review(base,key))
    ok("same immutable review idempotent",lambda:review(base,key))
    reject("same version capability change",lambda:review(dict(base,capabilities=[]),key))
    reject("version ambiguity",lambda:review(dict(base,version="01.0.1"),key))
    ok("newer signed version",lambda:review(dict(base,version="1.0.1"),key))
    reject("older signed version",lambda:review(base,key))
    reject("revoke without approval",lambda:ledger.revoke("one"))
    ledger.revoke("one",True)
    reject("revoked publisher key",lambda:review(dict(base,version="1.0.2"),key))
    reject("revoked key cannot be re-added",lambda:ledger.trust("one","fixture owner",key.public_key(),True))
    reject("unapproved replacement key",lambda:ledger.trust("two","fixture owner",key2.public_key()))
    ledger.trust("two","fixture owner",key2.public_key(),True)
    ok("approved replacement key newer revision",lambda:review(dict(base,version="1.0.2",key_id="two"),key2))
    ledger.trust("other","other publisher",key3.public_key(),True)
    reject("different trusted publisher package takeover",lambda:review(dict(base,version="2.0.0",publisher="other publisher",key_id="other"),key3))
    # Inspection and registration still do not confer consent.
    broker.register("fixture.chat",base["capabilities"])
    reject("signed review not user grant",lambda:broker.authorize("fixture.chat","model.inference.local",None,"local_inference"))
    return {"evidence_class":"HOST_SIGNED_REVIEW_TRUST_LIFECYCLE_FIXTURE_ONLY","positive":passed,
            "negative_rejected":rejected,"production_keys_used":0,"actual_apps_installed":0,"physical_devices":0}
if __name__=="__main__":print(json.dumps(packet(load_modules()),indent=2))
