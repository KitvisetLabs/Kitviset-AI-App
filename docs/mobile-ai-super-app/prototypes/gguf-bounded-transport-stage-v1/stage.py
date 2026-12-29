#!/usr/bin/env python3
"""Actual bounded synthetic compressed GGUF file stage, digest and cleanup."""
import hashlib,json,os,sys,tempfile,zlib
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-install-retained-quota-v1"))
from install import create,digest
def stage(src,target,expanded,pin,cap,retained):
    if type(cap)is not int or cap<retained+expanded:return "cap",0,0
    d=zlib.decompressobj();h=hashlib.sha256();total=0;peak=0;owned=False;ok=False
    try:
        with src.open("rb") as a,target.open("xb") as b:
            owned=True
            for block in iter(lambda:a.read(256),b""):
                pending=block
                while pending:
                    raw=d.decompress(pending,min(65536,expanded-total+1));pending=d.unconsumed_tail
                    if total+len(raw)>expanded or d.unused_data:return "codec",total,peak
                    b.write(raw);h.update(raw);total+=len(raw);peak=max(peak,len(raw))
                    if not raw and pending:return "codec",total,peak
            if not d.eof or total!=expanded or h.hexdigest()!=pin:return "codec",total,peak
            b.flush();os.fsync(b.fileno())
        ok=True;return "staged",total,peak
    except (OSError,zlib.error):return "codec",total,peak
    finally:
        if owned and not ok:target.unlink()
def packet():
    rows=[]
    for mode in ("exact","short","unknown","trailing","wrong-digest","collision"):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);old=p/"old";original=p/"fixture";source=p/"source";target=p/"stage"
            create(old,524288);create(original,1048576);raw=original.read_bytes();expanded=len(raw);pin=hashlib.sha256(raw).hexdigest();original.unlink()
            source.write_bytes(zlib.compress(raw,9)+(b"x" if mode=="trailing" else b""));del raw
            oldhash=digest(old);srchash=digest(source);retained=old.stat().st_size+source.stat().st_size;cap=retained+expanded
            if mode=="collision":target.write_bytes(b"unowned")
            status,copied,maxchunk=stage(source,target,expanded,"0"*64 if mode=="wrong-digest" else pin, None if mode=="unknown" else cap-(mode=="short"),retained)
            assert status==("staged" if mode=="exact" else "cap" if mode in ("short","unknown") else "codec")
            assert digest(old)==oldhash and digest(source)==srchash
            if mode=="collision":assert target.read_bytes()==b"unowned"
            elif mode=="exact":assert digest(target)==pin
            else:assert not target.exists()
            rows.append(dict(mode=mode,status=status,retained_bytes=retained,required_logical=cap,temporary_written=copied,largest_expanded_chunk=maxchunk,published=False))
    return dict(evidence_class="ACTUAL_HOST_GGUF_BOUNDED_TRANSPORT_STAGE",rows=rows,native_devices=0,actual_qwen_bytes=0,physical_capacity_authoritative=False)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
