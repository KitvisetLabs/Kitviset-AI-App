#!/usr/bin/env python3
"""Audit current planned MVP and existing host tests, not a release oracle."""
import hashlib
import json
from pathlib import Path
SOURCES=["docs/mobile-ai-super-app/benchmarks/offline-mvp-v1/validation-result.json","docs/mobile-ai-super-app/benchmarks/offline-mvp-lifecycle-v2/validation-result.json","docs/mobile-ai-super-app/prototypes/model-manager-lifecycle-v1/validation-result.json","docs/mobile-ai-super-app/prototypes/mini-app-policy-v1/validation-result.json","docs/mobile-ai-super-app/benchmarks/offline-mvp-lifecycle-v2/planned-lifecycle-record.json"]
def require(ok,why):
    if not ok: raise ValueError(why)
def gate(raw):
    require(len(raw)==5,"missing inputs")
    a,b,c,d,e=map(json.loads,raw)
    require(a["valid_records"]==3 and a["invalid_records_rejected"]==10 and a["physical_device_runs"]==0
            and a["physical_measurement_claim"] is False,"v1 test boundary")
    require(b["valid_record_controls"]==4 and b["valid_pair_controls"]==2 and b["invalid_controls_rejected"]==11
            and b["physical_device_runs"]==0,"v2 test boundary")
    require(len(c["positive_controls"])==8 and len(c["negative_controls_rejected"])==7
            and c["physical_devices"]==0 and c["real_model_artifacts"]==0
            and c["mobile_production_storage"] is False,"model manager boundary")
    require(len(d["positive"])==3 and len(d["negative_rejected"])==13 and d["physical_devices"]==0
            and d["network_requests"]==0 and d["actual_sandbox"] is False and d["signature_validation"] is False,
            "broker boundary")
    r=e["benchmark_record"]; o=e["operations"]; t=r["test"]; m=r["model"]; dev=r["device"]; rt=r["runtime"]
    require(r["status"]=="planned" and r["evidence_class"]=="documentation_review"
            and r["offline_gate_passed"] is None and e["device_mvp_evidence_gate_passed"] is None,
            "planned record falsely promoted")
    require(set(o)=={"app_install","model_import_to_app_storage","model_unload_without_corruption",
                    "unsupported_combo_fails_clearly"}
            and all(x=={"status":"not_tested","artifact":None,"sha256":None} for x in o.values()),
            "unverified lifecycle evidence")
    require(all(dev[k] is None for k in ("platform","device_model","soc","os_version","ram_bytes"))
            and all(m[k] is None for k in ("artifact_id","revision","sha256","verified_hash","license_url"))
            and rt["backend"] is None and rt["build_reference"] is None,"unverified device or model")
    require(t["network_mode"]=="unknown" and all(t[k] is None for k in
            ("capture_artifact","remote_inference_requests","offline_generated_text","cloud_fallback_observed",
             "cancellation_test_passed","history_delete_passed")),"unverified network/inference evidence")
    # MVP criteria are the exact nine canonical criteria, mapped to the
    # missing planned-record fields. A software control pass is not a device test.
    criteria={
      "1_install_named_device":["device.device_model","operations.app_install"],
      "2_import_model":["model.artifact_id","operations.model_import_to_app_storage"],
      "3_verify_artifact":["model.sha256","model.verified_hash"],
      "4_offline_generation":["test.offline_generated_text","test.network_mode"],
      "5_no_remote_inference":["test.capture_artifact","test.remote_inference_requests"],
      "6_cancel_unload":["test.cancellation_test_passed","operations.model_unload_without_corruption"],
      "7_delete_history":["test.history_delete_passed"],
      "8_unsupported_clear_no_cloud":["operations.unsupported_combo_fails_clearly","test.cloud_fallback_observed"],
      "9_exact_environment":["device.platform","device.os_version","runtime.backend","runtime.build_reference","model.revision"]}
    return {"evidence_class":"SNAPSHOT_MVP_EVIDENCE_DEPENDENCY_TEST","source_sha256":
            dict(zip(SOURCES,[hashlib.sha256(x.encode()).hexdigest() for x in raw])),
            "software_positive_controls_total":3+4+2+8+3,
            "software_negative_controls_total":10+11+7+13,
            "physical_device_runs":0,"criteria":{c:{"status":"NOT_TESTED","missing":p} for c,p in criteria.items()},
            "physical_mvp_ready":False,"ios_physical_feasibility_demonstrated":False,"actual_sandbox":False,
            "trading_scope":"CLARIFICATION_BLOCKED"}
def packet(raw):
    out=gate(raw); neg=[]
    controls=[("v1 device claimed",0,["physical_device_runs"],1),
      ("model production claimed",2,["mobile_production_storage"],True),
      ("sandbox claimed",3,["actual_sandbox"],True),
      ("network I/O claimed",3,["network_requests"],1),
      ("planned MVP marked passed",4,["device_mvp_evidence_gate_passed"],True),
      ("unknown remote calls altered to zero",4,["benchmark_record","test","remote_inference_requests"],0),
      ("install marked passed without artifact",4,["operations","app_install","status"],"pass"),
      ("unknown artifact hash falsified",4,["benchmark_record","model","verified_hash"],True)]
    for label,i,path,value in controls:
        changed=list(raw); obj=json.loads(changed[i]); target=obj
        for p in path[:-1]:target=target[p]
        target[path[-1]]=value; changed[i]=json.dumps(obj)
        try: gate(changed)
        except ValueError:neg.append(label);continue
        raise AssertionError(label)
    out["negative_controls_rejected"]=neg;return out
if __name__=="__main__":
    root=Path(__file__).resolve().parents[4]
    print(json.dumps(packet([(root/x).read_text() for x in SOURCES]),indent=2))
