#!/usr/bin/env python3
"""Linux host disk-backed fs-verity capability probe, never silently fallback."""
import errno,fcntl,hashlib,json,os,platform,struct,tempfile
from pathlib import Path
def require(ok,msg):
    if not ok:raise ValueError(msg)
def ioctl_code(direction,nr,size):
    return (direction<<30)|(size<<16)|(ord("f")<<8)|nr
def read_digest(fd):
    os.lseek(fd,0,os.SEEK_SET);h=hashlib.sha256()
    for b in iter(lambda:os.read(fd,65536),b""):h.update(b)
    os.lseek(fd,0,os.SEEK_SET);return h.hexdigest()
def filesystem_type(path):
    best=("",None)
    try:
        for line in Path("/proc/self/mountinfo").read_text().splitlines():
            left,right=line.split(" - ",1);mount=left.split()[4].replace("\\040"," ")
            p=str(path.resolve())
            if (p==mount or p.startswith(mount.rstrip("/")+"/")) and len(mount)>=len(best[0]):best=(mount,right.split()[0])
    except (OSError,ValueError,IndexError):pass
    return best[1]
def admission(enabled,measured,raw_ok,write_denied):
    return all(v is True for v in (enabled,measured,raw_ok,write_denied))
def packet():
    result={"evidence_class":"HOST_DISK_FS_VERITY_CAPABILITY_PROBE_ONLY","kernel":platform.release(),
            "machine":platform.machine(),"real_model_bytes":0,"physical_devices":0,"native_support_claim":False,
            "automatic_mutable_fallback":False,"snapshot_published_for_model_use":False,"actual_model_outputs":0}
    if platform.system()!="Linux" or platform.machine()!="x86_64":
        result.update(status="blocked-unsupported-abi",disk_candidate_admitted=False)
        return result
    enable_arg=struct.pack("=IIIIQIIQ11Q",1,1,4096,0,0,0,0,0,*([0]*11))
    require(len(enable_arg)==128,"enable ABI")
    enable=ioctl_code(1,133,len(enable_arg));measure=ioctl_code(3,134,4)
    require(enable==0x40806685 and measure==0xc0046686,"ioctl ABI")
    data=b"synthetic disk verity fixture";expected=hashlib.sha256(data).hexdigest()
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);p=root/"synthetic";p.write_bytes(data);result["filesystem_type"]=filesystem_type(root)
        fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
        try:
            require(read_digest(fd)==expected,"preflight raw hash")
            try:fcntl.ioctl(fd,enable,enable_arg)
            except OSError as e:
                known={errno.ENOTTY,errno.EOPNOTSUPP,errno.EPERM,errno.EACCES,errno.EINVAL,errno.ENOSYS,errno.EROFS,errno.ENOPKG}
                require(e.errno in known,"unexpected enable error")
                require(read_digest(fd)==expected,"failed enable changed fixture")
                result.update(status="blocked-host-capability-or-policy",enable_errno=e.errno,
                    enable_errno_name=errno.errorcode.get(e.errno),measure_digest=None,write_denied=None,
                    raw_hash_unchanged=True,disk_candidate_admitted=admission(False,None,True,None))
            else:
                buf=bytearray(struct.pack("=HH",0,32)+b"\0"*32);fcntl.ioctl(fd,measure,buf,True)
                alg,size=struct.unpack_from("=HH",buf);require(alg==1 and size==32,"verity digest format")
                verity=bytes(buf[4:4+size]).hex();raw=read_digest(fd)
                require(raw==expected and verity!=expected,"distinct verity identity")
                try:wfd=os.open(p,os.O_WRONLY)
                except OSError as e:
                    require(e.errno in (errno.EPERM,errno.EACCES),"unexpected write deny");denied=True
                else:os.close(wfd);denied=False
                require(denied,"verity file unexpectedly writable")
                # File name can still be replaced; held verified inode stays distinct.
                replacement=root/"replacement";replacement.write_bytes(b"x"*len(data));os.replace(replacement,p)
                original=read_digest(fd)==expected;different=hashlib.sha256(p.read_bytes()).hexdigest()!=expected
                require(original and different,"replacement identity")
                result.update(status="host-supported-synthetic-only",enable_errno=None,measure_digest=verity,
                    raw_hash_unchanged=original,write_denied=denied,path_replacement_distinct=different,
                    disk_candidate_admitted=admission(True,True,raw==expected,denied))
        finally:os.close(fd)
    require(not admission(True,None,True,True) and not admission(False,True,True,True),"fail closed controls")
    result["synthetic_negative_admission_controls"]=2
    return result
if __name__=="__main__":print(json.dumps(packet(),indent=2))
