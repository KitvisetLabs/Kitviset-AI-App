#!/usr/bin/env python3
"""Local-only accepted-output/task contract; no native runtime executed."""
import json
def gate(task,offer):
    if offer["route"]!="local":return "deny-remote-route"
    if task["mode"]!=offer["mode"]:return "deny-output-mismatch"
    if not offer["quality_checked"]:return "blocked-quality-unknown"
    if type(offer["peak_bytes"]) is not int or type(task["cap_bytes"]) is not int:return "blocked-memory-unknown"
    if offer["peak_bytes"]>task["cap_bytes"]:return "deny-memory-budget"
    if offer["actual_native_device"] is not True:return "host-fixture-only"
    # Even native metadata cannot be self-asserted by host fixture.
    return "blocked-native-evidence-not-attested"
def packet():
    cap=64*1024*1024;task={"mode":"one-witness","cap_bytes":cap}
    good={"route":"local","mode":"one-witness","quality_checked":True,"peak_bytes":cap,"actual_native_device":False}
    rows=[]
    scenarios=[("matched fixture",{}, "host-fixture-only"),
               ("same score but all-optima substituted",{"mode":"all-optima"},"deny-output-mismatch"),
               ("remote QPU fallback",{"route":"quantum-cloud"},"deny-remote-route"),
               ("remote cheap API",{"route":"cloud-model"},"deny-remote-route"),
               ("unknown quality",{"quality_checked":False},"blocked-quality-unknown"),
               ("unknown measured peak",{"peak_bytes":None},"blocked-memory-unknown"),
               ("over budget one byte",{"peak_bytes":cap+1},"deny-memory-budget"),
               ("claimed native without attestation",{"actual_native_device":True},"blocked-native-evidence-not-attested")]
    for label,changes,want in scenarios:
        got=gate(task,{**good,**changes});assert got==want
        rows.append({"case":label,"status":got})
    # Source fixture arithmetic, not actual phone capacity: N64 balanced clique exact count
    all_count=1832624140942590534
    packed_all_bytes=all_count*8
    assert packed_all_bytes>cap and 8<=cap
    return {"evidence_class":"ACTUAL_HOST_LOCAL_ACCEPTED_OUTPUT_BUDGET_CONTRACT","rows":rows,
            "synthetic_cap_bytes":cap,"n64_packed_one_witness_min_bytes":8,"n64_packed_all_optima_bytes":packed_all_bytes,
            "physical_devices":0,"actual_model_runs":0,"qpu_runs":0,"native_peak_bytes":None,"native_admitted":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
