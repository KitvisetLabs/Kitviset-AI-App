import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
INITIAL={"scope":"TOY","epoch":7,"receipt":"GENESIS","seen":[]}
D={"scope":"TOY","epoch":7,"batch_id":"q-a","expected_prev":"GENESIS","payload":"toy batch"}
NEXT={"scope":"TOY","epoch":8,"batch_id":"q-b","expected_prev":pin(D),"payload":"toy next"}
def admit(decl,expected,state):
    if decl.get("scope")!="TOY":return "scope-hold",state
    if decl.get("batch_id") in state["seen"]:return "replay-hold",state
    if type(decl.get("epoch")) is not int or decl["epoch"]!=state["epoch"]:return "epoch-hold",state
    if decl.get("expected_prev")!=state["receipt"]:return "previous-hold",state
    if pin(decl)!=expected:return "declaration-hold",state
    return "accepted",{"scope":"TOY","epoch":state["epoch"]+1,"receipt":pin(decl),"seen":state["seen"]+[decl["batch_id"]]}
def packet():
    x,s1=admit(D,pin(D),INITIAL);assert x=="accepted"
    cases=[("next",NEXT,pin(NEXT),s1,"accepted"),("replay",D,pin(D),s1,"replay-hold"),("stale",{**NEXT,"epoch":7},pin(NEXT),s1,"epoch-hold"),("future",{**NEXT,"epoch":9},pin(NEXT),s1,"epoch-hold"),("wrong_previous",{**NEXT,"expected_prev":"GENESIS"},pin(NEXT),s1,"previous-hold"),("changed_payload",{**NEXT,"payload":"changed"},pin(NEXT),s1,"declaration-hold"),("live",{**NEXT,"scope":"LIVE"},pin(NEXT),s1,"scope-hold")]
    rows=[dict(case="first",result=x,epoch_after=s1["epoch"],state_unchanged=False)]
    for name,decl,exp,state,expect in cases:
        result,after=admit(decl,exp,state);assert result==expect
        assert after==state if result!="accepted" else after["epoch"]==state["epoch"]+1
        rows.append(dict(case=name,result=result,epoch_after=after["epoch"],state_unchanged=result!="accepted"))
    return dict(evidence_class="ACTUAL_HOST_KIT_RECEIPT_EPOCH",rows=rows,initial_epoch=7,market_data_access=False,broker_connection=False,orders_submitted=0,real_money=False,actual_model_runs=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
