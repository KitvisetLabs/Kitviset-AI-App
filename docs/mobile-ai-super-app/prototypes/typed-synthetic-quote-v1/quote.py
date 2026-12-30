#!/usr/bin/env python3
"""Typed synthetic local quote arithmetic: unknown cost is not zero."""
import copy,json
def quote(request,price,delivery,expected_generation):
    if expected_generation is None or price.get("generation")!=expected_generation:return None,None,"price freshness unavailable"
    if any(request.get(k)!=price.get(k) for k in ("subject","unit","currency")):return None,None,"price scope/units mismatch"
    qty=request.get("quantity");amount=price.get("minor_per_unit")
    if type(qty) is not int or qty<=0 or type(amount) is not int or amount<0:return None,None,"invalid exact integer input"
    subtotal=qty*amount
    if delivery is None:return subtotal,None,"delivery unknown"
    if delivery.get("generation")!=expected_generation or delivery.get("subject")!=request["subject"] or delivery.get("currency")!=request["currency"]:return subtotal,None,"delivery scope/freshness mismatch"
    kind=delivery.get("kind")
    if kind=="included":return subtotal,subtotal,"synthetic included delivery"
    if kind=="fixed":
        extra=delivery.get("minor")
        if type(extra) is int and extra>=0:return subtotal,subtotal+extra,"synthetic known fixed delivery"
    return subtotal,None,"delivery unknown or invalid"
def packet():
    req=dict(subject="fixture-item",unit="piece",currency="TEST",quantity=3)
    price=dict(subject="fixture-item",unit="piece",currency="TEST",minor_per_unit=175,generation=2)
    delivery=dict(subject="fixture-item",currency="TEST",generation=2,kind="fixed",minor=40)
    cases=[
      ("exact-fixed",req,price,delivery,2,(525,565)),
      ("explicit-included",req,price,{**delivery,"kind":"included"},2,(525,525)),
      ("unknown-delivery",req,price,None,2,(525,None)),
      ("unknown-not-zero",req,price,{**delivery,"minor":None},2,(525,None)),
      ("zero-explicit",req,price,{**delivery,"minor":0},2,(525,525)),
      ("different-currency",req,price,{**delivery,"currency":"OTHER"},2,(525,None)),
      ("price-stale",req,{**price,"generation":1},delivery,2,(None,None)),
      ("quantity-unit-mismatch",{**req,"unit":"kg"},price,delivery,2,(None,None)),
      ("quantity-bool",{**req,"quantity":True},price,delivery,2,(None,None)),
      ("unknown-freshness",req,price,delivery,None,(None,None)),
      ("separate-subject",req,price,{**delivery,"subject":"other-fixture"},2,(525,None)),
    ]
    rows=[]
    for label,r,p,d,g,expected in cases:
        sub,total,reason=quote(r,p,d,g);assert (sub,total)==expected
        rows.append(dict(case=label,synthetic_subtotal_minor=sub,synthetic_total_minor=total,reason=reason,real_quote_authorized=False))
    return dict(evidence_class="ACTUAL_HOST_TYPED_SYNTHETIC_QUOTE",rows=rows,fictional_currency="TEST",manual_generation_fixture=True,actual_model_inference=0,native_devices=0,real_funds=0,private_records=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
