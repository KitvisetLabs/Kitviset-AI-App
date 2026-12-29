#!/usr/bin/env python3
"""Actual cross-process pathname recreation during cleanup; cooperative lock boundary."""
import fcntl,json,os,subprocess,sys,tempfile
from pathlib import Path
CHILD="""import fcntl,sys
from pathlib import Path
root=Path(sys.argv[1]);mode=sys.argv[2]
if mode=='cooperative':
    with (root/'guard.lock').open('a+b') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:print('blocked-lock');raise SystemExit(0)
        (root/'stage').write_bytes(b'new')
else:(root/'stage').write_bytes(b'new')
print('recreated')
"""
def packet():
    rows=[]
    for mode in ("cooperative","outsider","unguarded"):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);stage=root/"stage";stage.write_bytes(b"old")
            with (root/"guard.lock").open("a+b") as lock:
                if mode!="unguarded":fcntl.flock(lock,fcntl.LOCK_EX)
                stage.unlink();assert not stage.exists()
                result=subprocess.run([sys.executable,"-c",CHILD,d,"cooperative" if mode=="cooperative" else "outsider"],capture_output=True,text=True,check=True,timeout=10).stdout.strip()
                fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
                try:os.fsync(fd)
                finally:os.close(fd)
                # Recheck after observed recreation. Does not prove absence stays stable.
                final_absent=not stage.exists()
                if mode=="cooperative":assert result=="blocked-lock" and final_absent
                else:assert result=="recreated" and not final_absent and stage.read_bytes()==b"new"
                rows.append(dict(mode=mode,first_absence=True,child_result=result,final_absence=final_absent,release_candidate=final_absent,unsafe_absence_only_would_release=True,published=False))
    return dict(evidence_class="ACTUAL_HOST_CROSS_PROCESS_CLEANUP_RECREATION",rows=rows,advisory_lock_only=True,protected_namespace=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
