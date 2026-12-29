#!/usr/bin/env python3
"""Actual same-filesystem source+old+staging retained logical quota."""
import hashlib,json,os,sys,tempfile
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-install-retained-quota-v1"))
from install import create,digest,stats
CHUNK=65536
def copy_install(root,old,source,quota,permit):
    required=old.stat().st_size+2*source.stat().st_size
    if type(quota) is not int or quota<required:return "blocked-same-partition-quota",0
    stage=root/"pending";target=root/"installed";count=0;sha=hashlib.sha256()
    try:
        with source.open("rb") as src,stage.open("xb") as dst:
            for b in iter(lambda:src.read(CHUNK),b""):dst.write(b);sha.update(b);count+=len(b)
            dst.flush();os.fsync(dst.fileno())
        assert digest(stage)==sha.hexdigest()
        if permit is not True:return "blocked-final-permit",count
        os.link(stage,target);stage.unlink();fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
        return "host-installed-fixture",count
    finally:
        if stage.exists():stage.unlink()
def packet():
    rows=[]
    for case,want in [("exact-all-retained","host-installed-fixture"),("old-plus-new-only","blocked-same-partition-quota"),
        ("one-byte-short","blocked-same-partition-quota"),("unknown","blocked-same-partition-quota"),("final-revoked","blocked-final-permit")]:
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);old=root/"old";source=root/"source";create(old,8*1024*1024);create(source,16*1024*1024)
            assert old.stat().st_dev==source.stat().st_dev==root.stat().st_dev
            oldhash=digest(old);sourcehash=digest(source);required=old.stat().st_size+2*source.stat().st_size
            quota=required
            if case=="old-plus-new-only":quota=old.stat().st_size+source.stat().st_size
            if case=="one-byte-short":quota-=1
            if case=="unknown":quota=None
            status,reads=copy_install(root,old,source,quota,case!="final-revoked")
            assert status==want and digest(old)==oldhash and digest(source)==sourcehash and not (root/"pending").exists()
            target=root/"installed";assert target.exists()==(case=="exact-all-retained")
            if target.exists():assert digest(target)==sourcehash and target.stat().st_dev==root.stat().st_dev
            rows.append({"case":case,"status":status,"same_st_dev":True,"required_logical":required,"copied_bytes":reads,
                         "old":stats(old),"retained_source":stats(source),"installed":stats(target) if target.exists() else None})
    return {"evidence_class":"ACTUAL_HOST_GGUF_SAME_PARTITION_RETAINED_QUOTA","rows":rows,"same_st_dev_fixture":True,
            "actual_native_storage_capacity":None,"actual_qwen_bytes":0,"native_devices":0}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
