#!/usr/bin/env python3
"""Actual same-descriptor preflight plus digest, pathname replacement boundary."""
import hashlib,json,os,sys,tempfile,zlib
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-bounded-transport-stage-v1"))
sys.path.insert(0,str(base/"gguf-install-retained-quota-v1"))
sys.path.insert(0,str(base/"gguf-file-backed-preflight-v1"))
from stage import stage
from install import create
from file_preflight import inspect_file
def packet():
    rows=[]
    for mode in ("normal","replacement"):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);old=p/"old";fixture=p/"fixture";src=p/"source";target=p/"stage";create(old,524288);create(fixture,1048576)
            raw=fixture.read_bytes();n=len(raw);pin=hashlib.sha256(raw).hexdigest();fixture.unlink();src.write_bytes(zlib.compress(raw,9));del raw
            retained=old.stat().st_size+src.stat().st_size;assert stage(src,target,n,pin,retained+n,retained)[0]=="staged"
            with target.open("rb") as f:
                pre=inspect_file(f,n);original=os.fstat(f.fileno());f.seek(0);h=hashlib.sha256();total=0
                if mode=="replacement":target.rename(p/"old-stage");target.write_bytes(b"unowned")
                for raw in iter(lambda:f.read(65536),b""):h.update(raw);total+=len(raw)
                assert total==n and h.hexdigest()==pin
                cur=target.stat();same=(original.st_dev,original.st_ino)==(cur.st_dev,cur.st_ino)
                assert same==(mode=="normal")
                rows.append(dict(mode=mode,preflight=pre,actual_consumed_bytes=total,digest_matches=True,path_identity_same=same,candidate=same,published=False))
    return dict(evidence_class="ACTUAL_HOST_GGUF_STAGED_PREFLIGHT_IDENTITY",rows=rows,native_devices=0,actual_qwen_bytes=0,protected_namespace=False)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
