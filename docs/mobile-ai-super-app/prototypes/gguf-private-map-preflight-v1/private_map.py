#!/usr/bin/env python3
"""A sealed inode does not bind a private mutated view to its parsed semantics."""
import hashlib,fcntl,os,sys,json,mmap,struct
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-combined-preflight-v1"))
from combined import fixture,inspect,st
def packet():
    good=fixture();pin=hashlib.sha256(good).digest()
    needle=st("f32")+struct.pack("<IQ",1,4);pos=good.index(needle)+len(needle)-8
    fd=os.memfd_create("gguf-private",os.MFD_ALLOW_SEALING)
    try:
        assert os.write(fd,good)==len(good)
        seals=fcntl.F_SEAL_WRITE|fcntl.F_SEAL_GROW|fcntl.F_SEAL_SHRINK|fcntl.F_SEAL_SEAL
        fcntl.fcntl(fd,fcntl.F_ADD_SEALS,seals)
        rows=[]
        with mmap.mmap(fd,len(good),access=mmap.ACCESS_READ) as view:
            raw=view[:];assert hashlib.sha256(raw).digest()==pin
            ref=inspect(raw,len(raw));assert ref["tensor_payload_bytes"]==160
            try:view[pos]=8
            except TypeError:pass
            else:raise AssertionError("read-only map mutation")
            rows.append(dict(mode="read-only",observed_payload_bytes=160,view_matches_pin=True,accepted=True))
        with mmap.mmap(fd,len(good),access=mmap.ACCESS_COPY) as view:
            view[pos:pos+8]=struct.pack("<Q",8)
            raw=view[:];modified=inspect(raw,len(raw))
            assert modified["tensor_payload_bytes"]==176
            assert hashlib.sha256(os.pread(fd,len(good),0)).digest()==pin
            assert hashlib.sha256(raw).digest()!=pin
            assert fcntl.fcntl(fd,fcntl.F_GET_SEALS)==seals
            rows.append(dict(mode="private-copy",observed_payload_bytes=176,view_matches_pin=False,accepted=False,underlying_digest_matches=True))
        return dict(evidence_class="ACTUAL_HOST_GGUF_PRIVATE_MAP_PREFLIGHT",rows=rows,seal_mask=seals,synthetic_bytes=len(good),native_devices=0,actual_qwen_bytes=0,selector_authority=False)
    finally:os.close(fd)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
