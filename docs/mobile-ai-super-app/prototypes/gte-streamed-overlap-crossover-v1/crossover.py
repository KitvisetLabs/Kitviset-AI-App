#!/usr/bin/env python3
"""Independent overlap controls at exact sparse wire byte crossover."""
import json,statistics,sys,tempfile,time
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-paired-streamed-row-cost-v1"))
from cost import dense_dot,dpin,dense,encode,pin,intersect
def packet():
    n=768;rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        a=Path(tmp)/"a";b=Path(tmp)/"b";sa=Path(tmp)/"sa";sb=Path(tmp)/"sb"
        for k in (64,380,381,382):
            for overlap in ("same","disjoint"):
                ar=dense(n,[(i,.5) for i in range(k)]);start=0 if overlap=="same" else n-k
                br=dense(n,[(start+i,.25) for i in range(k)]);aw=encode(ar,n);bw=encode(br,n)
                a.write_bytes(ar);b.write_bytes(br);sa.write_bytes(aw);sb.write_bytes(bw)
                args=(a,"a",dpin("a",n,ar),b,"b",dpin("b",n,br),n);sargs=(sa,"a",pin("a",aw),sb,"b",pin("b",bw),n)
                times={"dense":[],"sparse":[]};matches=k if overlap=="same" else 0
                for order in [("dense","sparse"),("sparse","dense"),("dense","sparse")]:
                    for kind in order:
                        t=time.perf_counter_ns();got=dense_dot(*args) if kind=="dense" else intersect(*sargs);times[kind].append(time.perf_counter_ns()-t)
                        assert got and got[:2]==(F(matches,8),matches)
                rows.append(dict(width=n,nonzero_each=k,overlap=overlap,matches=matches,exact_dot=str(F(matches,8)),dense_read_bytes=4*n,sparse_read_bytes=len(aw)+len(bw),sparse_bytes_smaller=len(aw)+len(bw)<4*n,dense_median_ns=statistics.median(times["dense"]),sparse_median_ns=statistics.median(times["sparse"])))
    for i in range(0,len(rows),2):
        assert rows[i]["sparse_read_bytes"]==rows[i+1]["sparse_read_bytes"]
    assert [(r["nonzero_each"],r["sparse_read_bytes"]) for r in rows[::2]]==[(64,536),(380,3064),(381,3072),(382,3080)]
    return dict(evidence_class="ACTUAL_HOST_STREAMED_OVERLAP_CROSSOVER",rows=rows,exact_byte_crossover_nonzero_each=381,three_alternating_pairs=True,cache_uncontrolled=True,no_native_or_model_inference=True)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
