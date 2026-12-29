#!/usr/bin/env python3
"""Conservative preflight for RAM-backed sealed snapshot; no phone memory claim."""
import hashlib,importlib.util,io,json,os
from pathlib import Path
def load_snapshot(root):
    p=root/"model-sealed-snapshot-v1/snapshot.py"
    s=importlib.util.spec_from_file_location("snapshot",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def gate(published_size,verified_size,available_for_app,runtime_reserve,safety,chunk):
    if type(published_size) is not int or published_size<=0:return ("invalid",None)
    values=(verified_size,available_for_app,runtime_reserve,safety,chunk)
    if any(v is None for v in values):return ("blocked-unknown",None)
    if not all(type(v) is int for v in values) or verified_size<=0 or available_for_app<=0 or runtime_reserve<0 or safety<=0 or not 0<chunk<=verified_size:
        return ("invalid",None)
    if verified_size!=published_size:return ("denied-size-mismatch",None)
    # Minimal conservative admission estimate, not measured peak RAM.
    estimate=verified_size+chunk+runtime_reserve+safety
    return ("admitted-host-budget" if estimate<=available_for_app else "denied-insufficient-budget",estimate)
class Counting(io.BytesIO):
    def __init__(self,b):super().__init__(b);self.reads=0
    def read(self,n=-1):self.reads+=1;return super().read(n)
def packet(root):
    m=load_snapshot(root);data=b"synthetic model snapshot";n=len(data);sha=hashlib.sha256(data).hexdigest();rows=[]
    # Candidate metadata is not verified model bytes or a device memory budget.
    candidate=json.loads((root.parent/"benchmarks/offline-mvp-v1/planned-qwen3-record.json").read_text())
    psize=candidate["model"]["size_bytes"]
    assert candidate["model"]["verified_hash"] is None and candidate["device"]["ram_bytes"] is None
    status,estimate=gate(psize,None,None,None,None,None);assert status=="blocked-unknown" and estimate is None
    rows.append({"mode":"published Qwen metadata only","status":status,"publisher_size_bytes":psize,"source_reads":0})
    def attempt(label,args,digest=sha):
        source=Counting(data);status,estimate=gate(*args);published=False
        if status=="admitted-host-budget":
            try:
                fd,seals=m.snapshot(source,args[1],digest,args[1],args[5])
                try:assert m.read_digest(fd,args[5])==(n,sha);published=True
                finally:os.close(fd)
            except ValueError:status="denied-sealed-verification"
        else:assert source.reads==0
        rows.append({"mode":label,"status":status,"minimum_estimate_bytes":estimate,"source_reads":source.reads,"sealed_snapshot":published})
        return status,published
    reserve=32;safety=16;chunk=8;cap=n+reserve+safety+chunk
    assert attempt("synthetic exact cap",(n,n,cap,reserve,safety,chunk))==("admitted-host-budget",True)
    assert attempt("one byte short",(n,n,cap-1,reserve,safety,chunk))==("denied-insufficient-budget",False)
    assert attempt("unknown runtime reserve",(n,n,cap,None,safety,chunk))==("blocked-unknown",False)
    assert attempt("missing verified size",(n,None,cap,reserve,safety,chunk))==("blocked-unknown",False)
    assert attempt("bool is not bytes",(n,n,True,reserve,safety,chunk))==("invalid",False)
    assert attempt("size mismatch",(n,n-1,cap,reserve,safety,chunk))==("denied-size-mismatch",False)
    assert attempt("bad digest admitted budget",(n,n,cap,reserve,safety,chunk),"0"*64)==("denied-sealed-verification",False)
    # Exact arithmetic without allocating gigantic fixtures.
    huge=2**54;estimate=huge+8+32+16
    assert gate(huge,huge,estimate-1,32,16,8)==("denied-insufficient-budget",estimate)
    rows.append({"mode":"large integer one-byte boundary no allocation","status":"denied-insufficient-budget","minimum_estimate_bytes":str(estimate)})
    return {"evidence_class":"HOST_SNAPSHOT_BUDGET_PREFLIGHT_ONLY","rows":rows,"real_model_bytes":0,
        "physical_devices":0,"measured_peak_ram":None,"mobile_ram_available":None,"native_runtime_fd_support":False,
        "automatically_fallback_to_unsealed":False}
if __name__=="__main__":print(json.dumps(packet(Path(__file__).resolve().parents[1]),indent=2))
