#!/usr/bin/env python3
"""Synthetic approved review -> consent -> local fixture; no real install."""
import hashlib
import copy
import importlib.util
import io
import json
from pathlib import Path
def load_modules():
    root=Path(__file__).resolve().parents[1]
    out=[]
    for p in ("signed-mini-app-inspection-v1/inspect_fixture.py","signed-review-trust-v1/review_ledger.py",
              "mini-app-policy-v1/broker.py","model-manager-lifecycle-v1/model_manager.py",
              "model-stream-integrity-v1/stream_verify.py"):
        s=importlib.util.spec_from_file_location("fixture_"+str(len(out)),root/p)
        m=importlib.util.module_from_spec(s);s.loader.exec_module(m);out.append(m)
    return out
def require(ok,msg):
    if not ok:raise ValueError(msg)
class Controller:
    def __init__(self,mods):
        self.insp,self.review,self.broker_mod,self.model_mod,self.stream=mods
        self.ledger=self.review.ReviewLedger(self.insp);self.broker=self.broker_mod.Broker()
        self.models=self.model_mod.ModelManager();self.active={};self.calls=0;self.pending_retire=set()
    def retire(self,package):
        if package not in self.active:return
        ident,_,_=self.active.pop(package)
        self.pending_retire.add(ident)
        self.retry_retire(ident)
    def retry_retire(self,ident):
        require(ident in self.pending_retire,"no pending retirement")
        self.broker.uninstall(ident)
        self.models.uninstall_client(ident)
        self.pending_retire.remove(ident)
    def activate(self,raw,sig,payload,approved=False):
        require(approved is True,"no fixture activation approval")
        before_latest=dict(self.ledger.latest);before_active=dict(self.active)
        before_declared=copy.deepcopy(self.broker.declared);before_grants=copy.deepcopy(self.broker.grants)
        try:
            d=self.ledger.review(raw,sig,payload)
            require(d["decision"]=="INSPECT_ONLY_NOT_INSTALL","review")
            m=json.loads(raw);pkg=m["package_id"];ident=pkg+":"+hashlib.sha256(raw).hexdigest()
            current=self.active.get(pkg)
            if current is not None and current[0]==ident:return ident
            # One host SQL transaction plus exact in-memory compensation.
            # Avoid nested retire()/uninstall_client() transaction commits.
            with self.models.db:
                if current is not None:
                    self.broker.uninstall(current[0])
                    self.models.db.execute("DELETE FROM dependency WHERE client=?",(current[0],))
                self.broker.register(ident,m["capabilities"])
                self.active[pkg]=(ident,m["key_id"],m["version"])
            return ident
        except Exception:
            self.ledger.latest=before_latest;self.active=before_active
            self.broker.declared=before_declared;self.broker.grants=before_grants
            raise
    def approve_local(self,pkg,ident,model_id,revision,approved=False):
        require(approved is True and self.active.get(pkg,("",None,None))[0]==ident,"stale or no consent")
        cap="model.inference.local"
        require(cap in self.broker.declared.get(ident,set()),"local capability undeclared")
        grant_key=(ident,cap)
        old_scopes=self.broker.grants.get(grant_key)
        prior_scopes=None if old_scopes is None else set(old_scopes)
        # Reference and grant are separate stores. Roll back the SQL reference
        # and restore the exact prior grant entry if this host operation fails.
        try:
            with self.models.db:
                self.models.db.execute("INSERT OR IGNORE INTO dependency VALUES(?,?,?)",
                                       (ident,model_id,revision))
                self.broker.grant(ident,cap,None,True)
        except Exception:
            if prior_scopes is None:self.broker.grants.pop(grant_key,None)
            else:self.broker.grants[grant_key]=prior_scopes
            raise
    def revoke_key(self,kid,approved=False):
        self.ledger.revoke(kid,approved)
        failures=[]
        # Revocation takes effect first. A cleanup error must never restore trust
        # or stop retirement of other affected identities.
        for p,(_,key,_) in list(self.active.items()):
            if key==kid:
                try:self.retire(p)
                except Exception as e:failures.append(type(e).__name__)
        return {"pending_retire":sorted(self.pending_retire),"cleanup_failures":failures}
    def verify_route(self,pkg,ident,model_id,revision,remote=None):
        require(remote is None,"no remote fallback")
        active=self.active.get(pkg)
        require(active is not None and active[0]==ident and active[1] in self.ledger.trusted,"inactive/revoked identity")
        self.broker.authorize(ident,"model.inference.local",None,"local_inference")
        row=self.models.db.execute("""SELECT artifact.data,artifact.digest FROM dependency
            JOIN model USING(id,revision) JOIN artifact USING(digest)
            WHERE dependency.client=? AND dependency.id=? AND dependency.revision=?""",(ident,model_id,revision)).fetchone()
        require(row is not None and hashlib.sha256(row[0]).hexdigest()==row[1],"stale dependency or digest")
        return row[1]  # verified digest, never expose artifact bytes to the guard
    def call(self,pkg,ident,model_id,revision,remote=None):
        self.verify_route(pkg,ident,model_id,revision,remote)
        self.calls+=1
        return "LOCAL_FIXTURE_ONLY"
def packet(mods):
    c=Controller(mods);i=c.insp
    key=i.Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    key2=i.Ed25519PrivateKey.from_private_bytes(bytes(range(1,33)))
    c.ledger.trust("one","fixture publisher",key.public_key(),True)
    data=b"synthetic non-model";digest=hashlib.sha256(data).hexdigest()
    c.models.install({"id":"fixture","revision":"r1","publisher":"fixture","source":"synthetic",
        "digest":digest,"size":len(data),"license":None},c.stream.verify_stream(io.BytesIO(data),len(data),digest,64,8))
    payload=i.canonical({"kind":"text","text":"synthetic only"})
    manifest={"schema":"fixture-1","package_id":"fixture.chat","version":"1.0.0","publisher":"fixture publisher",
        "key_id":"one","runtime":"declarative-ui-v1","entrypoint":"ui.json","capabilities":["model.inference.local"],
        "payload_sha256":hashlib.sha256(payload).hexdigest(),"payload_size":len(payload),"license":None}
    pkg="fixture.chat"; positive=[];negative=[]
    def activation(m,k,approved=True):
        raw=i.canonical(m);return c.activate(raw,k.sign(raw),payload,approved)
    def call(ident,revision="r1",remote=None):return c.call(pkg,ident,"fixture",revision,remote)
    def ok(label,ident):
        n=c.calls;require(call(ident)=="LOCAL_FIXTURE_ONLY" and c.calls==n+1,label);positive.append(label)
    def reject(label,fn):
        n=c.calls
        try:fn()
        except ValueError:require(c.calls==n,"denied invoked adapter");negative.append(label);return
        raise AssertionError(label)
    reject("unapproved activation",lambda:activation(manifest,key,False))
    one=activation(manifest,key)
    reject("review does not grant local consent",lambda:call(one))
    c.approve_local(pkg,one,"fixture","r1",True);ok("approved current identity",one)
    require(activation(manifest,key)==one,"idempotent review identity")
    ok("idempotent same manifest",one)
    two=activation(dict(manifest,version="1.0.1"),key)
    reject("old identity after upgrade",lambda:call(one))
    reject("upgrade must reacquire consent",lambda:call(two))
    c.approve_local(pkg,two,"fixture","r1",True);ok("new explicit consent",two)
    reject("remote route despite consent",lambda:call(two,remote="fixture"))
    reject("wrong model revision",lambda:call(two,revision="r2"))
    c.revoke_key("one",True)
    reject("revoked active key",lambda:call(two))
    reject("revoked key new signed version",lambda:activation(dict(manifest,version="1.0.2"),key))
    c.ledger.trust("two","fixture publisher",key2.public_key(),True)
    three=activation(dict(manifest,version="1.0.2",key_id="two"),key2)
    reject("rotated key no inherited consent",lambda:call(three))
    c.approve_local(pkg,three,"fixture","r1",True);ok("rotated key fresh consent",three)
    require(c.models.snapshot()==(1,1,1),"old reference not removed")
    return {"evidence_class":"HOST_SIGNED_REVISION_LOCAL_CONSENT_INTEGRATION_FIXTURE",
       "positive":positive,"negative_rejected":negative,"fixture_calls":c.calls,
       "old_references_retired":True,"physical_devices":0,"actual_packages_installed":0,
       "actual_generated_tokens":0,"production_keys_used":0,"actual_network_capture":False}
if __name__=="__main__":print(json.dumps(packet(load_modules()),indent=2))
