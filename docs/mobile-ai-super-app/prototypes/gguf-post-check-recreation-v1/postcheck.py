#!/usr/bin/env python3
"""Actual post-recheck recreation before SQLite lease release; advisory lock is not security."""
import fcntl,json,os,sqlite3,subprocess,sys,tempfile
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/"gguf-atomic-staging-reservation-v1"))
from reserve import prepare,reserve,release
CHILD="""import fcntl,sys
from pathlib import Path
r=Path(sys.argv[1]);mode=sys.argv[2]
if mode=='cooperative':
    with (r/'guard.lock').open('a+b') as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:print('blocked');raise SystemExit(0)
        (r/'stage').write_bytes(b'new')
else:(r/'stage').write_bytes(b'new')
print('recreated')
"""
def packet():
    rows=[]
    for mode in ("cooperative","outsider-unguarded-release","outsider-retain"):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);stage=r/"stage";stage.write_bytes(b"old");db=r/"leases";prepare(db)
            assert reserve(db,"stage",1024,2048,3072,1024)=="reserved"
            with (r/"guard.lock").open("a+b") as f:
                fcntl.flock(f,fcntl.LOCK_EX);stage.unlink()
                fd=os.open(r,os.O_RDONLY|os.O_DIRECTORY)
                try:os.fsync(fd)
                finally:os.close(fd)
                assert not stage.exists() # last observed recheck
                child=subprocess.run([sys.executable,"-c",CHILD,d,"cooperative" if mode=="cooperative" else "outsider"],capture_output=True,text=True,check=True,timeout=10).stdout.strip()
                # Unsafe comparator intentionally commits on stale absence; guarded branch recognizes no namespace protection.
                if mode!="outsider-retain":assert release(db,"stage")==1
                with sqlite3.connect(db) as c:active=c.execute("SELECT COUNT(*) FROM leases").fetchone()[0]
                retry=reserve(db,"next",1024,2048,3072,1024)
                if mode=="cooperative":assert child=="blocked" and not stage.exists() and retry=="reserved"
                elif mode=="outsider-unguarded-release":assert child=="recreated" and stage.exists() and active==0 and retry=="reserved"
                else:assert child=="recreated" and stage.exists() and active==1 and retry=="blocked-aggregate"
                rows.append(dict(mode=mode,last_recheck_absent=True,child=child,path_present_after=stage.exists(),lease_retained=bool(active),retry=retry,published=False))
    return dict(evidence_class="ACTUAL_HOST_POST_CHECK_RECREATION",rows=rows,protected_namespace=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
