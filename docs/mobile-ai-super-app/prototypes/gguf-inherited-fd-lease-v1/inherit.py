#!/usr/bin/env python3
"""Actual inherited anonymous descriptor remains live after parent closes."""
import json,os,subprocess,sys,tempfile,sqlite3
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-atomic-staging-reservation-v1"))
from reserve import prepare,reserve,release
CHILD="""import sys,os,hashlib
fd=int(sys.argv[1]);os.lseek(fd,0,0);data=os.read(fd,65536)
print(hashlib.sha256(data).hexdigest(),flush=True)
sys.stdin.readline()
os.lseek(fd,0,0);print(len(os.read(fd,65536)),flush=True)
"""
def packet():
    import hashlib
    rows=[]
    for mode in ("unsafe-parent-close","known-child-exit"):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);db=p/"leases";prepare(db);data=b"synthetic-data"*1024
            try:fd=os.open(p,os.O_TMPFILE|os.O_RDWR,0o600)
            except (AttributeError,OSError) as e:rows.append(dict(mode=mode,supported=False,error=type(e).__name__));continue
            assert reserve(db,"stage",len(data),2048,2048+len(data),len(data))=="reserved"
            os.write(fd,data);os.fsync(fd)
            child=subprocess.Popen([sys.executable,"-c",CHILD,str(fd)],pass_fds=(fd,),stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
            os.close(fd)
            try:
                assert child.stdout.readline().strip()==hashlib.sha256(data).hexdigest()
                if mode=="unsafe-parent-close":assert release(db,"stage")==1 and reserve(db,"next",len(data),2048,2048+len(data),len(data))=="reserved"
                else:assert reserve(db,"next",len(data),2048,2048+len(data),len(data))=="blocked-aggregate"
                child.stdin.write("read\n");child.stdin.flush();assert int(child.stdout.readline())==len(data)
                assert child.wait(timeout=10)==0
                if mode=="known-child-exit":assert release(db,"stage")==1 and reserve(db,"next",len(data),2048,2048+len(data),len(data))=="reserved"
                rows.append(dict(mode=mode,supported=True,child_read_after_parent_close=len(data),unsafe_release_before_exit=mode=="unsafe-parent-close",known_exit_observed=True,retry_reserved=True))
            finally:
                if child.poll() is None:child.kill();child.wait()
    return dict(evidence_class="ACTUAL_HOST_INHERITED_FD_LEASE",rows=rows,unknown_descriptor_absence_proven=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
