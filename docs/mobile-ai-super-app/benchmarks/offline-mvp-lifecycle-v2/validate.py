#!/usr/bin/env python3
"""Extend v1 benchmark with explicit MVP lifecycle evidence; no physical attestation."""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import re

REQUIRED_OPS = {"app_install","model_import_to_app_storage","model_unload_without_corruption","unsupported_combo_fails_clearly"}
DIGEST = re.compile(r"^[a-f0-9]{64}$")


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def validate(v1_validate, v1_schema, record):
    required={"schema_version","record_id","benchmark_record","operations","device_mvp_evidence_gate_passed","scope","blockers"}
    require(set(record)==required and record["schema_version"]=="2.0.0","wrong lifecycle contract")
    require(type(record["record_id"]) is str and bool(record["record_id"]) and type(record["scope"]) is str and bool(record["scope"]) and type(record["blockers"]) is list and all(type(x) is str for x in record["blockers"]), "invalid record metadata")
    b=record["benchmark_record"]; v1_validate(v1_schema,b)
    ops=record["operations"]
    require(set(ops)==REQUIRED_OPS,"missing or unexpected operation")
    for name,e in ops.items():
        require(set(e)=={"status","artifact","sha256"},"wrong evidence fields")
        status=e["status"]
        require(status in ("not_tested","passed","failed"),"unknown operation status")
        if status=="not_tested":
            require(e["artifact"] is None and e["sha256"] is None,"untested operation cannot claim evidence")
        else:
            require(type(e["artifact"]) is str and bool(e["artifact"].strip()) and type(e["sha256"]) is str and DIGEST.fullmatch(e["sha256"]) is not None,"tested operation requires artifact and digest")
    gate=record["device_mvp_evidence_gate_passed"]
    if b["status"]!="measured":
        require(all(e["status"]=="not_tested" for e in ops.values()) and gate is None,"planning cannot claim device acceptance")
        return
    criteria=b["offline_gate_passed"] is True and all(e["status"]=="passed" for e in ops.values())
    require(type(gate) is bool and gate==criteria,"lifecycle gate disagrees with recorded evidence")


def paired_review(v1_validate, schema, android, ios):
    """Data contract only: evidence ready for human review, not release approval."""
    validate(v1_validate,schema,android);validate(v1_validate,schema,ios)
    a,i=android["benchmark_record"],ios["benchmark_record"]
    if any(b["status"]!="measured" for b in (a,i)):
        return {"both_platform_paths_measured":False,"at_least_one_device_gate_passed":False,"ready_for_mvp_review":False}
    require(a["device"]["platform"]=="Android" and i["device"]["platform"]=="iOS","wrong paired platform records")
    require(android["record_id"]!=ios["record_id"],"duplicate device record")
    # A measured iOS failure is evidence of feasibility testing, not iOS support.
    one=android["device_mvp_evidence_gate_passed"] or ios["device_mvp_evidence_gate_passed"]
    return {"both_platform_paths_measured":True,"at_least_one_device_gate_passed":one,"ready_for_mvp_review":one}


def self_test(v1_validate,schema,planned):
    # Synthetic values used exclusively inside tests; no actual device result.
    validate(v1_validate,schema,planned)
    a=deepcopy(planned); a["record_id"]="SYNTHETIC-ANDROID"
    b=a["benchmark_record"];b.update(status="measured", evidence_class="device_measurement",offline_gate_passed=True)
    b["device"]=dict(platform="Android",device_model="SYNTHETIC",soc="SYNTHETIC",os_version="SYNTHETIC",ram_bytes=1,available_storage_before_bytes=1,available_storage_after_bytes=1)
    b["runtime"]=dict(name="SYNTHETIC",revision="SYNTHETIC",backend="SYNTHETIC",build_reference="SYNTHETIC",license_url="SYNTHETIC")
    b["model"]=dict(artifact_id="SYNTHETIC",revision="SYNTHETIC",sha256="a"*64,format="SYNTHETIC",quantization="SYNTHETIC",license_url="SYNTHETIC",size_bytes=1,verified_hash=True)
    b["test"]=dict(prompt_set_sha256="b"*64,generation_settings={"seed":1},repetitions=1,network_mode="offline_verified",capture_method="SYNTHETIC",capture_artifact="SYNTHETIC",remote_inference_requests=0,offline_generated_text=True,cloud_fallback_observed=False,cancellation_test_passed=True,history_delete_passed=True)
    b["metrics"]=dict(load_ms=1,time_to_first_token_ms=1,tokens_per_second=1,peak_ram_bytes=1,cancellation_latency_ms=1,battery_change_pct=None,peak_temperature_celsius=None,end_to_end_latency_ms=1)
    a["operations"]={k:{"status":"passed","artifact":"SYNTHETIC:"+k,"sha256":"c"*64} for k in REQUIRED_OPS}
    a["device_mvp_evidence_gate_passed"]=True
    validate(v1_validate,schema,a)
    failed=deepcopy(a);failed["operations"]["model_unload_without_corruption"]["status"]="failed";failed["device_mvp_evidence_gate_passed"]=False
    validate(v1_validate,schema,failed)
    ios=deepcopy(failed);ios["record_id"]="SYNTHETIC-IOS";ios["benchmark_record"]["device"]["platform"]="iOS"
    validate(v1_validate,schema,ios)
    require(paired_review(v1_validate,schema,a,ios)["ready_for_mvp_review"] is True,"paired evidence test")
    require(paired_review(v1_validate,schema,planned,ios)["ready_for_mvp_review"] is False,"unmeasured path")
    negatives=[]
    def variant(original, path, key, value):
        r=deepcopy(original);q=r
        for k in path:q=q[k]
        q[key]=value
        return r
    negatives.extend([
      variant(planned,(),"device_mvp_evidence_gate_passed",True),
      variant(planned,("operations","app_install"),"status","passed"),
      variant(a,("operations","app_install"),"artifact",None),
      variant(a,("operations","model_import_to_app_storage"),"sha256","bad"),
      variant(a,("operations","model_unload_without_corruption"),"status","failed"),
      variant(a,("operations","unsupported_combo_fails_clearly"),"status","failed"),
      variant(a,(),"device_mvp_evidence_gate_passed",False),
      variant(a,("benchmark_record","test"),"remote_inference_requests",1),
      variant(a,("benchmark_record","model"),"verified_hash",False),
    ])
    missing=deepcopy(a);missing["operations"].pop("app_install");negatives.append(missing)
    for r in negatives:
        try:validate(v1_validate,schema,r)
        except Exception as e:
            from jsonschema import ValidationError
            if isinstance(e,(ValueError,ValidationError)):continue
            raise
        raise AssertionError("negative control accepted")
    try:paired_review(v1_validate,schema,a,a)
    except ValueError:pass
    else:raise AssertionError("duplicate or wrong pair accepted")
    return {"valid_record_controls":4,"valid_pair_controls":2,"invalid_controls_rejected":len(negatives)+1,"physical_device_runs":0}


def main():
    directory=Path(__file__).resolve().parent
    v1=directory.parent/"offline-mvp-v1"
    spec=importlib.util.spec_from_file_location("offline_v1",v1/"validate.py")
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    schema=json.loads((v1/"mobile-benchmark.schema.json").read_text())
    parser=argparse.ArgumentParser()
    parser.add_argument("--record",type=Path,default=directory/"planned-lifecycle-record.json")
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args();record=json.loads(args.record.read_text())
    validate(module.validate,schema,record)
    print("VALID lifecycle record; gate:",record["device_mvp_evidence_gate_passed"])
    if args.self_test:
        print(json.dumps(self_test(module.validate,schema,json.loads((directory/"planned-lifecycle-record.json").read_text())),indent=2))


if __name__=="__main__":
    main()
