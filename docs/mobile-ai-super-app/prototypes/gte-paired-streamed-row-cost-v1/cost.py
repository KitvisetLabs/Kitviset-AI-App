#!/usr/bin/env python3
"""Paired dense/sparse exact streamed host dot costs under full identity checks."""
import hashlib,json,math,statistics,struct,sys,tempfile,time
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-streamed-sparse-intersection-v1"))
from merge import intersect,dense,encode,pin
def dpin(ident,n,raw):
    a=ident.encode();return hashlib.sha256(struct.pack("<I",len(a))+a+struct.pack("<I",n)+raw).hexdigest()
def dense_dot(a,ai,ap,b,bi,bp,n):
    ha=hashlib.sha256();hb=hashlib.sha256()
    for h,i in ((ha,ai),(hb,bi)):
        v=i.encode();h.update(struct.pack("<I",len(v))+v+struct.pack("<I",n))
    total=F(0);count=0
    with a.open("rb") as fa,b.open("rb") as fb:
        for _ in range(n):
            x=fa.read(2);y=fb.read(2)
            if len(x)!=2 or len(y)!=2:return None
            ha.update(x);hb.update(y);u=struct.unpack("<e",x)[0];v=struct.unpack("<e",y)[0]
            if not math.isfinite(u) or not math.isfinite(v) or x==b"\0\x80" or y==b"\0\x80":return None
            if u and v:total+=F.from_float(u)*F.from_float(v);count+=1
        if fa.read(1) or fb.read(1) or ha.hexdigest()!=ap or hb.hexdigest()!=bp:return None
    return total,count,4*n
def packet():
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        a=Path(tmp)/"a";b=Path(tmp)/"b";sa=Path(tmp)/"sa";sb=Path(tmp)/"sb"
        for n,k in [(8,3),(128,3),(768,3),(768,384),(768,768)]:
            ar=dense(n,[(i,.5) for i in range(k)]);br=dense(n,[(i,.25) for i in range(k)]);aw=encode(ar,n);bw=encode(br,n)
            a.write_bytes(ar);b.write_bytes(br);sa.write_bytes(aw);sb.write_bytes(bw)
            args=(a,"a",dpin("a",n,ar),b,"b",dpin("b",n,br),n);sargs=(sa,"a",pin("a",aw),sb,"b",pin("b",bw),n)
            times={"dense":[],"sparse":[]}
            for order in [("dense","sparse"),("sparse","dense"),("dense","sparse")]:
                for kind in order:
                    t=time.perf_counter_ns();got=dense_dot(*args) if kind=="dense" else intersect(*sargs);times[kind].append(time.perf_counter_ns()-t)
                    assert got and got[:2]==(F(k,8),k)
            assert dense_dot(a,"bad",args[2],b,"b",args[5],n) is None
            rows.append(dict(width=n,nonzero_each=k,matched_dot=str(F(k,8)),dense_read_bytes=4*n,sparse_read_bytes=len(aw)+len(bw),dense_median_ns=statistics.median(times["dense"]),sparse_median_ns=statistics.median(times["sparse"]),exact_dot_equal=True))
    return dict(evidence_class="ACTUAL_HOST_PAIRED_STREAMED_ROW_COST",rows=rows,three_alternating_pairs=True,preencoded_inputs_only=True,cache_uncontrolled=True,physical_memory_peak=None,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
