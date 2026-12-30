#!/usr/bin/env python3
"""Wholly synthetic fulfillment and volatile price status; no merchant inputs."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"typed-quote-consistency-v1"))
from consistency import strict
def evaluate(req,price,terms,g):
    if price.get("price_status")!="fixed":return None,None,"price must be checked"
    subtotal,_,reason=strict(req,price,None,g)
    if subtotal is None:return None,None,reason
    if terms is None:return subtotal,None,"fulfillment evidence unknown"
    if terms.get("mode")!=req.get("fulfillment") or terms.get("subject")!=req["subject"] or terms.get("currency")!=req["currency"] or type(terms.get("generation")) is not int or terms["generation"]!=g:
        return subtotal,None,"fulfillment scope mismatch"
    mode=terms["mode"]
    if mode=="pickup":
        if terms.get("fee_status")=="none" and "minor" not in terms:return subtotal,subtotal,"synthetic pickup"
    elif mode=="included-shipping":
        if terms.get("fee_status")=="included" and ("minor" not in terms or type(terms["minor"]) is int and terms["minor"]==0):return subtotal,subtotal,"synthetic included shipping"
    elif mode=="separate-delivery":
        if terms.get("fee_status")=="fixed":
            extra=terms.get("minor")
            if type(extra) is int and extra>=0:return subtotal,subtotal+extra,"synthetic separate fixed"
        if terms.get("fee_status")=="per-distance":
            distance=req.get("distance");rate=terms.get("minor_per_distance")
            if req.get("distance_unit")==terms.get("distance_unit")=="fixture-distance" and type(distance) is int and distance>=0 and type(rate) is int and rate>=0:
                return subtotal,subtotal+distance*rate,"synthetic separate distance rate"
    return subtotal,None,"fulfillment fee unknown/contradictory"
def packet():
    r=dict(subject="synthetic-item",unit="fixture-unit",currency="TEST",quantity=4,fulfillment="pickup")
    p=dict(subject=r["subject"],unit=r["unit"],currency="TEST",minor_per_unit=83,generation=7,price_status="fixed")
    base=dict(subject=r["subject"],currency="TEST",generation=7)
    pickup={**base,"mode":"pickup","fee_status":"none"}
    ship={**base,"mode":"included-shipping","fee_status":"included"}
    fixed={**base,"mode":"separate-delivery","fee_status":"fixed","minor":29}
    dist={**base,"mode":"separate-delivery","fee_status":"per-distance","minor_per_distance":11,"distance_unit":"fixture-distance"}
    cases=[
       ("pickup",r,p,pickup,(332,332)),
       ("pickup-unknown",r,p,None,(332,None)),
       ("included",{**r,"fulfillment":"included-shipping"},p,ship,(332,332)),
       ("included-conflict",{**r,"fulfillment":"included-shipping"},p,{**ship,"minor":29},(332,None)),
       ("separate-fixed",{**r,"fulfillment":"separate-delivery"},p,fixed,(332,361)),
       ("separate-distance",{**r,"fulfillment":"separate-delivery","distance":6,"distance_unit":"fixture-distance"},p,dist,(332,398)),
       ("missing-distance",{**r,"fulfillment":"separate-delivery"},p,dist,(332,None)),
       ("wrong-distance-unit",{**r,"fulfillment":"separate-delivery","distance":6,"distance_unit":"other"},p,dist,(332,None)),
       ("wrong-mode",r,p,ship,(332,None)),
       ("volatile-price",r,{**p,"price_status":"volatile"},pickup,(None,None)),
       ("phone-check-price",r,{**p,"price_status":"phone-check"},pickup,(None,None)),
       ("unknown-price",r,{**p,"price_status":"unknown"},pickup,(None,None)),
       ("phone-check-delivery",{**r,"fulfillment":"separate-delivery"},p,{**fixed,"fee_status":"phone-check"},(332,None)),
    ]
    rows=[]
    for name,req,price,terms,want in cases:
        sub,total,why=evaluate(req,price,terms,7);assert (sub,total)==want
        rows.append(dict(case=name,synthetic_subtotal_minor=sub,synthetic_total_minor=total,reason=why,real_quote_authorized=False))
    return dict(evidence_class="ACTUAL_HOST_TYPED_QUOTE_FULFILLMENT",rows=rows,fictional_currency="TEST",invented_units=True,actual_shop_inputs=0,actual_model_inference=0,native_devices=0,real_funds=0,private_records=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
