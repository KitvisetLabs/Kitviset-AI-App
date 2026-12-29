#!/usr/bin/env python3
"""Actual host install storage accounting by inode, not path count."""
import json,os,sys,tempfile,hashlib
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-install-retained-quota-v1"))
from install import create,install,digest
def accounting(paths):
    entries=[];unique={}
    for p in paths:
        s=p.stat();key=(s.st_dev,s.st_ino)
        entries.append({"name":p.name,"logical":s.st_size,"allocated":s.st_blocks*512})
        unique[key]=(s.st_size,s.st_blocks*512)
    return {"entries":entries,"path_logical_sum":sum(x["logical"] for x in entries),
            "unique_inode_logical":sum(v[0] for v in unique.values()),"unique_inode_reported_allocated":sum(v[1] for v in unique.values()),
            "unique_inodes":len(unique)}
def packet():
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);old=root/"old";source=root/"source";create(old,8*1024*1024);create(source,16*1024*1024)
        cap=old.stat().st_size+source.stat().st_size;status,_=install(root,source,old,cap,True);assert status=="host-installed-fixture"
        new=root/"new-model";oh=digest(old);nh=digest(new);base_count=accounting([old,new])
        alias=root/"alias";os.link(new,alias);alias_count=accounting([old,new,alias])
        assert alias_count["unique_inode_logical"]==base_count["unique_inode_logical"] and alias_count["path_logical_sum"]>cap
        dup=root/"duplicate"
        with new.open("rb") as src,dup.open("xb") as dst:
            for b in iter(lambda:src.read(65536),b""):dst.write(b)
            dst.flush();os.fsync(dst.fileno())
        dup_count=accounting([old,new,dup]);assert dup_count["unique_inode_logical"]==cap+new.stat().st_size
        assert digest(dup)==nh and digest(old)==oh
        alias.unlink();after=accounting([old,new,dup]);assert after==dup_count and new.exists()
        return {"evidence_class":"ACTUAL_HOST_GGUF_INSTALL_INODE_ACCOUNTING","base":base_count,"hardlink_alias":alias_count,
                "independent_copy":dup_count,"after_alias_unlink":after,"logical_cap":cap,
                "alias_within_unique_logical_cap":alias_count["unique_inode_logical"]<=cap,
                "copy_within_unique_logical_cap":dup_count["unique_inode_logical"]<=cap,
                "filesystem_dedup_or_compression_proven":False,"native_devices":0,"actual_qwen_bytes":0}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
