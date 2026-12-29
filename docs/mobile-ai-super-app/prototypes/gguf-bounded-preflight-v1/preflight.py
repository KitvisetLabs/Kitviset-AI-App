#!/usr/bin/env python3
"""Restricted little-endian GGUF v3 synthetic preflight, not general loader."""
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
    meta={}
    for _ in range(nkv):
        key=string();require(key not in meta,"duplicate-key");typ=u32()
        if typ==4:meta[key]=u32()
        elif typ==8:meta[key]=string()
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
    return {"tensor_count":nt,"header_read_bytes":f.tell(),"aligned_data_offset":start,"tensor_payload_bytes":sum(x[2] for x in tensors),"alignment":align}
def packstr(s):
    b=s.encode();return struct.pack("<Q",len(b))+b
def fixture(alignment=32,second_offset=32,second_dim=256,second_type=12,duplicate=False,version=3):
    kv=packstr("general.alignment")+struct.pack("<II",4,alignment)
    kv+=packstr("general.architecture")+struct.pack("<I",8)+packstr("synthetic")
    def tensor(name,dims,t,off):return packstr(name)+struct.pack("<I",len(dims))+b"".join(struct.pack("<Q",d) for d in dims)+struct.pack("<IQ",t,off)
    header=b"GGUF"+struct.pack("<IQQ",version,2,2)+kv+tensor("t0",[4],0,0)+tensor("t0" if duplicate else "t1",[second_dim],second_type,second_offset)
    # Fixed synthetic padding/output under normal 32B alignment; bad alignment rejected before layout.
    return header+b"\0"*((-len(header))%32)+b"\0"*176
def packet():
    good=fixture();out=inspect(good,1024);assert out["tensor_payload_bytes"]==160
    rows=[]
    for label,b,cap,want in [("normal",good,1024,"preflight-only"),("magic",b"BAD!"+good[4:],1024,"magic"),
        ("unsupported-version",fixture(version=2),1024,"unsupported-version"),("truncated",good[:23],1024,"truncated-header"),
        ("unknown-cap",good,None,"unknown-or-small-cap"),("short-cap",good,len(good)-1,"file-over-cap"),
        ("bad-alignment",fixture(alignment=3),1024,"invalid-alignment"),("overlap",fixture(second_offset=0),1024,"tensor-overlap"),
        ("unaligned",fixture(second_offset=17),1024,"tensor-size-or-alignment"),("outside-file",fixture(second_offset=64),1024,"tensor-outside-file"),
        ("bad-block",fixture(second_dim=257),1024,"row-block-divisibility"),("unsupported-type",fixture(second_type=13),1024,"unsupported-tensor-type"),
        ("duplicate-tensor",fixture(duplicate=True),1024,"duplicate-tensor")]:
        try:inspect(b,cap);got="preflight-only"
        except Reject as e:got=str(e)
        assert got==want,(label,got);rows.append({"case":label,"status":got})
    return {"evidence_class":"ACTUAL_HOST_RESTRICTED_GGUF_V3_PREFLIGHT","good":out,"fixture_bytes":len(good),"rows":rows,
            "actual_qwen_model_bytes_read":0,"actual_model_runs":0,"native_devices":0,"general_gguf_loader":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
