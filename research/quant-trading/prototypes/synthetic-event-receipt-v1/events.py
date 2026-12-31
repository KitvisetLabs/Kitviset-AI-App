import json,copy,hashlib
from decimal import Decimal,InvalidOperation
# Synthetic offline event receipt validator. No trading action or account.
BASE={"fixture":"SYNTHETIC_ONLY","event_id":"test-01","sequence":7,"timestamp":100,"price_text":"10.25","quantity_text":"2","provenance":"TOY"}
def validate(row,expected):
    try:
        if set(row)!=set(expected):return "schema"
        if row["fixture"]!="SYNTHETIC_ONLY" or row["provenance"]!="TOY":return "scope"
        if row["event_id"]!=expected["event_id"]:return "event"
        if type(row["sequence"]) is not int or row["sequence"]!=expected["sequence"]:return "sequence"
        if type(row["timestamp"]) is not int or row["timestamp"]!=expected["timestamp"]:return "timestamp"
        for k in ("price_text","quantity_text"):
            if not isinstance(row[k],str):return "type"
            v=Decimal(row[k])
            if not v.is_finite() or v<=0:return "decimal"
            if v!=Decimal(expected[k]):return "value"
        return "accepted"
    except (KeyError,InvalidOperation):return "invalid"
def packet():
    cases=[("baseline",{},"accepted"),("stale",{"timestamp":99},"timestamp"),("out_of_order",{"sequence":6},"sequence"),("wrong_event",{"event_id":"other"},"event"),("nonfinite",{"price_text":"NaN"},"decimal"),("changed_quantity",{"quantity_text":"3"},"value"),("number_not_text",{"quantity_text":2},"type"),("not_toy",{"fixture":"LIVE"},"scope"),("injected_field",{"submit":True},"schema")]
    results=[]
    for name,edit,expect in cases:
        row={**BASE,**edit};actual=validate(row,BASE);assert actual==expect
        results.append(dict(case=name,result=actual))
    return dict(evidence_class="ACTUAL_HOST_KIT_SYNTHETIC_EVENT_RECEIPT",rows=results,accepted=sum(r["result"]=="accepted" for r in results),native_devices=0,actual_model_runs=0,market_data_access=False,broker_connection=False,orders_submitted=0,real_money=False)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
