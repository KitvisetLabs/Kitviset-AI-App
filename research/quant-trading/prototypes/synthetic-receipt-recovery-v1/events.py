import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
STATE={"scope":"TOY","epoch":9,"seen":["a","b"],"receipt":"prior"}
D={"scope":"TOY","action":"recover","prior":pin(STATE),"next_epoch":10,"seen":["a","b"],"receipt":"prior"}
def recover(state,d,expected):
    if d.get("scope")!="TOY":return "scope-hold",state
    if d.get("action")!="recover":return "action-hold",state
    if d.get("prior")!=pin(state):return "prior-hold",state
    if d.get("next_epoch")!=state["epoch"]+1:return "epoch-hold",state
    if d.get("seen")!=state["seen"] or d.get("receipt")!=state["receipt"]:return "history-hold",state
    if pin(d)!=expected:return "declaration-hold",state
    return "accepted",dict(state,epoch=d["next_epoch"])
def packet():
    exp=pin(D);ok,updated=recover(STATE,D,exp);assert ok=="accepted"
    rows=[]
    for name,state,d,want in [("valid",STATE,D,"accepted"),("replay",updated,D,"prior-hold"),("stale",STATE,dict(D,next_epoch=9),"epoch-hold"),("clear_seen",STATE,dict(D,seen=[]),"history-hold"),("change_receipt",STATE,dict(D,receipt="new"),"history-hold"),("live",STATE,dict(D,scope="LIVE"),"scope-hold"),("reset",STATE,dict(D,action="reset"),"action-hold"),("extra",STATE,dict(D,extra=True),"declaration-hold")]:
        got,new=recover(state,d,exp);assert got==want
        assert new==state if got!="accepted" else new["seen"]==state["seen"]
        rows.append(dict(case=name,result=got,epoch_before=state["epoch"],epoch_after=new["epoch"],history_count=len(new["seen"]),state_unchanged=new==state))
    return dict(evidence_class="ACTUAL_HOST_KIT_RECEIPT_RECOVERY",rows=rows,market_data_access=False,broker_connection=False,orders_submitted=0,real_money=False,actual_model_runs=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
