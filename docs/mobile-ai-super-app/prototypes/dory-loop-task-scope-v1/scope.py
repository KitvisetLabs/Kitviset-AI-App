#!/usr/bin/env python3
"""Same provider aggregate output ratio can hide opposite task-local work outcomes."""
import json
from fractions import Fraction as F
# Synthetic per-task allocations ONLY. Equal baseline 100 output tokens; not model measurements.
PROMPTS={"short":5,"long":50}
ALLOC={"scenario-A":{"short":40,"long":92},"scenario-B":{"short":92,"long":40}}
def packet():
    rows=[];aggregate=[]
    for scenario,outs in ALLOC.items():
        total1=total2=0
        for task,prompt in PROMPTS.items():
            base=52*(prompt+100);new=76*(prompt+outs[task]);total1+=base;total2+=new
            rows.append(dict(scenario=scenario,task=task,synthetic_prompt_tokens=prompt,synthetic_baseline_output_tokens=100,synthetic_two_loop_output_tokens=outs[task],uniform_layer_work_ratio=str(F(new,base)),proxy_less_than_one=new<base,success_probability_ratio_needed_to_reduce_proxy_cost_per_success=str(F(new,base)),actual_success_probability=None,actual_cost_per_success=None))
        assert F(sum(outs.values()),200)==F(33,50)
        aggregate.append(dict(scenario=scenario,aggregate_output_ratio="33/50",aggregate_uniform_layer_work_ratio=str(F(total2,total1))))
    assert aggregate[0]["aggregate_uniform_layer_work_ratio"]==aggregate[1]["aggregate_uniform_layer_work_ratio"]
    a,b,c,d=rows
    assert a["proxy_less_than_one"] and not b["proxy_less_than_one"] and not c["proxy_less_than_one"] and d["proxy_less_than_one"]
    return dict(evidence_class="ACTUAL_HOST_DORY_LOOP_TASK_SCOPE",rows=rows,aggregate=aggregate,provider_aggregate_two_loop_ratio_reference="33/50",synthetic_task_allocations=True,equal_layer_cost_assumption=True,actual_model_inference=0,native_devices=0,weights_downloaded=0,actual_cost_per_success_known=False)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
