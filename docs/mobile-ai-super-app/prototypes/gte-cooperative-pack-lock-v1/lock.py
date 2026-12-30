#!/usr/bin/env python3
"""Toy cooperative lock serializes same-generation replace; bypass remains."""
import json,os,sys,time,tempfile,subprocess,fcntl
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-toy-pack-atomic-replace-v1"))
from replace import pack,setup,hashb,read_selected,durable_write
def worker(root,oldhex,kind,bypass=False):
    current=root/"current";lock=root/"lock";stage=root/("stage-"+str(os.getpid()));candidate=pack(setup(768,int(kind),"sparse",False));p=hashb(candidate)
    with lock.open("a+b") as handle:
        fcntl.flock(handle,fcntl.LOCK_EX)
        if hashb(current.read_bytes()).hex()!=oldhex:return {"kind":kind,"status":"stale"}
        if current.stat().st_size+len(candidate)>4000:return {"kind":kind,"status":"quota"}
        durable_write(stage,candidate);assert read_selected(stage.read_bytes(),p,0,"doc","sparse")
        if bypass:durable_write(current,pack(setup(768,96,"sparse",False)))
        os.replace(stage,current)
        fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
        return {"kind":kind,"status":"published","candidate_sha256":p.hex(),"bypass_injected":bypass}
def packet():
    old=pack(setup(768,32,"sparse",False));rows=[]
    for _ in range(3):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);durable_write(root/"current",old)
            ps=[subprocess.Popen([sys.executable,__file__,"--worker",tmp,hashb(old).hex(),str(k)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for k in (64,128)]
            results=[]
            for p in ps:
                out,err=p.communicate(timeout=15);assert p.returncode==0,err;results.append(json.loads(out))
            assert sorted(r["status"] for r in results)==["published","stale"]
            win=next(r for r in results if r["status"]=="published");assert hashb((root/"current").read_bytes()).hex()==win["candidate_sha256"]
            assert not list(root.glob("stage-*"))
            rows.append(dict(worker_results=results,final_matches_winner=True,stages_remaining=0))
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);durable_write(root/"current",old);bad=worker(root,hashb(old).hex(),"128",True)
        assert bad["status"]=="published" and hashb((root/"current").read_bytes()).hex()==bad["candidate_sha256"]
    return dict(evidence_class="ACTUAL_HOST_COOPERATIVE_PACK_LOCK",paired_process_rows=rows,noncooperative_bypass_overwritten=True,advisory_lock_only=True,no_crash_powerloss_or_protected_authority=True,native_devices=0,model_inference=0)
if __name__=="__main__":
    if len(sys.argv)>1:_,_,root,old,k=sys.argv;print(json.dumps(worker(Path(root),old,k)))
    else:print(json.dumps(packet(),indent=2))
