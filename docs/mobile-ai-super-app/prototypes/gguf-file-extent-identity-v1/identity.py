#!/usr/bin/env python3
"""Actual file-backed extent identity/interposition controls, not full immutability."""
import json,os,sys,tempfile
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-file-backed-preflight-v1"));sys.path.insert(0,str(base/"gguf-combined-preflight-v1"))
from file_preflight import inspect_file,Reject
from combined import fixture
OFFSET=16*1024*1024;SIZE=288+OFFSET+144
def create(path):
    with path.open("wb") as f:f.write(fixture(offset=OFFSET));f.truncate(SIZE)
def ident(s):return (s.st_dev,s.st_ino,s.st_size)
class Interposed:
    def __init__(self,f,hook):self.f=f;self.hook=hook;self.did=False
    def fileno(self):return self.f.fileno()
    def tell(self):return self.f.tell()
    def read(self,n):
        b=self.f.read(n)
        if not self.did:self.did=True;self.hook()
        return b
def packet():
    rows=[]
    for case,want in [("normal","preflight-only"),("truncate-after-initial-stat","blocked-extent-changed"),("replace-same-size","blocked-path-identity")]:
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);path=root/"fixture";create(path)
            def hook():
                if case=="truncate-after-initial-stat":
                    with path.open("r+b") as other:other.truncate(SIZE-1)
                if case=="replace-same-size":
                    other=root/"replacement";create(other);os.replace(other,path)
            with path.open("rb") as f:
                before=ident(os.fstat(f.fileno()));p=inspect_file(Interposed(f,hook),SIZE)
                after=ident(os.fstat(f.fileno()));named=ident(path.stat())
                # Prior parser upper-bounds against initial file size only; recheck descriptor and path after scan.
                verdict="blocked-extent-changed" if after!=before else ("blocked-path-identity" if named!=before else "preflight-only")
                assert verdict==want,(case,verdict)
                rows.append({"case":case,"unguarded_initial_size_parser":"preflight-only","guarded_verdict":verdict,
                             "header_bytes_read":p["header_read_bytes"],"initial_size":before[2],"post_descriptor_size":after[2]})
    return {"evidence_class":"ACTUAL_HOST_GGUF_FILE_EXTENT_IDENTITY_CONTROL","rows":rows,"synthetic_sparse_file":True,
            "actual_qwen_bytes_read":0,"actual_model_runs":0,"native_devices":0,"continuous_immutability_proven":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
