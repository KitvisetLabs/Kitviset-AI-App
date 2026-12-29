#!/usr/bin/env python3
"""Restricted streaming metadata-array scan for synthetic little-endian GGUF."""
import io,json,struct
MAX_ITEMS=64;MAX_STRING=256;MAX_KEYS=16
class Reject(ValueError):pass
def require(ok,why):
    if not ok:raise Reject(why)
def scan(blob,cap):
    require(type(cap) is int and cap>=24,"unknown-or-small-cap")
    f=io.BytesIO(blob);largest=0;total=0
    def take(n):
        nonlocal largest,total
        require(type(n) is int and 0<=n and total+n<=cap,"header-budget")
        b=f.read(n);largest=max(largest,n);total+=len(b);require(len(b)==n,"truncated")
        return b
    def u32():return struct.unpack("<I",take(4))[0]
    def u64():return struct.unpack("<Q",take(8))[0]
    def string():
        n=u64();require(n<=MAX_STRING,"string-limit");b=take(n)
        try:return b.decode("utf-8")
        except UnicodeDecodeError:raise Reject("utf8")
    def value(t):
        if t==8:string()
        elif t in (4,6):take(4)
        elif t==7:require(take(1) in (b"\0",b"\1"),"bool-value")
        else:raise Reject("unsupported-type")
    require(take(4)==b"GGUF" and u32()==3,"magic-or-version")
    nt,nkv=u64(),u64();require(nkv<=MAX_KEYS,"key-count")
    keys=set();items=0
    for _ in range(nkv):
        key=string();require(key not in keys,"duplicate-key");keys.add(key);t=u32()
        if t==9:
            element=u32();count=u64();require(count<=MAX_ITEMS,"array-count")
            require(element in (4,6,7,8),"unsupported-array-type")
            for _ in range(count):value(element);items+=1
        else:value(t)
    return {"metadata_bytes_read":total,"largest_read_request_bytes":largest,"key_count":nkv,"array_items_scanned":items,"declared_tensor_count_unvalidated":nt}
def st(x):
    b=x.encode();return struct.pack("<Q",len(b))+b
def arr(key,element,count,values):return st(key)+struct.pack("<IIQ",9,element,count)+values
def file(kvs):return b"GGUF"+struct.pack("<IQQ",3,0,len(kvs))+b"".join(kvs)
def packet():
    toks=["ก","ข","synthetic","token","α","β","word",""] 
    tokenarr=arr("tokenizer.ggml.tokens",8,len(toks),b"".join(st(x) for x in toks))
    nums=arr("tokenizer.ggml.scores",6,2,struct.pack("<ff",1.0,-1.0))
    good=file([tokenarr,nums]);out=scan(good,len(good));assert out["array_items_scanned"]==10
    rows=[]
    tests=[("normal",good,len(good),"scan-only"),("short-budget",good,len(good)-1,"header-budget"),
        ("unknown-budget",good,None,"unknown-or-small-cap"),("truncated",good[:-1],len(good),"truncated"),
        ("oversized-count",file([arr("tokens",8,65,b"")]),4096,"array-count"),
        ("nested-array",file([arr("tokens",9,1,b"")]),4096,"unsupported-array-type"),
        ("oversized-string",file([arr("tokens",8,1,struct.pack("<Q",257))]),4096,"string-limit"),
        ("invalid-utf8",file([arr("tokens",8,1,struct.pack("<Q",1)+b"\xff")]),4096,"utf8"),
        ("duplicate-key",file([tokenarr,tokenarr]),4096,"duplicate-key"),
        ("invalid-bool",file([arr("flags",7,1,b"\2")]),4096,"bool-value")]
    for label,b,cap,want in tests:
        try:scan(b,cap);got="scan-only"
        except Reject as e:got=str(e)
        assert got==want,(label,got);rows.append({"case":label,"status":got})
    return {"evidence_class":"ACTUAL_HOST_RESTRICTED_GGUF_ARRAY_SCAN","good":out,"fixture_bytes":len(good),"rows":rows,
            "actual_qwen_bytes_read":0,"actual_native_runs":0,"actual_peak_memory":None,"general_loader":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
