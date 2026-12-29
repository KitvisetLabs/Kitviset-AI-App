#!/usr/bin/env python3
"""Combine prior host references with a fixture local adapter; no inference."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path

def load_modules():
    root=Path(__file__).resolve().parents[1]
    out=[]
    for name,path in [("broker_fixture","mini-app-policy-v1/broker.py"),
                      ("model_fixture","model-manager-lifecycle-v1/model_manager.py"),
                      ("stream_fixture","model-stream-integrity-v1/stream_verify.py")]:
        spec=importlib.util.spec_from_file_location(name,root/path)
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);out.append(mod)
    return out
class LocalFixture:
    def __init__(self):self.calls=0
    def invoke(self,data):
        self.calls+=1
        return {"outcome":"LOCAL_FIXTURE_CALLED","artifact_sha256":hashlib.sha256(data).hexdigest()}

def packet(modules):
    broker_mod,model_mod,stream_mod=modules
    b=broker_mod.Broker(); m=model_mod.ModelManager(); a=LocalFixture()
    data=b"synthetic not model weights"; digest=hashlib.sha256(data).hexdigest()
    manifest={"id":"fixture","revision":"v1","publisher":"synthetic fixture",
      "source":"synthetic only","digest":digest,"size":len(data),"license":None}
    m.install(manifest,stream_mod.verify_stream(io.BytesIO(data),len(data),digest,64,8))
    b.register("chat",["model.inference.local"]); b.register("other",["model.inference.local"])
    m.add_reference("chat","fixture","v1")
    def dispatch(app,model_id="fixture",revision="v1",backend="fixture-local",remote_endpoint=None):
        if backend!="fixture-local" or remote_endpoint is not None:raise ValueError("no remote/unsupported route")
        b.authorize(app,"model.inference.local",None,"local_inference")
        row=m.db.execute("""SELECT artifact.data,artifact.digest FROM dependency
                            JOIN model USING(id,revision) JOIN artifact USING(digest)
                            WHERE dependency.client=? AND dependency.id=? AND dependency.revision=?""",
                         (app,model_id,revision)).fetchone()
        if row is None:raise ValueError("no authorized model dependency")
        if hashlib.sha256(row[0]).hexdigest()!=row[1]:raise ValueError("stored bytes failed digest")
        return a.invoke(row[0])
    positive=[]; negative=[]
    def ok(label,fn):
        hits=a.calls; result=fn()
        if result!={"outcome":"LOCAL_FIXTURE_CALLED","artifact_sha256":digest} or a.calls!=hits+1:
            raise AssertionError(label)
        positive.append(label)
    def reject(label,fn):
        hits=a.calls
        try:fn()
        except ValueError:
            if a.calls!=hits:raise AssertionError("denied called adapter")
            negative.append(label);return
        raise AssertionError(label)
    reject("no grant",lambda:dispatch("chat"))
    b.grant("chat","model.inference.local",None,True)
    ok("grant plus model reference",lambda:dispatch("chat"))
    reject("remote endpoint even with grant",lambda:dispatch("chat",remote_endpoint="fixture-endpoint"))
    reject("unsupported adapter no fallback",lambda:dispatch("chat",backend="unknown"))
    reject("wrong immutable revision",lambda:dispatch("chat",revision="v2"))
    b.grant("other","model.inference.local",None,True)
    reject("other app has no model reference",lambda:dispatch("other"))
    b.revoke("chat","model.inference.local",None)
    reject("revoked grant before dispatch",lambda:dispatch("chat"))
    b.grant("chat","model.inference.local",None,True)
    ok("fresh consent after revocation",lambda:dispatch("chat"))
    m.uninstall_client("chat")
    reject("client model reference removed",lambda:dispatch("chat"))
    return {"evidence_class":"HOST_LOCAL_ROUTE_INTEGRATION_FIXTURE_ONLY","positive":positive,
            "negative":negative,"fixture_adapter_calls":a.calls,"actual_generated_tokens":0,
            "real_model_artifacts":0,"physical_devices":0,"actual_network_capture":False}
if __name__=="__main__":
    print(json.dumps(packet(load_modules()),indent=2))
