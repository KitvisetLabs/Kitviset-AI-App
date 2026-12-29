#!/usr/bin/env python3
"""Actual host partial staging faults and cleanup; no candidate publication."""
import hashlib,json,os,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gguf-install-retained-quota-v1"))
from install import create,digest
def stage(root, sources, cap, fault):
    paths=[];copied=0;retained=sum(p.stat().st_size for p in sources)
    if type(cap)is not int or cap<2*retained:return "quota",0,0
    try:
        for i,source in enumerate(sources):
            path=root/f"stage-{i}"
            with source.open("rb") as a,path.open("xb") as b:
                paths.append(path) # ownership recorded immediately, not after validation
                for block in iter(lambda:a.read(65536),b""):
                    b.write(block);copied+=len(block)
                    if i==1 and fault=="write":raise OSError("injected second write failure")
                b.flush()
                if i==1 and fault=="sync":raise OSError("injected second sync failure")
                os.fsync(b.fileno())
            if i==1 and fault=="digest":
                with path.open("r+b") as b:b.write(b"x")
            if digest(path)!=digest(source):raise ValueError("digest mismatch")
        return "staged",copied,len(paths)
    except (OSError,ValueError):return "blocked-"+fault,copied,len(paths)
    finally:
        for p in paths:p.unlink()
def packet():
    rows=[]
    for fault in ("none","write","sync","digest","quota","collision"):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/"a";b=root/"b";old=root/"old"
            create(a,1048576);create(b,2097152);create(old,524288)
            originals=[digest(p) for p in (a,b,old)];cap=2*(a.stat().st_size+b.stat().st_size)
            if fault=="collision":(root/"stage-1").write_bytes(b"unowned-existing")
            status,count,owned=stage(root,[a,b],cap-1 if fault=="quota" else cap,fault)
            expected="staged" if fault=="none" else "quota" if fault=="quota" else "blocked-"+fault
            assert status==expected and originals==[digest(p) for p in (a,b,old)]
            rem=[p.name for p in root.glob("stage-*")]
            assert rem==(["stage-1"] if fault=="collision" else [])
            if rem:assert (root/rem[0]).read_bytes()==b"unowned-existing"
            rows.append(dict(fault=fault,status=status,actual_copied=count,owned_paths_cleaned=owned,unowned_paths_preserved=rem,published=False))
    return dict(evidence_class="ACTUAL_HOST_GGUF_PARTIAL_STAGING_CLEANUP",rows=rows,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
