#!/usr/bin/env python3
"""Actual cross-process SCM_RIGHTS receiver holds fd after sender closes socket."""
import array,json,os,socket,subprocess,tempfile,sys
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-atomic-staging-reservation-v1"))
from reserve import prepare,reserve,release
CHILD="""import array,os,socket,sys,hashlib
s=socket.socket(fileno=int(sys.argv[1]));msg,anc,flags,addr=s.recvmsg(1,socket.CMSG_SPACE(array.array('i').itemsize))
fds=array.array('i')
for l,k,p in anc:
    if l==socket.SOL_SOCKET and k==socket.SCM_RIGHTS:fds.frombytes(p[:len(p)-(len(p)%fds.itemsize)])
assert len(fds)==1
fd=fds[0];s.close();os.lseek(fd,0,0);data=os.read(fd,65536)
print(hashlib.sha256(data).hexdigest(),flush=True)
sys.stdin.readline();os.lseek(fd,0,0);print(len(os.read(fd,65536)),flush=True)
os.close(fd);print('closed',flush=True)
"""
def packet():
    import hashlib
    rows=[]
    for mode in ("unsafe-sender-close","known-receiver-close"):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);db=p/"leases";prepare(db);data=b"synthetic-receiver"*1024
            try:fd=os.open(p,os.O_TMPFILE|os.O_RDWR,0o600)
            except (AttributeError,OSError) as e:rows.append(dict(mode=mode,supported=False,error=type(e).__name__));continue
            assert reserve(db,"stage",len(data),2048,2048+len(data),len(data))=="reserved"
            os.write(fd,data);os.fsync(fd);sender,receiver=socket.socketpair()
            child=subprocess.Popen([sys.executable,"-c",CHILD,str(receiver.fileno())],pass_fds=(receiver.fileno(),),stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
            receiver.close()
            try:
                sender.sendmsg([b"x"],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array("i",[fd]))]);os.close(fd);sender.close()
                assert child.stdout.readline().strip()==hashlib.sha256(data).hexdigest()
                if mode=="unsafe-sender-close":assert release(db,"stage")==1 and reserve(db,"next",len(data),2048,2048+len(data),len(data))=="reserved"
                else:assert reserve(db,"next",len(data),2048,2048+len(data),len(data))=="blocked-aggregate"
                child.stdin.write("read\n");child.stdin.flush();assert int(child.stdout.readline())==len(data) and child.stdout.readline().strip()=="closed"
                assert child.wait(timeout=10)==0
                if mode=="known-receiver-close":assert release(db,"stage")==1 and reserve(db,"next",len(data),2048,2048+len(data),len(data))=="reserved"
                rows.append(dict(mode=mode,supported=True,sender_file_and_socket_closed=True,receiver_read_bytes=len(data),unsafe_release_before_receiver_close=mode=="unsafe-sender-close",known_receiver_close=True))
            finally:
                sender.close()
                if child.poll() is None:child.kill();child.wait()
    return dict(evidence_class="ACTUAL_HOST_RECEIVER_FD_LEASE",rows=rows,unknown_reference_absence_proven=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
