#!/usr/bin/env python3
"""Separate offline and reachable monitored local-only P0 evidence gate."""
from copy import deepcopy
import hashlib,json,re
from pathlib import Path
def require(ok,msg):
    if not ok:raise ValueError(msg)
def artifact(x):
    return isinstance(x,dict) and set(x)=={"ref","sha256"} and isinstance(x["ref"],str) and bool(x["ref"]) and isinstance(x["sha256"],str) and re.fullmatch("[a-f0-9]{64}",x["sha256"]) is not None
def validate(r):
    require(r["schema"]=="kit-offline-connected-challenge-v1","schema")
    i,o,c=r["identity"],r["offline"],r["connected"]
    require(set(i)=={"device_build","app_build_sha256","actual_model_sha256","prompt_set_sha256"},"identity")
    ob=("airplane_mode","wifi_off","mobile_data_off","bluetooth_off","tethering_off","usb_ethernet_off","route_unreachable","generated_text")
    cb=("route_reachable","monitor_positive_control","app_uid_attribution","generated_text","cloud_fallback_observed")
    require(set(o)==set(ob)|{"radio_evidence","capture"} and set(c)==set(cb)|{"app_egress_attempts","remote_inference_attempts","capture","positive_control_artifact"},"phase fields")
    if r["status"]=="planned":
        require(r["evidence_class"]=="documentation_review" and r["physical_device_runs"]==0
                and r["network_gate_passed"] is None and all(v is None for g in (i,o,c) for v in g.values()),"planned cannot claim observations")
        return None
    require(r["status"]=="measured" and r["evidence_class"]=="device_measurement" and type(r["physical_device_runs"]) is int and r["physical_device_runs"]>=2,"measurement identity")
    require(isinstance(i["device_build"],str) and i["device_build"] and all(isinstance(i[k],str) and re.fullmatch("[a-f0-9]{64}",i[k]) for k in ("app_build_sha256","actual_model_sha256","prompt_set_sha256")),"identity digests")
    require(all(type(o[k]) is bool for k in ob) and all(type(c[k]) is bool for k in cb),"explicit observations")
    require(all(type(c[k]) is int and c[k]>=0 for k in ("app_egress_attempts","remote_inference_attempts")),"attempt counts")
    require(all(artifact(v) for v in (o["radio_evidence"],o["capture"],c["capture"],c["positive_control_artifact"])),"artifact evidence")
    require(o["capture"]["ref"]!=c["capture"]["ref"] and o["capture"]["sha256"]!=c["capture"]["sha256"],"independent run captures")
    gate=all(o[k] for k in ob) and all(c[k] for k in cb if k!="cloud_fallback_observed") and not c["cloud_fallback_observed"] and c["app_egress_attempts"]==0 and c["remote_inference_attempts"]==0
    require(type(r["network_gate_passed"]) is bool and r["network_gate_passed"] is gate,"gate contradicts observations")
    return gate
def packet(root):
    p=json.loads((root/"planned-network-challenge.json").read_text());assert validate(p) is None
    # Hypothetical in-memory fixtures only; do not serialize as device evidence.
    m=deepcopy(p);m.update(status="measured",evidence_class="device_measurement",physical_device_runs=2,network_gate_passed=True)
    m["identity"]={"device_build":"SYNTHETIC","app_build_sha256":"a"*64,"actual_model_sha256":"b"*64,"prompt_set_sha256":"c"*64}
    for section in ("offline","connected"):
        for k in m[section]:
            if k in ("capture","radio_evidence","positive_control_artifact"):
                ref=section+":"+k;m[section][k]={"ref":ref,"sha256":hashlib.sha256(ref.encode()).hexdigest()}
            elif k.endswith("_attempts"):m[section][k]=0
            elif k=="cloud_fallback_observed":m[section][k]=False
            else:m[section][k]=True
    assert validate(m) is True
    failed=[]
    for section,key,val in (("offline","wifi_off",False),("offline","route_unreachable",False),
                            ("connected","route_reachable",False),("connected","monitor_positive_control",False),
                            ("connected","app_uid_attribution",False),("connected","cloud_fallback_observed",True),
                            ("connected","app_egress_attempts",1),("connected","remote_inference_attempts",1)):
        x=deepcopy(m);x[section][key]=val;x["network_gate_passed"]=False;assert validate(x) is False;failed.append(section+"."+key)
    invalid=[]
    for label,mut in (("planned promotion",lambda x:x.update(network_gate_passed=True)),
                      ("same capture",lambda x:x["connected"].update(capture=x["offline"]["capture"])),
                      ("missing positive artifact",lambda x:x["connected"].update(positive_control_artifact=None)),
                      ("false pass despite Wi-Fi",lambda x:x["offline"].update(wifi_off=False)),
                      ("unknown connected route",lambda x:x["connected"].update(route_reachable=None))):
        x=deepcopy(p if label=="planned promotion" else m);mut(x)
        try:validate(x)
        except ValueError:invalid.append(label)
        else:raise AssertionError("invalid promotion accepted")
    return {"evidence_class":"HOST_NETWORK_CHALLENGE_CONTRACT_ONLY","valid_plan":1,
        "synthetic_success_gate":1,"synthetic_failure_gate_cases":failed,"invalid_records_rejected":invalid,
        "physical_device_runs":0,"network_captures":0}
if __name__=="__main__":print(json.dumps(packet(Path(__file__).resolve().parent),indent=2))
