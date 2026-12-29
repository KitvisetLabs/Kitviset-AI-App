#!/usr/bin/env python3
"""Actual host sparse GGUF fixture logical vs allocated copy accounting."""
import hashlib,json,os,sys,tempfile,time
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-combined-preflight-v1"))
from combined import fixture
OFFSET=16*1024*1024;SIZE=288+OFFSET+144;CHUNK=65536
def stats(path):
    s=path.stat();return {"logical_bytes":s.st_size,"allocated_bytes_reported":s.st_blocks*512}
def copy(src,dst,cap):
    n=src.stat().st_size
    if type(cap) is not int or cap<n:return {"status":"blocked-cap","bytes_read":0}
    count=0;digest=hashlib.sha256();start=time.perf_counter_ns()
    with src.open("rb") as f,dst.open("xb") as out:
        for b in iter(lambda:f.read(CHUNK),b""):
            count+=len(b);out.write(b);digest.update(b)
        out.flush();os.fsync(out.fileno())
    check=hashlib.sha256()
    with dst.open("rb") as f:
        for b in iter(lambda:f.read(CHUNK),b""):check.update(b)
    assert count==n and check.hexdigest()==digest.hexdigest()
    return {"status":"host-copy-verified","bytes_read":count,"sha256":digest.hexdigest(),"elapsed_ns":time.perf_counter_ns()-start}
def packet():
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);src=root/"sparse";dst=root/"dense"
        with src.open("wb") as f:f.write(fixture(offset=OFFSET));f.truncate(SIZE);f.flush();os.fsync(f.fileno())
        before=stats(src);short=copy(src,root/"blocked",SIZE-1);assert short["status"]=="blocked-cap" and not (root/"blocked").exists()
        unknown=copy(src,root/"unknown",None);assert unknown["status"]=="blocked-cap" and not (root/"unknown").exists()
        out=copy(src,dst,SIZE);after=stats(dst);assert before["logical_bytes"]==after["logical_bytes"]==SIZE
        return {"evidence_class":"ACTUAL_HOST_SYNTHETIC_SPARSE_GGUF_COPY_BUDGET","source":before,"destination":after,
                "retained_logical_bytes":before["logical_bytes"]+after["logical_bytes"],"copy":out,"short_cap":short,"unknown_cap":unknown,
                "copy_chunk_requested_bytes":CHUNK,"actual_peak_memory":None,"actual_qwen_model_bytes":0,"native_devices":0}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
