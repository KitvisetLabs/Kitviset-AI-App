#!/usr/bin/env python3
"""Actual descendant retains inherited anonymous file after direct child exits."""
import json,os,subprocess,sys,tempfile,time,hashlib
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-atomic-staging-reservation-v1"))
from reserve import prepare,reserve,release
GRAND="""import os,sys,time,hashlib
from pathlib import Path
p=Path(sys.argv[1]);fd=int(sys.argv[2]);os.lseek(fd,0,0);raw=os.read(fd,65536)
(p/'ready').write_text(hashlib.sha256(raw).hexdigest())
for _ in range(200):
    if (p/'finish').exists():break
    time.sleep(.05)
os.lseek(fd,0,0);data=os.read(fd,65536);os.close(fd)
(p/'done').write_text(str(len(data)))
"""
CHILD="""import subprocess,sys
subprocess.Popen([sys.executable,'-c',sys.argv[3],sys.argv[1],sys.argv[2]],pass_fds=(int(sys.argv[2]),),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
"""
def wait_file(p):
    for _ in range(200):
        if p.exists():
            value=p.read_text()
            if value:return value
        time.sleep(.05)
    raise AssertionError("timeout")
def packet():
    rows=[]
    for mode in ("unsafe-direct-exit","known-descendant-close"):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);db=p/"leases";prepare(db);data=b"synthetic"*1024
            try:fd=os.open(p,os.O_TMPFILE|os.O_RDWR,0o600)
            except (AttributeError,OSError) as e:rows.append(dict(mode=mode,supported=False,error=type(e).__name__));continue
            assert reserve(db,"stage",len(data),2048,2048+len(data),len(data))=="reserved"
            os.write(fd,data);os.fsync(fd)
            subprocess.run([sys.executable,"-c",CHILD,d,str(fd),GRAND],pass_fds=(fd,),check=True,timeout=5);os.close(fd)
            assert wait_file(p/"ready")==hashlib.sha256(data).hexdigest()
            if mode=="unsafe-direct-exit":assert release(db,"stage")==1 and reserve(db,"next",len(data),2048,2048+len(data),len(data))=="reserved"
            else:assert reserve(db,"next",len(data),2048,2048+len(data),len(data))=="blocked-aggregate"
            (p/"finish").touch();assert int(wait_file(p/"done"))==len(data)
            if mode=="known-descendant-close":assert release(db,"stage")==1 and reserve(db,"next",len(data),2048,2048+len(data),len(data))=="reserved"
            rows.append(dict(mode=mode,supported=True,direct_child_exit_observed=True,descendant_read_after_direct_exit=len(data),unsafe_release_before_descendant_close=mode=="unsafe-direct-exit",known_descendant_close_observed=True))
    return dict(evidence_class="ACTUAL_HOST_DESCENDANT_FD_LIFETIME",rows=rows,unknown_reference_absence_proven=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
