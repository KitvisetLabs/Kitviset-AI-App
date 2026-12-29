#!/usr/bin/env python3
"""Actual Unix socket queued descriptor survives closure of all known file handles."""
import array,json,os,socket,tempfile,sys
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-atomic-staging-reservation-v1"))
from reserve import prepare,reserve,release
def packet():
    rows=[]
    for mode in ("unsafe-known-close","conservative-queue-hold"):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);db=p/"leases";prepare(db);data=b"synthetic"*1024
            try:fd=os.open(p,os.O_TMPFILE|os.O_RDWR,0o600)
            except (AttributeError,OSError) as e:rows.append(dict(mode=mode,supported=False,error=type(e).__name__));continue
            assert reserve(db,"stage",len(data),2048,2048+len(data),len(data))=="reserved"
            os.write(fd,data);os.fsync(fd)
            a,b=socket.socketpair()
            try:
                a.sendmsg([b"x"],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array("i",[fd]))]);os.close(fd)
                if mode=="unsafe-known-close":assert release(db,"stage")==1 and reserve(db,"next",len(data),2048,2048+len(data),len(data))=="reserved"
                else:assert reserve(db,"next",len(data),2048,2048+len(data),len(data))=="blocked-aggregate"
                msg,anc,flags,addr=b.recvmsg(1,socket.CMSG_SPACE(array.array("i").itemsize))
                assert msg==b"x";fds=array.array("i")
                for level,kind,payload in anc:
                    if level==socket.SOL_SOCKET and kind==socket.SCM_RIGHTS:fds.frombytes(payload[:len(payload)-(len(payload)%fds.itemsize)])
                assert len(fds)==1
                received=fds[0]
                try:os.lseek(received,0,0);assert os.read(received,len(data))==data and os.fstat(received).st_nlink==0
                finally:os.close(received)
                if mode=="conservative-queue-hold":assert release(db,"stage")==1 and reserve(db,"next",len(data),2048,2048+len(data),len(data))=="reserved"
                rows.append(dict(mode=mode,supported=True,all_known_file_handles_closed_before_receive=True,actual_queued_read_bytes=len(data),unsafe_release_while_queued=mode=="unsafe-known-close",retry_reserved=True))
            finally:a.close();b.close()
    return dict(evidence_class="ACTUAL_HOST_QUEUED_FD_LEASE",rows=rows,unknown_reference_absence_proven=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
