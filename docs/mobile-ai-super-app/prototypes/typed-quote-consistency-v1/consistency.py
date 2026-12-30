#!/usr/bin/env python3
"""Falsify ambiguous typed quote records and require exact scope fields."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"typed-synthetic-quote-v1"))
from quote import quote as old
def strict(r,p,d,g):
    if type(g) is not int or g<1 or type(p.get("generation")) is not int:return None,None,"invalid generation type"
    if any(not isinstance(r.get(k),str) or not r[k] or not isinstance(p.get(k),str) or not p[k] for k in ("subject","unit","currency")):return None,None,"missing exact scope"
    subtotal,total,why=old(r,p,d,g)
    if subtotal is None or d is None:return subtotal,total,why
    if type(d.get("generation")) is not int:return subtotal,None,"invalid delivery generation type"
    if d.get("kind")=="included" and "minor" in d and (type(d["minor"]) is not int or d["minor"]!=0):return subtotal,None,"contradictory included amount"
    return subtotal,total,why
def packet():
    r=dict(subject="fixture-item",unit="piece",currency="TEST",quantity=3)
    p=dict(subject="fixture-item",unit="piece",currency="TEST",minor_per_unit=175,generation=2)
    d=dict(subject="fixture-item",currency="TEST",generation=2,kind="fixed",minor=40)
    included={k:v for k,v in d.items() if k!="minor"};included["kind"]="included"
    cases=[
      ("fixed",r,p,d,2,(525,565),(525,565)),
      ("included-without-amount",r,p,included,2,(525,525),(525,525)),
      ("included-explicit-zero",r,p,{**included,"minor":0},2,(525,525),(525,525)),
      ("included-positive-conflict",r,p,{**included,"minor":40},2,(525,525),(525,None)),
      ("included-unknown-amount",r,p,{**included,"minor":None},2,(525,525),(525,None)),
      ("bool-price-generation",r,{**p,"generation":True},{**d,"generation":1},1,(525,565),(None,None)),
      ("bool-delivery-generation",r,{**p,"generation":1},{**d,"generation":True},1,(525,565),(525,None)),
      ("both-currency-missing",{**r,"currency":None},{**p,"currency":None},{**d,"currency":None},2,(525,565),(None,None)),
    ]
    rows=[]
    for label,req,price,delivery,g,wold,wnew in cases:
        a=old(req,price,delivery,g);b=strict(req,price,delivery,g)
        assert a[:2]==wold and b[:2]==wnew
        rows.append(dict(case=label,prior_subtotal_minor=a[0],prior_total_minor=a[1],strict_subtotal_minor=b[0],strict_total_minor=b[1],reason=b[2],real_quote_authorized=False))
    return dict(evidence_class="ACTUAL_HOST_TYPED_QUOTE_CONSISTENCY",rows=rows,fictional_currency="TEST",actual_model_inference=0,native_devices=0,real_funds=0,private_records=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
