#!/usr/bin/env python3
"""Actual stage ownership cleanup before reservation release; host synthetic."""
import json,sqlite3,tempfile,os,hashlib,sys
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/"gguf-atomic-staging-reservation-v1"))
from reserve import prepare,reserve,release
sys.path.insert(0,str(root/"gguf-install-retained-quota-v1"))
from install import create,digest
def guarded_release(db,root,path,item,owned_identity,fault):
    # Failure/identity uncertainty retains lease, never blindly unlinks another file.
    try:
        st=path.lstat()
        if (st.st_dev,st.st_ino)!=owned_identity:return "retained-identity"
        if fault=="unlink":raise OSError("injected cleanup failure")
        path.unlink()
        if fault=="sync":raise OSError("injected durability uncertainty")
        fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
    except OSError:return "retained-uncertain"
    assert not path.exists() and release(db,item)==1
    return "released"
def packet():
    rows=[]
    for fault in ("none","unlink","sync","replace","short"):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);old=root/"old";src=root/"source";stage=root/"stage";db=root/"lease.sqlite"
            create(old,524288);create(src,1048576);prepare(db)
            retained=old.stat().st_size+src.stat().st_size;size=src.stat().st_size;cap=retained+size
            hashes=[digest(old),digest(src)]
            status=reserve(db,"stage",size,retained,cap-(fault=="short"),size)
            if fault=="short":
                assert status=="blocked-aggregate" and not stage.exists();rows.append(dict(fault=fault,status=status,copied=0,lease_retained=False));continue
            assert status=="reserved"
            with src.open("rb") as a,stage.open("xb") as b:
                for chunk in iter(lambda:a.read(65536),b""):b.write(chunk)
                b.flush();os.fsync(b.fileno())
            assert digest(stage)==hashes[1]
            st=stage.lstat();ident=(st.st_dev,st.st_ino)
            if fault=="replace":
                stage.rename(root/"owned-original");stage.write_bytes(b"unowned")
            status=guarded_release(db,root,stage,"stage",ident,fault)
            with sqlite3.connect(db) as c:active=c.execute("SELECT COUNT(*) FROM leases").fetchone()[0]
            assert active==(fault!="none") and hashes==[digest(old),digest(src)]
            retry=reserve(db,"other",size,retained,cap,size)
            assert retry==("reserved" if fault=="none" else "blocked-aggregate")
            if fault=="replace":assert stage.read_bytes()==b"unowned"
            rows.append(dict(fault=fault,status=status,retained_logical=retained,required_logical=cap,copied=size,lease_retained=bool(active),retry=retry,stage_visible=stage.exists(),published=False))
    return dict(evidence_class="ACTUAL_HOST_STAGING_RELEASE_GUARD",rows=rows,native_devices=0,actual_qwen_bytes=0,physical_capacity_authoritative=False)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
