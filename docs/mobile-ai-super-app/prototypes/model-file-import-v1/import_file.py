#!/usr/bin/env python3
"""Host bounded file import, no real model, no native filesystem guarantee."""
import hashlib,io,json,os,tempfile
from pathlib import Path
class Rejected(ValueError):pass
def import_file(source,directory,name,declared_size,expected_sha,max_bytes,chunk_size=65536,fault=False):
    if (type(name) is not str or not name or name in (".","..") or Path(name).name!=name or "/" in name or "\\" in name
            or type(max_bytes) is not int or type(declared_size) is not int or not 0<declared_size<=max_bytes
            or type(chunk_size) is not int or not 0<chunk_size<=max_bytes
            or type(expected_sha) is not str or len(expected_sha)!=64 or any(c not in "0123456789abcdef" for c in expected_sha)):
        raise Rejected("manifest/path bound")
    directory=Path(directory);dest=directory/name
    fd,temp=tempfile.mkstemp(prefix=".import-",dir=directory);temp=Path(temp)
    total=0;digest=hashlib.sha256()
    try:
        with os.fdopen(fd,"wb") as out:
            while True:
                piece=source.read(chunk_size)
                if type(piece) is not bytes or len(piece)>chunk_size:raise Rejected("stream chunk")
                if not piece:break
                total+=len(piece)
                if total>declared_size or total>max_bytes:raise Rejected("size overflow")
                digest.update(piece);out.write(piece)
            if total!=declared_size or digest.hexdigest()!=expected_sha:raise Rejected("size/digest")
            out.flush();os.fsync(out.fileno())
        if fault:raise OSError("injected before publication")
        # Same-directory hard link atomically creates absent name, never replaces
        # any pre-existing file/symlink; host platform support only.
        os.link(temp,dest,follow_symlinks=False)
        return {"name":name,"size_bytes":total,"sha256":digest.hexdigest()}
    except OSError as e:raise Rejected("stream/publication failure") from e
    finally:temp.unlink(missing_ok=True)
class Generated:
    def __init__(self,length,interrupt=False):
        self.remaining=length;self.max_request=0;self.calls=0;self.interrupt=interrupt
    def read(self,n):
        self.max_request=max(self.max_request,n);self.calls+=1
        if self.interrupt and self.calls>1:raise OSError("synthetic interruption")
        size=min(n,self.remaining);self.remaining-=size;return b"z"*size
def digest_generated(length,chunk):
    s=Generated(length);h=hashlib.sha256()
    while True:
        b=s.read(chunk)
        if not b:return h.hexdigest()
        h.update(b)
def file_digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(65536),b""):h.update(b)
    return h.hexdigest()
def packet():
    n=2*1024*1024+7;chunk=65536;expected=digest_generated(n,chunk);rows=[]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);s=Generated(n);r=import_file(s,d,"synthetic.gguf",n,expected,n,chunk)
        assert r["sha256"]==expected and (d/"synthetic.gguf").stat().st_size==n and file_digest(d/"synthetic.gguf")==expected
        assert s.max_request==chunk and not list(d.glob(".import-*"))
        rows.append({"mode":"generated synthetic file","published":True,"bytes":n,"max_source_read_request":s.max_request})
        positives={"synthetic.gguf":expected}
        # Pre-existing symlink must not be followed or replaced.
        (d/"link.gguf").symlink_to("synthetic.gguf")
        for label,source,name,size,digest,limit,fault in (
            ("truncated",Generated(n-1),"bad1",n,expected,n,False),
            ("oversize",Generated(n+1),"bad2",n,expected,n,False),
            ("wrong digest",Generated(n),"bad3",n,"0"*64,n,False),
            ("interruption",Generated(n,True),"bad4",n,expected,n,False),
            ("before publish fault",Generated(n),"bad5",n,expected,n,True),
            ("existing destination",Generated(n),"synthetic.gguf",n,expected,n,False),
            ("existing symlink",Generated(n),"link.gguf",n,expected,n,False),
            ("path traversal",Generated(n),"../bad6",n,expected,n,False),
            ("size limit",Generated(n),"bad7",n,expected,n-1,False),
            ("nonbytes",io.StringIO("x"),"bad8",n,expected,n,False)):
            try:import_file(source,d,name,size,digest,limit,chunk,fault)
            except Rejected:rows.append({"mode":label,"published":False})
            else:raise AssertionError(label)
            assert set(p.name for p in d.iterdir())=={"synthetic.gguf","link.gguf"}
            assert file_digest(d/"synthetic.gguf")==positives["synthetic.gguf"] and (d/"link.gguf").is_symlink()
    return {"evidence_class":"HOST_SYNTHETIC_BOUNDED_FILE_IMPORT_ONLY","rows":rows,
        "real_model_bytes":0,"physical_devices":0,"measured_peak_ram":None,"native_filesystem_claim":False,
        "crash_durability_claim":False,"directory_fsync":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
