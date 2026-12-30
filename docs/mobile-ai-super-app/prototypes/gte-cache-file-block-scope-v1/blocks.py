#!/usr/bin/env python3
"""Host filesystem logical sizes vs reported file blocks; no physical device claim."""
import json,os,struct,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-cache-logical-quota-v1"))
from quota import setup
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-paired-streamed-row-cost-v1"))
from cost import dpin,pin
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-sparse-fp16-row-wire-v1"))
from wire import decode
H=struct.Struct("<4sI");E=struct.Struct("<II")
def write(p,b):
    with p.open("wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
def verify(w,m,kind):
    l=struct.unpack_from("<I",m)[0];ident=m[4:4+l].decode();n=struct.unpack_from("<I",m,4+l)[0];p=m[8+l:].hex()
    assert len(m)==8+l+32 and (dpin(ident,n,w) if kind=="dense" else pin(ident,w))==p
    if kind=="sparse":assert decode(ident,w,p,n) is not None
    else:assert len(w)==2*n
def packet():
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for k,kind in [(32,"sparse"),(128,"sparse"),(380,"dense")]:
            vals=setup(768,k,kind,False);files=[];body=bytearray(H.pack(b"KCP1",len(vals)))
            for ident,w,p,m in vals:
                for suffix,data in ((".bin",w),(".meta",m)):
                    f=root/(ident+suffix);write(f,data);files.append(f)
                body+=E.pack(len(w),len(m))+w+m
                verify(w,m,kind)
            combined=root/"packed";write(combined,body)
            raw=combined.read_bytes();magic,count=H.unpack_from(raw);assert (magic,count)==(b"KCP1",3)
            offset=H.size
            for ident,w,p,m in vals:
                a,b=E.unpack_from(raw,offset);offset+=E.size;ww=raw[offset:offset+a];offset+=a;mm=raw[offset:offset+b];offset+=b
                assert (ww,mm)==(w,m);verify(ww,mm,kind)
            assert offset==len(raw)
            logical=sum(p.stat().st_size for p in files);blocks=sum(p.stat().st_blocks*512 for p in files)
            rows.append(dict(kind=kind,nonzero_each=k,separate_files=len(files),separate_logical_bytes=logical,separate_reported_block_bytes=blocks,packed_logical_bytes=combined.stat().st_size,packed_reported_block_bytes=combined.stat().st_blocks*512,exact_wire_and_metadata_roundtrip=True))
            assert combined.stat().st_size==logical+H.size+len(vals)*E.size
            for p in files+[combined]:p.unlink()
    return dict(evidence_class="ACTUAL_HOST_CACHE_FILE_BLOCK_SCOPE",rows=rows,fsync_before_stat=True,reported_blocks_not_physical_device_or_process_ram=True,directory_metadata_and_fs_overhead_not_counted=True,fixture_pin_not_external_authority=True,no_native_or_model_inference=True)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
