#!/usr/bin/env python3
"""Independent synthetic route-basis and tariff exclusivity controls."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"typed-quote-fulfillment-v1"))
from fulfillment import evaluate
def strict(req,price,terms,g):
    sub,total,why=evaluate(req,price,terms,g)
    if sub is None or total is None:return sub,total,why
    fee=terms.get("fee_status")
    if fee=="per-distance":
        if "minor" in terms:return sub,None,"conflicting fixed and distance tariffs"
        if req.get("route_basis") not in ("single-leg","whole-route") or req.get("route_basis")!=terms.get("route_basis"):
            return sub,None,"route basis missing/mismatched"
    elif any(k in terms for k in ("minor_per_distance","distance_unit","route_basis")):
        return sub,None,"unused distance tariff conflicts"
    return sub,total,why
def packet():
    r=dict(subject="fixture-object",unit="fixture-unit",currency="TEST",quantity=2,fulfillment="separate-delivery",distance=7,distance_unit="fixture-distance",route_basis="single-leg")
    p=dict(subject=r["subject"],unit=r["unit"],currency="TEST",minor_per_unit=47,generation=5,price_status="fixed")
    common=dict(subject=r["subject"],currency="TEST",generation=5,mode="separate-delivery")
    dist={**common,"fee_status":"per-distance","minor_per_distance":13,"distance_unit":"fixture-distance","route_basis":"single-leg"}
    fixed={**common,"fee_status":"fixed","minor":31}
    cases=[
      ("distance-exact",r,dist,(94,185),(94,185)),
      ("whole-route-matched",{**r,"route_basis":"whole-route"},{**dist,"route_basis":"whole-route"},(94,185),(94,185)),
      ("route-mismatch",r,{**dist,"route_basis":"whole-route"},(94,185),(94,None)),
      ("route-missing",{k:v for k,v in r.items() if k!="route_basis"},dist,(94,185),(94,None)),
      ("dual-tariff",r,{**dist,"minor":31},(94,185),(94,None)),
      ("fixed-exact",r,fixed,(94,125),(94,125)),
      ("fixed-extra-rate",r,{**fixed,"minor_per_distance":13},(94,125),(94,None)),
      ("pickup-extra-rate",{**r,"fulfillment":"pickup"},{**common,"mode":"pickup","fee_status":"none","minor_per_distance":13},(94,94),(94,None)),
      ("included-extra-rate",{**r,"fulfillment":"included-shipping"},{**common,"mode":"included-shipping","fee_status":"included","distance_unit":"fixture-distance"},(94,94),(94,None)),
    ]
    rows=[]
    for label,req,terms,old_want,new_want in cases:
        old=evaluate(req,p,terms,5);new=strict(req,p,terms,5)
        assert old[:2]==old_want and new[:2]==new_want
        rows.append(dict(case=label,prior_subtotal_minor=old[0],prior_total_minor=old[1],strict_subtotal_minor=new[0],strict_total_minor=new[1],reason=new[2],real_quote_authorized=False))
    return dict(evidence_class="ACTUAL_HOST_TYPED_QUOTE_ROUTE_BASIS",rows=rows,fictional_currency="TEST",actual_shop_inputs=0,actual_model_inference=0,native_devices=0,real_funds=0,private_records=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
