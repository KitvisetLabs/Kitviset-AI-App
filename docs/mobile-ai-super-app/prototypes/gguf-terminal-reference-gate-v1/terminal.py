#!/usr/bin/env python3
"""Actual terminal work receipt independent of mapped and queued file refs."""
import array,hashlib,json,mmap,os,socket,tempfile,sys
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-atomic-staging-reservation-v1"))
from reserve import prepare,reserve,release
def packet():
    rows=[]
    for mode in ("unsafe-terminal-only","tracked-refs-complete","unknown-ref-scope"):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);db=p/"leases";prepare(db);data=b"synthetic-terminal"*1024
            try:fd=os.open(p,os.O_TMPFILE|os.O_RDWR,0o600)
            except (AttributeError,OSError) as e:rows.append(dict(mode=mode,supported=False,error=type(e).__name__));continue
            assert reserve(db,"stage",len(data),2048,2048+len(data),len(data))=="reserved"
            os.write(fd,data);os.fsync(fd);view=mmap.mmap(fd,len(data),access=mmap.ACCESS_READ);a,b=socket.socketpair()
            try:
                a.sendmsg([b"x"],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array("i",[fd]))]);os.close(fd)
                receipt={"task":"synthetic-validation","status":"complete","sha256":hashlib.sha256(data).hexdigest()}
                assert hashlib.sha256(view[:]).hexdigest()==receipt["sha256"]
                if mode=="unsafe-terminal-only":assert release(db,"stage")==1 and reserve(db,"next",len(data),2048,2048+len(data),len(data))=="reserved"
                else:assert reserve(db,"next",len(data),2048,2048+len(data),len(data))=="blocked-aggregate"
                view.close();view=None
                if mode!="unsafe-terminal-only":assert reserve(db,"next",len(data),2048,2048+len(data),len(data))=="blocked-aggregate"
                msg,anc,flags,addr=b.recvmsg(1,socket.CMSG_SPACE(array.array("i").itemsize));fds=array.array("i")
                for l,k,payload in anc:
                    if l==socket.SOL_SOCKET and k==socket.SCM_RIGHTS:fds.frombytes(payload[:len(payload)-(len(payload)%fds.itemsize)])
                assert msg==b"x" and len(fds)==1
                other=fds[0]
                try:os.lseek(other,0,0);assert hashlib.sha256(os.read(other,len(data))).hexdigest()==receipt["sha256"]
                finally:os.close(other)
                if mode=="tracked-refs-complete":assert release(db,"stage")==1 and reserve(db,"next",len(data),2048,2048+len(data),len(data))=="reserved"
                if mode=="unknown-ref-scope":assert reserve(db,"next",len(data),2048,2048+len(data),len(data))=="blocked-aggregate"
                rows.append(dict(mode=mode,supported=True,terminal_receipt=receipt,mapped_read_after_terminal=True,queued_read_after_map_close=len(data),lease_released=mode!="unknown-ref-scope",unsafe_release_before_refs_close=mode=="unsafe-terminal-only"))
            finally:
                if view is not None:view.close()
                a.close();b.close()
    return dict(evidence_class="ACTUAL_HOST_TERMINAL_REFERENCE_GATE",rows=rows,unknown_reference_absence_proven=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
