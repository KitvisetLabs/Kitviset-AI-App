#!/usr/bin/env python3
"""Candidate planning evidence, never model bytes or actual device measurements."""
import copy,hashlib,importlib.util,json
from pathlib import Path
def load(p,name):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def packet(root):
    read=lambda p:json.loads(p.read_text())
    v1=load(root/"validate.py","v1");v2=load(root.parent/"offline-mvp-lifecycle-v2/validate.py","v2")
    schema=read(root/"mobile-benchmark.schema.json");m=read(root/"qwen3-candidate-source-2026-12-29.json")
    p=read(root/"planned-qwen3-record.json");life=read(root.parent/"offline-mvp-lifecycle-v2/planned-qwen3-lifecycle-record.json")
    raw=(root/"thai-smoke-prompts-v1.json").read_bytes();prompts=json.loads(raw);digest=hashlib.sha256(raw).hexdigest()
    def check_record(r):
        v1.validate(schema,r)
        if not (r["status"]=="planned" and r["model"]["verified_hash"] is None and all(x is None for x in r["device"].values())
                and r["runtime"]["backend"] is None and r["runtime"]["build_reference"] is None
                and r["test"]["network_mode"]=="unknown" and r["test"]["capture_artifact"] is None
                and r["model"]["sha256"]==m["publisher_sha256"] and r["model"]["size_bytes"]==m["publisher_size_bytes"]
                and r["test"]["prompt_set_sha256"] in (None,digest)):
            raise ValueError("candidate invented verification or inconsistent metadata")
    check_record(p);v2.validate(v1.validate,schema,life)
    assert life["benchmark_record"]==p and all(x["status"]=="not_tested" for x in life["operations"].values())
    assert len(prompts["cases"])==4 and all(x["actual"] is None for x in prompts["cases"])
    assert m["downloaded"] is m["byte_verified"] is m["redistributed"] is False and m["physical_device_runs"]==0
    negatives=[]
    for section,key,val in (("model","verified_hash",True),("model","sha256","0"*64),("device","device_model","invented"),
                            ("test","network_mode","offline_verified"),("metrics","load_ms",1),("test","prompt_set_sha256","0"*64)):
        x=copy.deepcopy(p);x[section][key]=val
        try:check_record(x)
        except Exception:negatives.append(section+"."+key)
        else:raise AssertionError("false promotion accepted")
    return {"evidence_class":"PLANNED_CANDIDATE_SCHEMA_AND_SOURCE_METADATA_CONTROL","valid_planned_records":2,
        "negative_controls":negatives,"smoke_prompt_cases":len(prompts["cases"]),"prompt_set_sha256":digest,
        "publisher_size_bytes":m["publisher_size_bytes"],"model_bytes_downloaded":False,"model_byte_hash_verified":False,
        "physical_device_runs":0}
if __name__=="__main__":print(json.dumps(packet(Path(__file__).resolve().parent),indent=2))
