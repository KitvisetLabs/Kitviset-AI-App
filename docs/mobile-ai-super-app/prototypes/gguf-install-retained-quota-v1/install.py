#!/usr/bin/env python3
"""Actual retained logical install quota, synthetic host files only."""
import hashlib,json,os,sys,tempfile
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-combined-preflight-v1"))
from combined import fixture
OFFSET=16*1024*1024;SIZE=288+OFFSET+144;CHUNK=65536
def create(path,offset):
    with path.open("wb") as f:f.write(fixture(offset=offset));f.truncate(288+offset+144);f.flush();os.fsync(f.fileno())
def stats(path):
    s=path.stat();return {"logical":s.st_size,"allocated":s.st_blocks*512}
def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(CHUNK),b""):h.update(b)
    return h.hexdigest()
def install(root,source,old,budget,permit):
    required=old.stat().st_size+source.stat().st_size
    if type(budget) is not int or budget<required:return "blocked-retained-quota",0
    stage=root/"pending";target=root/"new-model";count=0;h=hashlib.sha256()
    try:
        with source.open("rb") as src,stage.open("xb") as out:
            for b in iter(lambda:src.read(CHUNK),b""):out.write(b);h.update(b);count+=len(b)
            out.flush();os.fsync(out.fileno())
        assert digest(stage)==h.hexdigest()
        if permit is not True:return "blocked-final-permit",count
        os.link(stage,target);stage.unlink()
        fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
        return "host-installed-fixture",count
    finally:
        if stage.exists():stage.unlink()
def packet():
    rows=[]
    for case,want in [("exact-budget","host-installed-fixture"),("one-byte-short","blocked-retained-quota"),
        ("unknown-quota","blocked-retained-quota"),("new-only-quota","blocked-retained-quota"),("late-revoke","blocked-final-permit")]:
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);old=root/"old-model";source=root/"source";create(old,8*1024*1024);create(source,OFFSET)
            oldhash=digest(old);before=stats(old);s=stats(source);required=before["logical"]+s["logical"]
            budget=required
            if case=="one-byte-short":budget-=1
            if case=="unknown-quota":budget=None
            if case=="new-only-quota":budget=s["logical"]
            status,reads=install(root,source,old,budget,case!="late-revoke");assert status==want and digest(old)==oldhash
            target=root/"new-model";visible=target.exists();assert visible==(case=="exact-budget") and not (root/"pending").exists()
            if visible:assert digest(target)==digest(source)
            rows.append({"case":case,"status":status,"required_install_logical":required,"source_external_logical":s["logical"],
                         "old_retained":before,"new_installed":stats(target) if visible else None,"copy_bytes_read":reads})
    return {"evidence_class":"ACTUAL_HOST_GGUF_RETAINED_INSTALL_QUOTA","rows":rows,
            "external_source_excluded_from_install_partition_budget":True,"actual_qwen_bytes":0,"native_devices":0,
            "actual_native_storage_capacity":None,"actual_model_runs":0}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
