#!/usr/bin/env python3
"""Actual known race between child inode check and unlink under dirfd."""
import json,os,sqlite3,subprocess,sys,tempfile
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-atomic-staging-reservation-v1"))
from reserve import prepare,reserve,release
CHILD="""from pathlib import Path
import sys
p=Path(sys.argv[1]);(p/'stage').rename(p/'old-owned');(p/'stage').write_bytes(b'unowned')
"""
def packet():
    rows=[]
    for mode in ("unsafe-check-unlink","fail-closed-no-authority"):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);stage=p/"stage";stage.write_bytes(b"owned");db=p/"leases";prepare(db)
            assert reserve(db,"stage",1024,2048,3072,1024)=="reserved"
            fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
            try:
                original=os.stat("stage",dir_fd=fd,follow_symlinks=False)
                verified=os.stat("stage",dir_fd=fd,follow_symlinks=False)
                assert (original.st_dev,original.st_ino)==(verified.st_dev,verified.st_ino)
                subprocess.run([sys.executable,"-c",CHILD,d],check=True,timeout=10)
                if mode=="unsafe-check-unlink":
                    os.unlink("stage",dir_fd=fd);os.fsync(fd);assert release(db,"stage")==1
                with sqlite3.connect(db) as c:active=c.execute("SELECT COUNT(*) FROM leases").fetchone()[0]
                retry=reserve(db,"next",1024,2048,3072,1024)
                assert (p/"old-owned").read_bytes()==b"owned"
                if mode=="unsafe-check-unlink":assert not stage.exists() and active==0 and retry=="reserved"
                else:assert stage.read_bytes()==b"unowned" and active==1 and retry=="blocked-aggregate"
                rows.append(dict(mode=mode,first_child_identity_match=True,owned_original_remains=True,replacement_preserved=stage.exists(),lease_retained=bool(active),retry=retry,published=False))
            finally:os.close(fd)
    return dict(evidence_class="ACTUAL_HOST_CHILD_CHECK_UNLINK_RACE",rows=rows,protected_namespace=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
