#!/usr/bin/env python3
"""Actual anonymous file descriptor duplicate lifetime and lease boundary."""
import json,os,sqlite3,tempfile,sys
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-atomic-staging-reservation-v1"))
from reserve import prepare,reserve,release
def packet():
    rows=[]
    for mode in ("close-one-unsafe","close-both-known"):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);db=p/"leases";prepare(db);data=b"synthetic"*1024
            try:fd=os.open(p,os.O_TMPFILE|os.O_RDWR,0o600)
            except (AttributeError,OSError) as e:rows.append(dict(mode=mode,supported=False,error=type(e).__name__,lease_released=False));continue
            assert reserve(db,"stage",len(data),2048,2048+len(data),len(data))=="reserved"
            os.write(fd,data);os.fsync(fd);other=os.dup(fd);os.close(fd)
            try:
                os.lseek(other,0,0);assert os.read(other,len(data))==data and os.fstat(other).st_nlink==0
                if mode=="close-one-unsafe":
                    assert release(db,"stage")==1
                    retry=reserve(db,"next",len(data),2048,2048+len(data),len(data))
                    assert retry=="reserved"
                    rows.append(dict(mode=mode,supported=True,duplicate_still_readable=True,lease_released=True,retry=retry,unsafe_live_descriptor=True))
                else:
                    assert reserve(db,"next",len(data),2048,2048+len(data),len(data))=="blocked-aggregate"
                    os.close(other);other=None
                    assert release(db,"stage")==1
                    retry=reserve(db,"next",len(data),2048,2048+len(data),len(data));assert retry=="reserved"
                    rows.append(dict(mode=mode,supported=True,duplicate_still_readable=True,lease_released=True,retry=retry,unsafe_live_descriptor=False))
            finally:
                if other is not None:os.close(other)
    return dict(evidence_class="ACTUAL_HOST_ANONYMOUS_FD_LIFETIME",rows=rows,protected_namespace=False,known_descriptors_only=True,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
