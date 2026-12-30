#!/usr/bin/env python3
"""Streaming sparse row intersection with full independent digest consumption."""
import json,math,struct,hashlib,tempfile,sys
from pathlib import Path
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-sparse-fp16-row-wire-v1"))
from wire import H,E,encode,pin
def entries(path,ident,expected,n,stats):
    h=hashlib.sha256();a=ident.encode();h.update(struct.pack("<I",len(a))+a)
    with path.open("rb") as f:
        def read(k):
            data=f.read(k);stats["read_bytes"]+=len(data);stats["max_read"]=max(stats["max_read"],k)
            if len(data)!=k:raise ValueError("short")
            h.update(data);return data
        magic,width,count=H.unpack(read(H.size))
        if magic!=b"SPV1" or width!=n or not 0<n<=65535 or count>n:raise ValueError("header")
        last=-1
        for _ in range(count):
            i,b=E.unpack(read(E.size));v=struct.unpack("<e",b)[0]
            if not last<i<n or not math.isfinite(v) or v==0:raise ValueError("entry")
            last=i;stats["entries"]+=1;yield i,F.from_float(v)
        extra=f.read(1);stats["read_bytes"]+=len(extra)
        if extra or h.hexdigest()!=expected:raise ValueError("trailing or digest")
def intersect(a,ai,ap,b,bi,bp,n):
    s={"read_bytes":0,"max_read":0,"entries":0};dot=F(0);matches=0
    ga=entries(a,ai,ap,n,s);gb=entries(b,bi,bp,n,s)
    try:
        x=next(ga,None);y=next(gb,None)
        while x is not None or y is not None:
            if x is None:y=next(gb,None)
            elif y is None:x=next(ga,None)
            elif x[0]<y[0]:x=next(ga,None)
            elif x[0]>y[0]:y=next(gb,None)
            else:
                dot+=x[1]*y[1];matches+=1;x=next(ga,None);y=next(gb,None)
    except (ValueError,struct.error):return None
    finally:ga.close();gb.close()
    return dot,matches,s
def dense(n,idx):
    v=[0.]*n
    for i,x in idx:v[i]=x
    return struct.pack("<"+"e"*n,*v)
def packet():
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        a=Path(tmp)/"a";b=Path(tmp)/"b"
        for n,left,right in [(8,[(1,.5),(3,-.25)],[(1,.25),(4,.5)]),(768,[(1,.5),(350,-.25),(767,.5)],[(2,.5),(350,.25)]),(768,[(1,.5)],[(767,.25)]),(768,[(i,.5) for i in range(768)],[(i,.25) for i in range(768)])]:
            ar=dense(n,left);br=dense(n,right);aw=encode(ar,n);bw=encode(br,n);a.write_bytes(aw);b.write_bytes(bw);got=intersect(a,"a",pin("a",aw),b,"b",pin("b",bw),n);assert got
            ref=sum(F.from_float(x)*F.from_float(y) for x,y in zip(struct.unpack("<"+"e"*n,ar),struct.unpack("<"+"e"*n,br)))
            assert got[0]==ref and got[2]["read_bytes"]==len(aw)+len(bw) and got[2]["max_read"]==12
            rows.append(dict(width=n,matches=got[1],dot=str(got[0]),dense_bytes=len(ar)+len(br),sparse_bytes_read=got[2]["read_bytes"],entries_consumed=got[2]["entries"],largest_parser_read=got[2]["max_read"]))
        n=8;aw=encode(dense(n,[(0,.5)]),n);bw=encode(dense(n,[(6,.25),(7,.5)]),n);a.write_bytes(aw)
        bads={"late-duplicate":bw[:-4]+bw[-8:-4],"late-zero":bw[:-2]+b"\0\0","trailing":bw+b"x","short":bw[:-1]}
        for w in bads.values():
            b.write_bytes(w);assert intersect(a,"a",pin("a",aw),b,"b",pin("b",w),n) is None
        b.write_bytes(bw)
        assert intersect(a,"a",pin("a",aw),b,"wrong",pin("b",bw),n) is None
        assert intersect(a,"a",pin("a",aw),b,"b","0"*64,n) is None
    return dict(evidence_class="ACTUAL_HOST_STREAMED_SPARSE_INTERSECTION",rows=rows,late_malformed_disjoint_denied=sorted(bads),wrong_id_and_digest_denied=True,full_both_streams_consumed=True,physical_memory_peak=None,fixture_pin_not_external_authority=True,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
