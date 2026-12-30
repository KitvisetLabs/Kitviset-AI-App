#!/usr/bin/env python3
"""Independent held-scope cache choice rule, fixed before measured comparison."""
import hashlib,json,statistics,sys,tempfile,time
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-paired-streamed-row-cost-v1"))
from cost import dense_dot,dpin,dense,encode,pin,intersect
def choose(k,q):return "sparse" if k<=64 and q>=8 else "dense"
def packet():
    n=768;rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        a=Path(tmp)/"a";paths=[Path(tmp)/"q0",Path(tmp)/"q1"]
        cases=[(32,2),(32,8),(128,8),(128,16),(256,8),(32,8)]
        for ordinal,(k,queries) in enumerate(cases):
            duplicate=ordinal==5
            ar=dense(n,[(i,.5) for i in range(k)]);first=dense(n,[(i,.25) for i in range(k)]);brs=[first,first if duplicate else dense(n,[(n-k+i,.25) for i in range(k)])]
            samples={"dense":[],"sparse":[]};choice=choose(k,queries);pins_distinct=True
            for order in [("dense","sparse"),("sparse","dense"),("dense","sparse")]:
                for kind in order:
                    t=time.perf_counter_ns();aw=ar if kind=="dense" else encode(ar,n);a.write_bytes(aw);ap=dpin("a",n,aw) if kind=="dense" else pin("a",aw);pins=[]
                    for j,br in enumerate(brs):
                        bw=br if kind=="dense" else encode(br,n);paths[j].write_bytes(bw);ident="q"+str(j);pins.append(dpin(ident,n,bw) if kind=="dense" else pin(ident,bw))
                    for j in range(queries):
                        x=j%2;ident="q"+str(x);got=dense_dot(a,"a",ap,paths[x],ident,pins[x],n) if kind=="dense" else intersect(a,"a",ap,paths[x],ident,pins[x],n)
                        matches=k if x==0 or duplicate else 0;assert got and got[:2]==(F(matches,8),matches)
                    samples[kind].append(time.perf_counter_ns()-t)
                    if duplicate:
                        assert paths[0].read_bytes()==paths[1].read_bytes() and pins[0]!=pins[1]
                        bad=dense_dot(a,"a",ap,paths[1],"q1",pins[0],n) if kind=="dense" else intersect(a,"a",ap,paths[1],"q1",pins[0],n)
                        assert bad is None
            med={k:statistics.median(v) for k,v in samples.items()};winner=min(med,key=med.get)
            rows.append(dict(nonzero_each=k,queries=queries,duplicate_payload_distinct_ids=duplicate,predeclared_choice=choice,dense_total_median_ns=med["dense"],sparse_total_median_ns=med["sparse"],observed_faster=winner,choice_matches=choice==winner,exact_dots_equal=True))
    return dict(evidence_class="ACTUAL_HOST_CACHE_ROUTE_HELD_SCOPE",rows=rows,predeclared_rule="sparse only k<=64 and q>=8",rule_matches=sum(r["choice_matches"] for r in rows),duplicate_same_bytes_different_id_pins_denied=True,setup_and_all_unique_queries_included=True,not_canonical_model_heldout=True,no_native_or_model_inference=True)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
