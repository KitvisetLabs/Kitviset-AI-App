#!/usr/bin/env python3
"""Host descriptor identity control, exposes remaining same-inode mutation flaw."""
import hashlib,importlib.util,io,json,os,stat,tempfile
from pathlib import Path
def load_catalog():
    p=Path(__file__).resolve().parents[1]/"model-file-catalog-v1/catalog.py"
    s=importlib.util.spec_from_file_location("catalog",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def require(ok,msg):
    if not ok:raise ValueError(msg)
class VerifiedHandle:
    def __init__(self,path,size,digest):
        require(hasattr(os,"O_NOFOLLOW"),"no symlink-safe host open flag")
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW);self.file=os.fdopen(fd,"rb");self.size=size;self.digest=digest
        try:require(self.verify_after(),"descriptor verification")
        except Exception:self.file.close();raise
    def verify_after(self):
        st=os.fstat(self.file.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size!=self.size:return False
        self.file.seek(0);h=hashlib.sha256()
        for b in iter(lambda:self.file.read(65536),b""):h.update(b)
        self.file.seek(0)
        return h.hexdigest()==self.digest
    def close(self):self.file.close()
def open_revision(catalog,ident,revision):
    row=catalog.db.execute("SELECT artifact.digest,size FROM model JOIN artifact USING(digest) WHERE id=? AND revision=?",(ident,revision)).fetchone()
    require(row is not None,"unknown revision");digest,size=row
    return VerifiedHandle(catalog.files/catalog.name(digest),size,digest)
def packet():
    cat=load_catalog();data=b"synthetic artifact";bad=b"x"*len(data);digest=hashlib.sha256(data).hexdigest();results=[]
    with tempfile.TemporaryDirectory() as td:
        st=cat.Catalog(td);manifest={"id":"fixture","revision":"r1","digest":digest,"size":len(data),"publisher":"synthetic","license":None}
        st.install(manifest,io.BytesIO(data));p=st.files/st.name(digest);replacement=Path(td)/"replacement"
        def swap(value):replacement.write_bytes(value);os.replace(replacement,p)
        name=st.acquire("fixture-app","fixture","r1");swap(bad)
        require((st.files/name).read_bytes()==bad,"prior reopen baseline")
        results.append({"mode":"prior name reopened after replacement","prior_check_passed":True,"read_tampered":True})
        swap(data);h=open_revision(st,"fixture","r1");require(h.file.read()==data,"normal handle")
        results.append({"mode":"normal descriptor","verified":True});h.close()
        h=open_revision(st,"fixture","r1");swap(bad)
        require(h.file.read()==data and h.verify_after(),"same descriptor replacement isolation")
        results.append({"mode":"path replacement after verified open","read_original":True,"postcheck":True});h.close()
        try:open_revision(st,"fixture","r1")
        except ValueError:results.append({"mode":"new open of replaced path","denied":True})
        else:raise AssertionError("replacement accepted")
        swap(data);h=open_revision(st,"fixture","r1");p.write_bytes(bad)
        require(h.file.read()==bad and not h.verify_after(),"same inode mutation")
        results.append({"mode":"in-place mutation","read_tampered":True,"postcheck":False});h.close()
        swap(data);h=open_revision(st,"fixture","r1");p.write_bytes(bad)
        require(h.file.read()==bad,"transient bad read");p.write_bytes(data)
        require(h.verify_after(),"restored bytes postcheck")
        results.append({"mode":"transient mutation then restore","read_tampered":True,"postcheck":True});h.close()
        p.unlink();replacement.write_bytes(data);p.symlink_to(replacement)
        try:open_revision(st,"fixture","r1")
        except OSError:results.append({"mode":"symlink to valid bytes","denied":True})
        else:raise AssertionError("symlink accepted")
        st.close()
    return {"evidence_class":"HOST_DESCRIPTOR_PATH_AND_INODE_MUTATION_CONTROLS","rows":results,
        "real_model_bytes":0,"physical_devices":0,"native_runtime_fd_support":False,
        "same_inode_mutation_eliminated":False,"postcheck_proves_safe_read":False,"actual_model_outputs":0}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
