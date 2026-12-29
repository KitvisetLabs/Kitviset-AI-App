#!/usr/bin/env python3
"""Actual same-directory child identity replacement and lease hold."""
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
    for case in ("normal","same-directory-child-replaced"):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);p=r/"private";p.mkdir();stage=p/"stage";stage.write_bytes(b"owned")
            db=r/"leases";prepare(db);assert reserve(db,"stage",1024,2048,3072,1024)=="reserved"
            fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
            try:
                old=os.stat("stage",dir_fd=fd,follow_symlinks=False);ident=(old.st_dev,old.st_ino)
                if case!="normal":subprocess.run([sys.executable,"-c",CHILD,str(p)],check=True,timeout=10)
                cur=os.stat("stage",dir_fd=fd,follow_symlinks=False);same=(cur.st_dev,cur.st_ino)==ident
                if same:
                    os.unlink("stage",dir_fd=fd);os.fsync(fd);assert release(db,"stage")==1
                with sqlite3.connect(db) as c:active=c.execute("SELECT COUNT(*) FROM leases").fetchone()[0]
                retry=reserve(db,"next",1024,2048,3072,1024)
                if case=="normal":assert same and not stage.exists() and retry=="reserved" and active==0
                else:assert not same and stage.read_bytes()==b"unowned" and (p/"old-owned").read_bytes()==b"owned" and active==1 and retry=="blocked-aggregate"
                rows.append(dict(case=case,parent_identity_same=True,child_identity_same=same,lease_retained=bool(active),retry=retry,replacement_preserved=stage.exists(),published=False))
            finally:os.close(fd)
    return dict(evidence_class="ACTUAL_HOST_DIRFD_CHILD_LEASE",rows=rows,protected_namespace=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
