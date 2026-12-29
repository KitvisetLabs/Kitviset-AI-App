#!/usr/bin/env python3
"""Integrated restricted metadata arrays and tensor extent preflight."""
import io,json,math,struct
# Pinned upstream factual type IDs and block/type sizes, restricted subset.
TYPES={0:(1,4),1:(1,2),12:(256,144)}
MAX_HEADER=4096;MAX_NAME=128;MAX_COUNT=32;MAX_DIM=1<<20
class Reject(ValueError):pass
def require(ok,why):
    if not ok:raise Reject(why)
def inspect(blob,cap):
    require(type(cap) is int and cap>=24,"unknown-or-small-cap")
    require(len(blob)<=cap,"file-over-cap")
    f=io.BytesIO(blob)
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
    require(start<=len(blob),"truncated-padding")
    ends=[]
    for name,off,nbytes in sorted(tensors,key=lambda t:t[1]):
        require(start+off+nbytes<=len(blob),"tensor-outside-file")
        require(not ends or off>=ends[-1],"tensor-overlap");ends.append(off+nbytes)
    return {"tensor_count":nt,"header_read_bytes":f.tell(),"aligned_data_offset":start,"tensor_payload_bytes":sum(x[2] for x in tensors),"alignment":align,"array_items":array_items}

def st(x):
    b=x.encode();return struct.pack("<Q",len(b))+b
def arr(key,typ,count,values):return st(key)+struct.pack("<IIQ",9,typ,count)+values
def fixture(offset=32,dim=256,bad_array=None,duplicate=False):
    tokens=arr("tokenizer.ggml.tokens",8,3,st("ก")+st("ข")+st("synthetic"))
    scores=arr("tokenizer.ggml.scores",6,3,struct.pack("<fff",0.1,0.2,0.3))
    align=st("general.alignment")+struct.pack("<II",4,32)
    if bad_array is not None:tokens=bad_array
    if duplicate:scores=tokens
    def t(name,dim,typ,off):return st(name)+struct.pack("<I",1)+struct.pack("<QIQ",dim,typ,off)
    header=b"GGUF"+struct.pack("<IQQ",3,2,3)+align+tokens+scores+t("f32",4,0,0)+t("q4k",dim,12,offset)
    return header+b"\0"*((-len(header))%32)+b"\0"*176
def packet():
    good=fixture();out=inspect(good,4096);assert out["array_items"]==6 and out["tensor_payload_bytes"]==160
    rows=[]
    for lab,b,cap,want in [("combined-positive",good,4096,"preflight-only"),
        ("nested-array",fixture(bad_array=arr("tokens",9,1,b"")),4096,"unsupported-array-type"),
        ("oversized-array",fixture(bad_array=arr("tokens",8,65,b"")),4096,"array-count"),
        ("bad-bool",fixture(bad_array=arr("tokens",7,1,b"\2")),4096,"bool-value"),
        ("duplicate-key",fixture(duplicate=True),4096,"duplicate-key"),
        ("tensor-overlap",fixture(offset=0),4096,"tensor-overlap"),
        ("tensor-outside",fixture(offset=64),4096,"tensor-outside-file"),
        ("tensor-block",fixture(dim=257),4096,"row-block-divisibility"),
        ("unknown-cap",good,None,"unknown-or-small-cap"),
        ("short-cap",good,len(good)-1,"file-over-cap"),("truncated-payload",good[:-1],4096,"tensor-outside-file")]:
        try:inspect(b,cap);got="preflight-only"
        except Reject as e:got=str(e)
        assert got==want,(lab,got,want);rows.append({"case":lab,"status":got})
    return {"evidence_class":"ACTUAL_HOST_COMBINED_RESTRICTED_GGUF_PREFLIGHT","fixture_bytes":len(good),"good":out,"rows":rows,
            "actual_qwen_model_bytes":0,"native_devices":0,"actual_model_runs":0,"general_loader":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
