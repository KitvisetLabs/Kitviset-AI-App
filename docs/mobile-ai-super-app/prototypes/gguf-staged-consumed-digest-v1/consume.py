#!/usr/bin/env python3
"""Actual bounded read of synthetic staged GGUF against independent expanded digest."""
import hashlib,json,sys,tempfile,zlib
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-bounded-transport-stage-v1"))
sys.path.insert(0,str(base/"gguf-install-retained-quota-v1"))
from stage import stage
from install import create,digest
def consume(path,expected,pin,cap):
    if type(cap)is not int or cap<expected:return None,0,0
    h=hashlib.sha256();total=0;peak=0
    with path.open("rb") as f:
        for raw in iter(lambda:f.read(65536),b""):
            total+=len(raw);peak=max(peak,len(raw))
            if total>expected:return None,total,peak
            h.update(raw)
    return (h.hexdigest() if total==expected and h.hexdigest()==pin else None),total,peak
def packet():
    rows=[]
    for mode in ("exact","short","unknown","modified","truncated"):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);old=p/"old";fixture=p/"fixture";src=p/"source";target=p/"stage";create(old,524288);create(fixture,1048576)
            raw=fixture.read_bytes();n=len(raw);pin=hashlib.sha256(raw).hexdigest();fixture.unlink();src.write_bytes(zlib.compress(raw,9));del raw
            retained=old.stat().st_size+src.stat().st_size;assert stage(src,target,n,pin,retained+n,retained)[0]=="staged"
            if mode=="modified":
                with target.open("r+b") as f:f.seek(-1,2);v=f.read(1);f.seek(-1,2);f.write(bytes([v[0]^1]))
            if mode=="truncated":
                with target.open("r+b") as f:f.truncate(n-1)
            result,total,peak=consume(target,n,pin,None if mode=="unknown" else n-(mode=="short"))
            assert (result is not None)==(mode=="exact")
            rows.append(dict(mode=mode,expected_bytes=n,actual_read_bytes=total,largest_read=peak,accepted=result is not None,published=False))
    return dict(evidence_class="ACTUAL_HOST_GGUF_STAGED_CONSUMED_DIGEST",rows=rows,native_devices=0,actual_qwen_bytes=0,protected_namespace=False)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
