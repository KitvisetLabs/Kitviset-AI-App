import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
START={"scope":"TOY","id":"b0","sequence":0,"timestamp":100,"previous":"GENESIS","payload":"fixture"}
def next_row(last,i):return {"scope":"TOY","id":"b"+str(i),"sequence":i,"timestamp":100+i,"previous":pin(last),"payload":"fixture "+str(i)}
A=next_row(START,1);B=next_row(A,2);EXPECTED=[pin(A),pin(B)]
def apply_batch(batch,expected,initial):
    # All changes are local candidate state; release only after full batch acceptance.
    last=initial;seen={initial["id"]}
    if len(batch)!=len(expected):return "length",initial
    for row,exp in zip(batch,expected):
        if row.keys()!=START.keys() or row["scope"]!="TOY":return "scope",initial
        if row["id"] in seen:return "duplicate",initial
        if type(row["sequence"]) is not int or row["sequence"]!=last["sequence"]+1:return "sequence",initial
        if type(row["timestamp"]) is not int or row["timestamp"]<=last["timestamp"]:return "timestamp",initial
        if row["previous"]!=pin(last):return "predecessor",initial
        if pin(row)!=exp:return "expected-pin",initial
        seen.add(row["id"]);last=row
    return "accepted",last
def packet():
    cases=[("base",[A,B],"accepted"),("short",[A],"length"),("replay",[A,A],"duplicate"),("reversed",[B,A],"sequence"),("late_wrong_pin",[A,{**B,"payload":"other"}],"expected-pin"),("late_wrong_prior",[A,{**B,"previous":"GENESIS"}],"predecessor"),("late_wrong_time",[A,{**B,"timestamp":101}],"timestamp"),("live_scope",[A,{**B,"scope":"LIVE"}],"scope")]
    rows=[]
    for label,batch,expect in cases:
        result,last=apply_batch(batch,EXPECTED,START);assert result==expect
        assert last==(B if result=="accepted" else START)
        rows.append(dict(case=label,result=result,state_after=pin(last),state_unchanged=result!="accepted"))
    return dict(evidence_class="ACTUAL_HOST_KIT_ATOMIC_RECEIPT_BATCH",rows=rows,initial_state_pin=pin(START),expected_final_pin=pin(B),market_data_access=False,broker_connection=False,orders_submitted=0,real_money=False,actual_model_runs=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
