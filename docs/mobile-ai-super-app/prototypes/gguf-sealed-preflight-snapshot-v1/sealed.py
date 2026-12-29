#!/usr/bin/env python3
"""Actual small synthetic sealed memfd preflight and consumed digest."""
import hashlib,fcntl,os,sys,tempfile,json,errno
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-file-backed-preflight-v1"))
from file_preflight import inspect_file,fixture
def packet():
    rows=[]
    good=fixture();pin=hashlib.sha256(good).digest()
    try:fd=os.memfd_create("synthetic-gguf",os.MFD_ALLOW_SEALING)
    except (AttributeError,OSError) as e:return dict(evidence_class="ACTUAL_HOST_GGUF_SEALED_PREFLIGHT_SNAPSHOT",rows=[dict(supported=False,error=type(e).__name__)],native_devices=0,actual_qwen_bytes=0)
    try:
        os.write(fd,good);mask=fcntl.F_SEAL_WRITE|fcntl.F_SEAL_GROW|fcntl.F_SEAL_SHRINK|fcntl.F_SEAL_SEAL
        fcntl.fcntl(fd,fcntl.F_ADD_SEALS,mask);assert fcntl.fcntl(fd,fcntl.F_GET_SEALS)==mask
        with os.fdopen(os.dup(fd),"rb") as f:
            f.seek(0);pre=inspect_file(f,len(good));f.seek(0);raw=f.read();assert hashlib.sha256(raw).digest()==pin
        rejects=[]
        for case,fn in (("write",lambda:os.pwrite(fd,b"x",0)),("truncate",lambda:os.ftruncate(fd,len(good)-1))):
            try:fn()
            except OSError as e:assert e.errno==errno.EPERM;rejects.append(case)
            else:raise AssertionError(case)
        rows.append(dict(supported=True,seal_mask=mask,synthetic_bytes=len(good),preflight=pre,digest_matches=True,mutation_rejects=rejects))
    finally:os.close(fd)
    return dict(evidence_class="ACTUAL_HOST_GGUF_SEALED_PREFLIGHT_SNAPSHOT",rows=rows,native_devices=0,actual_qwen_bytes=0,selector_authority=False)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
