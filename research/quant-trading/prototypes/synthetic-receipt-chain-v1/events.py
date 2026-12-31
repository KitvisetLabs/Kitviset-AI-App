import json,hashlib
# Synthetic offline receipt chain; not market data.
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
START={"scope":"TOY","id":"fixture-01","sequence":7,"timestamp":100,"previous":"GENESIS","payload":"synthetic metadata"}
NEXT={"scope":"TOY","id":"fixture-02","sequence":8,"timestamp":101,"previous":pin(START),"payload":"synthetic metadata next"}
def admit(row,expected,last,seen):
    if row.keys()!=NEXT.keys():return "schema"
    if row["scope"]!="TOY":return "scope"
    if row["id"] in seen:return "duplicate"
    if type(row["sequence"]) is not int or row["sequence"]!=last["sequence"]+1:return "sequence"
    if type(row["timestamp"]) is not int or row["timestamp"]<=last["timestamp"]:return "timestamp"
    if row["previous"]!=pin(last):return "predecessor"
    if pin(row)!=expected:return "expected-pin"
    return "accepted"
def packet():
    expected=pin(NEXT)
    # Independently expected pin is supplied from frozen fixture, not candidate.
    cases=[("baseline",{},set([START["id"]]),"accepted"),("duplicate",{"id":START["id"]},{START["id"]},"duplicate"),("replay",{}, {START["id"],NEXT["id"]},"duplicate"),("gap",{"sequence":9},{START["id"]},"sequence"),("same_time",{"timestamp":100},{START["id"]},"timestamp"),("wrong_prior",{"previous":"GENESIS"},{START["id"]},"predecessor"),("changed_payload",{"payload":"different"},{START["id"]},"expected-pin"),("not_toy",{"scope":"LIVE"},{START["id"]},"scope"),("schema",{"extra":1},{START["id"]},"schema")]
    rows=[]
    for name,edit,seen,expect in cases:
        row={**NEXT,**edit};gets=admit(row,expected,START,seen);assert gets==expect
        rows.append(dict(case=name,result=gets))
    return dict(evidence_class="ACTUAL_HOST_KIT_SYNTHETIC_RECEIPT_CHAIN",rows=rows,expected_pin=expected,market_data_access=False,broker_connection=False,orders_submitted=0,real_money=False,actual_model_runs=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
