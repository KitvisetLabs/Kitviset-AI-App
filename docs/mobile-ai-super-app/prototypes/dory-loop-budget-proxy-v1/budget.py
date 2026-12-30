#!/usr/bin/env python3
"""Source-labeled Dory loop arithmetic proxy, no model execution."""
import json
from fractions import Fraction as F
# Provider architecture: 14 input + 24 shared recurrent + 14 output layers.
# Provider average output length ratios, NOT task-specific output/accuracy.
RATIOS={1:F(1),2:F(66,100),3:F(58,100),4:F(56,100)}
def work(k,prompt_ratio):
    return (28+24*k)*(prompt_ratio+RATIOS[k])
def packet():
    rows=[]
    for k,r in RATIOS.items():
        depth=28+24*k
        for pr in (F(0),F(1,20),F(1,10),F(1,2),F(1)):
            ratio=work(k,pr)/work(1,pr)
            rows.append(dict(loops=k,layer_application_count_per_token=depth,provider_aggregate_output_ratio=str(r),synthetic_prompt_to_baseline_output_ratio=str(pr),uniform_layer_work_proxy_ratio=str(ratio),proxy_less_than_one=ratio<1,default_recurrent_cache_copies_proxy=k,last_loop_cache_copies_proxy=1,actual_latency=None,actual_memory=None,actual_device_eligible=False))
    boundary=(F(52)-76*RATIOS[2])/24
    assert boundary==F(23,300) and work(2,boundary)==work(1,boundary)
    assert work(2,F(1,20))<work(1,F(1,20)) and work(2,F(1,10))>work(1,F(1,10))
    assert all(work(k,F(0))>work(1,F(0)) for k in (3,4))
    return dict(evidence_class="ACTUAL_HOST_DORY_LOOP_BUDGET_PROXY",rows=rows,two_loop_break_even_prompt_ratio=str(boundary),vendor_data_aggregate_only=True,equal_layer_cost_assumption=True,actual_model_inference=0,native_devices=0,weights_downloaded=0,task_cost_per_success_not_computed=True)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
