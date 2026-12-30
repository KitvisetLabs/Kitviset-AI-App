#!/usr/bin/env python3
"""Synthetic cache quota admission with actual retained byte records and verified reuse."""
import json,struct,tempfile,sys
from pathlib import Path
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-paired-streamed-row-cost-v1"))
from cost import dense_dot,dpin,dense,encode,pin,intersect
def choose(k,q):return "sparse" if k<=64 and q>=8 else "dense"
def metadata(ident,n,p):
    a=ident.encode();return struct.pack("<I",len(a))+a+struct.pack("<I",n)+bytes.fromhex(p)
def setup(n,k,kind,duplicate):
    ar=dense(n,[(i,.5) for i in range(k)]);br=dense(n,[(i,.25) for i in range(k)])
    raw=[ar,br,br if duplicate else dense(n,[(n-k+i,.25) for i in range(k)])]
    out=[]
    for ident,r in zip(("doc","q0","q1"),raw):
        w=r if kind=="dense" else encode(r,n);p=dpin(ident,n,w) if kind=="dense" else pin(ident,w)
        out.append((ident,w,p,metadata(ident,n,p)))
    return out
def packet():
    n=768;rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)
        for k,q,duplicate,cap in [(32,2,False,1000),(32,2,True,1000),(128,8,False,1000),(128,8,False,2000),(32,8,False,5000),(380,8,False,5000)]:
            preferred=choose(k,q);data={kind:setup(n,k,kind,duplicate) for kind in ("dense","sparse")}
            totals={kind:sum(len(w)+len(m) for _,w,_,m in vals) for kind,vals in data.items()}
            eligible=[kind for kind,v in totals.items() if v<=cap]
            selected=preferred if preferred in eligible else eligible[0] if eligible else None
            actual=None
            if selected:
                vals=data[selected];paths=[]
                for ident,w,p,m in vals:
                    a=base/(ident+".bin");side=base/(ident+".meta");a.write_bytes(w);side.write_bytes(m);paths.append(a)
                actual=sum((base/(ident+suffix)).stat().st_size for ident,_,_,_ in vals for suffix in (".bin",".meta"));assert actual==totals[selected]<=cap
                for j in range(q):
                    x=1+j%2;di,_,dp,_=vals[0];qi,_,qp,_=vals[x]
                    got=dense_dot(paths[0],di,dp,paths[x],qi,qp,n) if selected=="dense" else intersect(paths[0],di,dp,paths[x],qi,qp,n)
                    matches=k if x==1 or duplicate else 0;assert got and got[:2]==(F(matches,8),matches)
                if duplicate:
                    assert vals[1][1]==vals[2][1] and vals[1][2]!=vals[2][2]
                    bad=dense_dot(paths[0],"doc",vals[0][2],paths[2],"q1",vals[1][2],n) if selected=="dense" else intersect(paths[0],"doc",vals[0][2],paths[2],"q1",vals[1][2],n)
                    assert bad is None
                for ident,_,_,_ in vals:
                    for suffix in (".bin",".meta"):(base/(ident+suffix)).unlink()
            rows.append(dict(k=k,queries=q,duplicate_payload_distinct_ids=duplicate,logical_cap_bytes=cap,preferred=preferred,dense_total_bytes=totals["dense"],sparse_total_bytes=totals["sparse"],selected=selected,actual_retained_logical_bytes=actual,exact_results_verified=selected is not None))
    assert [r["selected"] for r in rows]==["sparse","sparse",None,"sparse","sparse","dense"]
    return dict(evidence_class="ACTUAL_HOST_CACHE_LOGICAL_QUOTA_SCOPE",rows=rows,full_per_use_digest=True,logical_bytes_wire_plus_explicit_metadata=True,duplicate_ids_not_deduplicated=True,physical_disk_or_ram_not_claimed=True,no_native_or_model_inference=True)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
