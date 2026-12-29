#!/usr/bin/env python3
"""Actual host temporary sink, independently read back, fail-closed publication."""
import hashlib,json,os,platform,resource,subprocess,sys,tempfile,time,tracemalloc
from pathlib import Path
BLOCK=65536;COUNT=32
def blocks():
    for i in range(COUNT):yield bytes([i])*BLOCK
def worker(mode):
    baseline=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    expected=hashlib.sha256()
    for b in blocks():expected.update(b)
    tracemalloc.start();start=time.perf_counter_ns();total=0
    with tempfile.TemporaryDirectory() as d:
        stage=Path(d)/"staged";accepted=Path(d)/"accepted"
        seq=list(blocks()) if mode=="materialized-list" else blocks()
        with stage.open("xb") as out:
            for b in seq:out.write(b);total+=len(b)
            out.flush();os.fsync(out.fileno())
        fsync_elapsed=time.perf_counter_ns()-start;check=hashlib.sha256()
        with stage.open("rb") as inp:
            for b in iter(lambda:inp.read(BLOCK),b""):check.update(b)
        assert total==COUNT*BLOCK and check.hexdigest()==expected.hexdigest()
        if mode=="final-revoked":stage.unlink();state="denied-final-permission"
        else:os.replace(stage,accepted);state="accepted-host-fixture"
        assert not stage.exists() and accepted.exists()==(state=="accepted-host-fixture")
        elapsed=time.perf_counter_ns()-start;_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    return {"mode":mode,"state":state,"bytes":total,"sha256":check.hexdigest(),"max_chunk_bytes":BLOCK,
            "fsync_elapsed_ns":fsync_elapsed,"accepted_or_denied_elapsed_ns":elapsed,"tracemalloc_peak_python_bytes":peak,
            "process_peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"process_prior_peak_rss_kib":baseline}
def packet():
    rows=[]
    for mode in ("streaming","materialized-list","final-revoked"):
        for rep in range(3):
            result=json.loads(subprocess.check_output([sys.executable,__file__,"--worker",mode],text=True));rows.append({"rep":rep,**result})
    assert len({(x["bytes"],x["sha256"]) for x in rows})==1
    return {"evidence_class":"ACTUAL_HOST_LOCAL_OUTPUT_FILE_SINK_CONTROL","rows":rows,"python":platform.python_version(),"system":platform.system(),
            "real_user_data":0,"native_devices":0,"actual_model_runs":0,"production_permission_enforced":False,"directory_fsync":False}
if __name__=="__main__":print(json.dumps(worker(sys.argv[2]) if len(sys.argv)>1 and sys.argv[1]=="--worker" else packet(),indent=2))
