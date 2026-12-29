#!/usr/bin/env python3
"""Linux host memfd sealed synthetic snapshot; volatile RAM-backed, not mobile proof."""
import errno,fcntl,hashlib,io,json,mmap,os,platform,tempfile
from pathlib import Path
def require(ok,msg):
    if not ok:raise ValueError(msg)
def read_digest(fd,chunk):
    os.lseek(fd,0,os.SEEK_SET);h=hashlib.sha256();total=0
    while True:
        b=os.read(fd,chunk)
        if not b:break
        total+=len(b);h.update(b)
    os.lseek(fd,0,os.SEEK_SET)
    return total,h.hexdigest()
def snapshot(source,size,digest,maximum,chunk=8):
    require(type(size) is int and 0<size<=maximum and type(chunk) is int and 0<chunk<=maximum
            and isinstance(digest,str) and len(digest)==64,"bounds")
    require(hasattr(os,"memfd_create"),"unsupported host: no memfd")
    flags=os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING
    fd=os.memfd_create("synthetic-model-snapshot",flags)
    try:
        total=0
        while True:
            b=source.read(chunk)
            require(type(b) is bytes and len(b)<=chunk,"invalid chunk")
            if not b:break
            total+=len(b);require(total<=size and total<=maximum,"oversize")
            view=memoryview(b)
            while view:
                count=os.write(fd,view);require(count>0,"write failed");view=view[count:]
        require(total==size,"truncated")
        seals=fcntl.F_SEAL_WRITE|fcntl.F_SEAL_GROW|fcntl.F_SEAL_SHRINK|fcntl.F_SEAL_SEAL
        fcntl.fcntl(fd,fcntl.F_ADD_SEALS,seals)
        require(fcntl.fcntl(fd,fcntl.F_GET_SEALS)&seals==seals,"missing immutable seals")
        require(read_digest(fd,chunk)==(size,digest),"sealed digest")
        return fd,seals
    except Exception:
        os.close(fd);raise
def packet():
    data=b"synthetic model snapshot";digest=hashlib.sha256(data).hexdigest();n=len(data);rows=[]
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"source";p.write_bytes(data)
        with p.open("rb") as source:fd,seals=snapshot(source,n,digest,64,8)
        try:
            p.write_bytes(b"x"*n)
            require(read_digest(fd,8)==(n,digest),"source changed snapshot")
            rows.append({"mode":"source changed after snapshot","original_sealed_digest_preserved":True})
            dup=os.dup(fd)
            try:
                for label,fn in (
                    ("direct write",lambda:os.pwrite(fd,b"x",0)),
                    ("duplicate descriptor write",lambda:os.pwrite(dup,b"x",0)),
                    ("shrink",lambda:os.ftruncate(fd,n-1)),
                    ("grow",lambda:os.ftruncate(fd,n+1)),
                    ("shared writable mmap",lambda:mmap.mmap(fd,n,flags=mmap.MAP_SHARED,prot=mmap.PROT_WRITE)),
                    ("modify seals",lambda:fcntl.fcntl(fd,fcntl.F_ADD_SEALS,fcntl.F_SEAL_WRITE))):
                    try:fn()
                    except OSError as e:
                        require(e.errno in (errno.EPERM,errno.EACCES),"unexpected denial");rows.append({"mode":label,"denied":True,"errno":e.errno})
                    else:raise AssertionError(label+" allowed")
            finally:os.close(dup)
            require(read_digest(fd,8)==(n,digest),"sealed data changed")
        finally:os.close(fd)
    for label,source,size,expected in (("wrong digest",io.BytesIO(data),n,"0"*64),
                       ("truncated",io.BytesIO(data[:-1]),n,digest),("oversize",io.BytesIO(data+b"x"),n,digest)):
        try:snapshot(source,size,expected,64,8)
        except ValueError:rows.append({"mode":label,"denied":True})
        else:raise AssertionError(label+" accepted")
    fd=os.memfd_create("synthetic-existing-map",os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
    try:
        os.ftruncate(fd,n);mapping=mmap.mmap(fd,n,flags=mmap.MAP_SHARED,prot=mmap.PROT_WRITE)
        try:
            try:fcntl.fcntl(fd,fcntl.F_ADD_SEALS,fcntl.F_SEAL_WRITE)
            except OSError as e:
                require(e.errno==errno.EBUSY,"unexpected existing map response")
                rows.append({"mode":"existing writable mapping prevents write seal","denied":True,"errno":e.errno})
            else:raise AssertionError("seal accepted with writable map")
        finally:mapping.close()
    finally:os.close(fd)
    return {"evidence_class":"HOST_LINUX_SEALED_VOLATILE_SNAPSHOT_ONLY","kernel":platform.release(),"snapshot_synthetic_bytes":n,
        "seal_mask":seals,"rows":rows,"real_model_bytes":0,"physical_devices":0,"native_runtime_fd_support":False,
        "ram_backed_snapshot":True,"measured_peak_ram":None,"persistent_storage_claim":False,"mobile_deployment_choice":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
