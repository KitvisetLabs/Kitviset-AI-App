#!/usr/bin/env python3
"""Nominal logical-weight arithmetic, not actual model bytes or device capacity."""
import json
from fractions import Fraction
B=10**9
# Card observations; uniform precision scenarios intentionally simplify mixed storage.
MODELS=[("Qwen4-35B-A3B-FP8",35,3,20,2,8),("Nemotron-3.5-Super-VL-120B-A12B-BF16",120,12,0,0,16),("Nemotron-3.5-Super-VL-120B-A12B-NVFP4",120,12,0,0,4)]
def bytes_at(params,bits):return int(Fraction(params*B*bits,8))
def packet():
    rows=[]
    for name,total,active,embedding,mtp,bits in MODELS:
        for cap in (8*B,16*B,64*B):
            active_est=bytes_at(active,bits);total_est=bytes_at(total,bits);expanded=bytes_at(total+embedding+mtp,bits)
            rows.append(dict(model=name,cap_synthetic_bytes=cap,uniform_precision_bits=bits,active_only_bytes=active_est,total_core_bytes=total_est,core_plus_explicit_card_extras_bytes=expanded,active_only_fits=active_est<=cap,core_fits=total_est<=cap,core_plus_extras_fits=expanded<=cap,actual_device_eligible=False))
    assert any(r["active_only_fits"] and not r["core_fits"] for r in rows)
    assert all(not r["actual_device_eligible"] for r in rows)
    return dict(evidence_class="ACTUAL_HOST_NOMINAL_MODEL_BUDGET_ARITHMETIC",rows=rows,small_candidate=dict(model="Qwen3-0.6B-Q4_K_M",publisher_size_label="397 MB",actual_bytes_verified=None,device_eligible=False),actual_device_capacity=None,actual_runtime_memory=None,weights_downloaded=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
