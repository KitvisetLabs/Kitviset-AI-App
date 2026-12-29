#!/usr/bin/env python3
"""Declarative Mini App host policy reference, no executable or network I/O."""
import json

CAPS={"model.discovery","model.inference.local","user.file.read","user.media.read",
      "camera","microphone","local.notification","agent.message","network.noninference"}
SCOPED={"user.file.read","user.media.read","network.noninference","agent.message"}

def require(ok,reason):
    if not ok: raise ValueError(reason)

class Broker:
    def __init__(self):
        self.declared={}; self.grants={}
    def register(self,app,capabilities):
        require(type(app) is str and bool(app) and app not in self.declared,"app identity")
        require(type(capabilities) is list and all(type(c) is str and c in CAPS for c in capabilities)
                and len(set(capabilities))==len(capabilities),"unknown/duplicate mandatory capability")
        self.declared[app]=set(capabilities)
    def grant(self,app,cap,scope,approved=False):
        require(cap in self.declared.get(app,set()) and approved is True,"no explicit approval/declaration")
        require((type(scope) is str and bool(scope)) if cap in SCOPED else scope is None,"missing/wrong scope")
        self.grants.setdefault((app,cap),set()).add(scope)
    def revoke(self,app,cap,scope):
        self.grants.get((app,cap),set()).discard(scope)
    def uninstall(self,app):
        self.declared.pop(app,None)
        self.grants={k:v for k,v in self.grants.items() if k[0]!=app}
    def authorize(self,app,cap,scope=None,request_class=None):
        # This is only a trusted-host decision interface. Runtime must
        # derive request_class itself, not trust untrusted Mini App labels.
        require(cap in self.declared.get(app,set()),"undeclared or removed")
        require(scope in self.grants.get((app,cap),set()),"no matching granted scope")
        if cap=="network.noninference":
            require(request_class=="noninference","remote/unknown inference forbidden")
        elif cap=="model.inference.local":
            require(request_class=="local_inference","nonlocal inference forbidden")
        else:
            require(request_class is None,"unexpected request class")
        return "ALLOW_POLICY_ONLY"

def packet():
    b=Broker(); positive=[]; negative=[]
    def ok(label,fn):
        require(fn()=="ALLOW_POLICY_ONLY",label); positive.append(label)
    def reject(label,fn):
        try: fn()
        except ValueError: negative.append(label); return
        raise AssertionError(label+" allowed")
    reject("unknown mandatory cap",lambda:b.register("bad",["native.execute"]))
    b.register("chat",["model.inference.local","user.file.read","network.noninference"])
    b.register("other",["user.file.read"])
    reject("initial network deny",lambda:b.authorize("chat","network.noninference","registry", "noninference"))
    reject("approval absent",lambda:b.grant("chat","user.file.read","file-a"))
    reject("undeclared access",lambda:b.grant("chat","camera",None,True))
    reject("missing scope",lambda:b.grant("chat","user.file.read",None,True))
    b.grant("chat","model.inference.local",None,True)
    ok("local route",lambda:b.authorize("chat","model.inference.local",None,"local_inference"))
    reject("remote route via inference",lambda:b.authorize("chat","model.inference.local",None,"remote_inference"))
    b.grant("chat","network.noninference","registry",True)
    ok("explicit non-inference network policy",lambda:b.authorize("chat","network.noninference","registry","noninference"))
    reject("remote inference despite network grant",lambda:b.authorize("chat","network.noninference","registry","remote_inference"))
    reject("unclassified network request",lambda:b.authorize("chat","network.noninference","registry"))
    reject("network scope mismatch",lambda:b.authorize("chat","network.noninference","other-service","noninference"))
    b.grant("chat","user.file.read","file-a",True)
    ok("selected file token",lambda:b.authorize("chat","user.file.read","file-a"))
    reject("different file token",lambda:b.authorize("chat","user.file.read","file-b"))
    reject("other app cannot use grant",lambda:b.authorize("other","user.file.read","file-a"))
    b.revoke("chat","user.file.read","file-a")
    reject("revocation",lambda:b.authorize("chat","user.file.read","file-a"))
    b.uninstall("chat")
    reject("uninstalled app",lambda:b.authorize("chat","model.inference.local",None,"local_inference"))
    return {"evidence_class":"HOST_POLICY_CONTRACT_ONLY","positive":positive,"negative_rejected":negative,
            "physical_devices":0,"network_requests":0,"actual_sandbox":False,"signature_validation":False}

if __name__=="__main__":
    print(json.dumps(packet(),indent=2))
