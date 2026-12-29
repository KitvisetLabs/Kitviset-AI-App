#!/usr/bin/env python3
"""Local accepted task evidence identity, host-only synthetic receipts."""
import hashlib,json
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def gate(task,receipt,probe):
    if receipt.get("task_sha256")!=digest(task):return "wrong-task"
    if receipt.get("runtime_sha256")!=task["runtime_sha256"]:return "wrong-runtime"
    if receipt.get("output_sha256")!=digest(probe["output"]):return "wrong-output"
    if receipt.get("probe_sha256")!=digest(probe):return "wrong-probe"
    if probe["route"]!="local":return "deny-remote-route"
    if probe["quality"]!="accepted":return "blocked-quality"
    if type(probe["peak_bytes"]) is not int:return "blocked-peak"
    if probe["peak_bytes"]>task["cap_bytes"]:return "over-cap"
    return "host-only-no-native-proof"
def packet():
    task={"mode":"one-witness","runtime_sha256":"a"*64,"cap_bytes":1024,"task_id":"fixture-r1"}
    probe={"output":"0101","route":"local","quality":"accepted","peak_bytes":1024,"device_class":"host"}
    def bind(t,p):return {"task_sha256":digest(t),"runtime_sha256":t["runtime_sha256"],"output_sha256":digest(p["output"]),"probe_sha256":digest(p)}
    good=bind(task,probe);rows=[]
    def chk(label,t,r,p,want):
        got=gate(t,r,p);assert got==want,(label,got);rows.append({"case":label,"status":got})
    chk("valid host identity",task,good,probe,"host-only-no-native-proof")
    chk("same output renamed task",{**task,"task_id":"other"},good,probe,"wrong-task")
    chk("same task different runtime",task,{**good,"runtime_sha256":"b"*64},probe,"wrong-runtime")
    chk("different output",task,good,{**probe,"output":"1010"},"wrong-output")
    chk("peak copied from another probe",task,good,{**probe,"peak_bytes":1000},"wrong-probe")
    for label,changes,want in [("remote rebound",{"route":"cloud"},"deny-remote-route"),("quality failure rebound",{"quality":"failed"},"blocked-quality"),
            ("unknown peak rebound",{"peak_bytes":None},"blocked-peak"),("one byte over cap rebound",{"peak_bytes":1025},"over-cap"),
            ("self-labeled native rebound",{"device_class":"native"},"host-only-no-native-proof")]:
        p={**probe,**changes};chk(label,task,bind(task,p),p,want)
    return {"evidence_class":"ACTUAL_HOST_LOCAL_TASK_PROBE_BINDING_CONTROL","rows":rows,"native_devices":0,
            "actual_model_runs":0,"authenticated_external_receipt":False,"native_admitted":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
