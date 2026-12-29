#!/usr/bin/env python3
"""Actual anonymous file mapping survives closing original descriptor."""
import json,mmap,os,tempfile,sys
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-atomic-staging-reservation-v1"))
from reserve import prepare,reserve,release
def packet():
    rows=[]
    for mode in ("unsafe-fd-close","known-map-close"):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);db=p/"leases";prepare(db);data=b"synthetic-map"*1024
            try:fd=os.open(p,os.O_TMPFILE|os.O_RDWR,0o600)
            except (AttributeError,OSError) as e:rows.append(dict(mode=mode,supported=False,error=type(e).__name__));continue
            assert reserve(db,"stage",len(data),2048,2048+len(data),len(data))=="reserved"
            os.write(fd,data);os.fsync(fd);view=mmap.mmap(fd,len(data),access=mmap.ACCESS_READ);os.close(fd)
            try:
                if mode=="unsafe-fd-close":assert release(db,"stage")==1 and reserve(db,"next",len(data),2048,2048+len(data),len(data))=="reserved"
                else:assert reserve(db,"next",len(data),2048,2048+len(data),len(data))=="blocked-aggregate"
                assert view[:]==data
                rows.append(dict(mode=mode,supported=True,actual_read_after_fd_close=len(data),unsafe_release_while_mapped=mode=="unsafe-fd-close"))
            finally:view.close()
            if mode=="known-map-close":assert release(db,"stage")==1 and reserve(db,"next",len(data),2048,2048+len(data),len(data))=="reserved"
    return dict(evidence_class="ACTUAL_HOST_MAPPED_FD_LEASE",rows=rows,unknown_reference_absence_proven=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
