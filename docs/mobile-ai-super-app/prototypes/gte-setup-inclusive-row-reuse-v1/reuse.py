#!/usr/bin/env python3
"""Synthetic setup-inclusive reusable row route timing."""
import json,statistics,sys,tempfile,time
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-paired-streamed-row-cost-v1"))
from cost import dense_dot,dpin,dense,encode,pin,intersect
def packet():
    n=768;rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        a=Path(tmp)/"a";b=Path(tmp)/"b"
        for k in (64,380):
            ar=dense(n,[(i,.5) for i in range(k)]);brs=[dense(n,[(i,.25) for i in range(k)]),dense(n,[(n-k+i,.25) for i in range(k)])]
            for queries in (1,4,16):
                samples={"dense":[],"sparse":[]}
                for order in [("dense","sparse"),("sparse","dense"),("dense","sparse")]:
                    for kind in order:
                        t0=time.perf_counter_ns()
                        aw=ar if kind=="dense" else encode(ar,n);a.write_bytes(aw)
                        ap=dpin("a",n,aw) if kind=="dense" else pin("a",aw)
                        setup=time.perf_counter_ns()-t0;tq=time.perf_counter_ns()
                        for j in range(queries):
                            br=brs[j%2];bw=br if kind=="dense" else encode(br,n);b.write_bytes(bw)
                            bp=dpin("b",n,bw) if kind=="dense" else pin("b",bw)
                            got=dense_dot(a,"a",ap,b,"b",bp,n) if kind=="dense" else intersect(a,"a",ap,b,"b",bp,n)
                            matches=k if j%2==0 else 0
                            assert got and got[:2]==(F(matches,8),matches)
                        qtime=time.perf_counter_ns()-tq;samples[kind].append((setup,qtime,setup+qtime))
                rows.append(dict(width=n,nonzero_each=k,queries=queries,matched_queries=(queries+1)//2,disjoint_queries=queries//2,dense_setup_median_ns=statistics.median(s[0] for s in samples["dense"]),sparse_setup_median_ns=statistics.median(s[0] for s in samples["sparse"]),dense_total_median_ns=statistics.median(s[2] for s in samples["dense"]),sparse_total_median_ns=statistics.median(s[2] for s in samples["sparse"]),all_exact_dots_equal=True))
    return dict(evidence_class="ACTUAL_HOST_SETUP_INCLUSIVE_ROW_REUSE",rows=rows,raw_dense_fixture_generation_excluded=True,document_once_query_encode_write_pin_each=True,three_alternating_pairs=True,cache_uncontrolled=True,no_native_or_model_inference=True)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
