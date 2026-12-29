#!/usr/bin/env python3
"""Actual aggregate same-partition staged candidates; no per-item quota double-use."""
import hashlib,json,os,sys,tempfile
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-install-retained-quota-v1"))
from install import create,digest,stats
def batch(root,old,sources,cap,permit):
    retained=old.stat().st_size+sum(p.stat().st_size for p in sources);required=retained+sum(p.stat().st_size for p in sources)
    if type(cap) is not int or cap<required:return "blocked-aggregate-quota",0,required,[]
    copied=0;stages=[]
    try:
        for i,src in enumerate(sources):
            path=root/f"pending-{i}";h=hashlib.sha256()
            with src.open("rb") as a,path.open("xb") as b:
                for block in iter(lambda:a.read(65536),b""):b.write(block);h.update(block);copied+=len(block)
                b.flush();os.fsync(b.fileno())
            assert digest(path)==h.hexdigest();stages.append(path)
        observed=[stats(x) for x in stages]
        return ("staged-complete-fixture" if permit else "blocked-final-permit"),copied,required,observed
    finally:
        for p in stages:p.unlink()
def packet():
    rows=[]
    for case,want in [("exact-aggregate","staged-complete-fixture"),("one-stage-only","blocked-aggregate-quota"),("unknown","blocked-aggregate-quota"),("late-revoked","blocked-final-permit")]:
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);old=root/"old";a=root/"a";b=root/"b";create(old,1024*1024);create(a,2*1024*1024);create(b,3*1024*1024)
            assert len({p.stat().st_dev for p in (old,a,b)})==1
            hashes=[digest(p) for p in (old,a,b)];retained=sum(p.stat().st_size for p in (old,a,b));cap=retained+a.stat().st_size+b.stat().st_size
            if case=="one-stage-only":cap=retained+max(a.stat().st_size,b.stat().st_size)
            if case=="unknown":cap=None
            status,copied,required,staged=batch(root,old,[a,b],cap,case!="late-revoked")
            assert status==want and hashes==[digest(p) for p in (old,a,b)] and not list(root.glob("pending-*"))
            rows.append({"case":case,"status":status,"retained_before_logical":retained,"required_aggregate_logical":required,
                         "copied_bytes":copied,"staged_reported":staged,"published":False})
    return {"evidence_class":"ACTUAL_HOST_GGUF_AGGREGATE_STAGING_QUOTA","rows":rows,
            "same_filesystem_fixture":True,"actual_native_capacity":None,"actual_qwen_bytes":0,"native_devices":0}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
