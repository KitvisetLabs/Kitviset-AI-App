#!/usr/bin/env python3
"""Integrated restricted metadata arrays and tensor extent preflight."""
import json,math,struct,os,tempfile,sys
from pathlib import Path
# Pinned upstream factual type IDs and block/type sizes, restricted subset.
TYPES={0:(1,4),1:(1,2),12:(256,144)}
MAX_HEADER=4096;MAX_NAME=128;MAX_COUNT=32;MAX_DIM=1<<20
class Reject(ValueError):pass
def require(ok,why):
    if not ok:raise Reject(why)
def inspect_file(f,cap):
    file_size=os.fstat(f.fileno()).st_size
    require(type(cap) is int and cap>=24,"unknown-or-small-cap")
    require(file_size<=cap,"file-over-cap")
    def take(n):
        require(type(n) is int and 0<=n and f.tell()+n<=MAX_HEADER,"header-limit")
        b=f.read(n);require(len(b)==n,"truncated-header");return b
    def u32():return struct.unpack("<I",take(4))[0]
    def u64():return struct.unpack("<Q",take(8))[0]
    def string():
        n=u64();require(n<=MAX_NAME,"name-length");return take(n).decode("utf-8")
    require(take(4)==b"GGUF","magic");require(u32()==3,"unsupported-version")
    nt,nkv=u64(),u64();require(nt<=MAX_COUNT and nkv<=MAX_COUNT,"count-limit")
    meta={};array_items=0
    for _ in range(nkv):
        key=string();require(key not in meta,"duplicate-key");typ=u32()
        if typ==4:meta[key]=u32()
        elif typ==8:meta[key]=string()
        elif typ==9:
            element=u32();count=u64();require(count<=64 and array_items+count<=128,"array-count")
            require(element in (4,6,7,8),"unsupported-array-type")
            for _ in range(count):
                if element in (4,6):take(4)
                elif element==7:require(take(1) in (b"\0",b"\1"),"bool-value")
                else:string()
                array_items+=1
            meta[key]=None
        else:raise Reject("unsupported-metadata-type")
    align=meta.get("general.alignment",32)
    require(type(align) is int and 1<=align<=1024 and align&(align-1)==0,"invalid-alignment")
    tensors=[];names=set()
    for _ in range(nt):
        name=string();require(name not in names,"duplicate-tensor");names.add(name)
        nd=u32();require(1<=nd<=4,"dimension-count");dims=[u64() for _ in range(nd)]
        require(all(1<=x<=MAX_DIM for x in dims),"dimension-bound")
        typ=u32();require(typ in TYPES,"unsupported-tensor-type");offset=u64()
        block,size=TYPES[typ];require(dims[0]%block==0,"row-block-divisibility")
        nbytes=(dims[0]//block)*size*math.prod(dims[1:])
        require(offset%align==0 and nbytes<=cap,"tensor-size-or-alignment")
        tensors.append((name,offset,nbytes))
    start=(f.tell()+align-1)//align*align
    require(start<=file_size,"truncated-padding")
    ends=[]
    for name,off,nbytes in sorted(tensors,key=lambda t:t[1]):
        require(start+off+nbytes<=file_size,"tensor-outside-file")
        require(not ends or off>=ends[-1],"tensor-overlap");ends.append(off+nbytes)
    return {"tensor_count":nt,"header_read_bytes":f.tell(),"aligned_data_offset":start,"tensor_payload_bytes":sum(x[2] for x in tensors),"alignment":align,"array_items":array_items}


sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gguf-combined-preflight-v1"))
from combined import fixture
def packet():
    rows=[]
    offset=16*1024*1024
    for case,want in [("normal","preflight-only"),("short-cap","file-over-cap"),("truncated-extent","tensor-outside-file")]:
        with tempfile.TemporaryFile() as file:
            header=fixture(offset=offset);file.write(header);size=288+offset+144
            file.truncate(size-(1 if case=="truncated-extent" else 0));file.seek(0)
            cap=size-1 if case=="short-cap" else size
            try:out=inspect_file(file,cap);got="preflight-only"
            except Reject as e:got=str(e);out=None
            assert got==want,(case,got,want)
            rows.append({"case":case,"status":got,"file_bytes":os.fstat(file.fileno()).st_size,"header_bytes_read":file.tell(),"preflight":out})
    return {"evidence_class":"ACTUAL_HOST_FILE_BACKED_RESTRICTED_GGUF_PREFLIGHT","rows":rows,"synthetic_sparse_file":True,
            "actual_model_bytes_read":0,"actual_model_runs":0,"native_devices":0,"actual_peak_memory":None}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
