#!/usr/bin/env python3
"""Pre-encoded verified reused query cache includes setup, exact host only."""
import json,statistics,sys,tempfile,time
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-paired-streamed-row-cost-v1"))
from cost import dense_dot,dpin,dense,encode,pin,intersect
def packet():
    n=768;rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        a=Path(tmp)/"a";paths=[Path(tmp)/"q0",Path(tmp)/"q1"]
        for k in (64,380):
            ar=dense(n,[(i,.5) for i in range(k)]);brs=[dense(n,[(i,.25) for i in range(k)]),dense(n,[(n-k+i,.25) for i in range(k)])]
            for queries in (1,4,16):
                samples={"dense":[],"sparse":[]};unique=min(queries,2)
                for order in [("dense","sparse"),("sparse","dense"),("dense","sparse")]:
                    for kind in order:
                        t0=time.perf_counter_ns()
                        aw=ar if kind=="dense" else encode(ar,n);a.write_bytes(aw);ap=dpin("a",n,aw) if kind=="dense" else pin("a",aw)
                        pins=[];stored_bytes=len(aw)
                        for j in range(unique):
                            bw=brs[j] if kind=="dense" else encode(brs[j],n);paths[j].write_bytes(bw);stored_bytes+=len(bw)
                            pins.append(dpin("q"+str(j),n,bw) if kind=="dense" else pin("q"+str(j),bw))
                        setup=time.perf_counter_ns()-t0;tq=time.perf_counter_ns()
                        for j in range(queries):
                            x=j%2;ident="q"+str(x);got=dense_dot(a,"a",ap,paths[x],ident,pins[x],n) if kind=="dense" else intersect(a,"a",ap,paths[x],ident,pins[x],n)
                            matches=k if x==0 else 0;assert got and got[:2]==(F(matches,8),matches)
                        qtime=time.perf_counter_ns()-tq;samples[kind].append((setup,qtime,setup+qtime,stored_bytes))
                rows.append(dict(width=n,nonzero_each=k,queries=queries,unique_queries=unique,dense_setup_median_ns=statistics.median(s[0] for s in samples["dense"]),sparse_setup_median_ns=statistics.median(s[0] for s in samples["sparse"]),dense_total_median_ns=statistics.median(s[2] for s in samples["dense"]),sparse_total_median_ns=statistics.median(s[2] for s in samples["sparse"]),dense_cache_bytes=samples["dense"][0][3],sparse_cache_bytes=samples["sparse"][0][3],all_exact_dots_equal=True))
    return dict(evidence_class="ACTUAL_HOST_VERIFIED_QUERY_REUSE_CACHE",rows=rows,setup_all_unique_query_bytes_included=True,per_use_full_digest_validation=True,raw_dense_fixture_generation_excluded=True,cache_uncontrolled=True,three_alternating_pairs=True,no_native_or_model_inference=True)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
