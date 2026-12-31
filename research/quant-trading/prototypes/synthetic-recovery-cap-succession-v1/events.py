import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
STATE={"scope":"TOY","epoch":15,"counter":6,"cap":6,"seen":["a","b"],"receipt":"prior"}
NEXT=dict(STATE,epoch=16,counter=7,cap=8)
D={"scope":"TOY","prior":pin(STATE),"next":pin(NEXT),"epoch":16,"counter":7,"prior_cap":6,"new_cap":8,"history_pin":pin(STATE["seen"])}
def advance(state,d,e,next_pin,expected_caps):
    if d.get("scope")!="TOY":return "scope-hold",state
    if d.get("prior")!=pin(state):return "prior-hold",state
    if d.get("epoch")!=state["epoch"]+1:return "epoch-hold",state
    if [d.get("prior_cap"),d.get("new_cap")]!=expected_caps or d["prior_cap"]!=state["cap"]:return "cap-succession-hold",state
    if type(d.get("counter")) is not int or d["counter"]!=state["counter"]+1:return "counter-hold",state
    if d["counter"]>d["new_cap"]:return "cap-hold",state
    if d.get("history_pin")!=pin(state["seen"]):return "history-hold",state
    if pin(d)!=e:return "declaration-hold",state
    new=dict(state,epoch=d["epoch"],counter=d["counter"],cap=d["new_cap"])
    if pin(new)!=next_pin or d["next"]!=next_pin:return "next-hold",state
    return "accepted",new
def packet():
    e=pin(D);n=pin(NEXT);rows=[];bad=dict(D,new_cap=99)
    for label,state,d,exp,want in [("valid",STATE,D,e,"accepted"),("replay",NEXT,D,e,"prior-hold"),("self_cap",STATE,bad,pin(bad),"cap-succession-hold"),("wrong_prior_cap",STATE,dict(D,prior_cap=5),e,"cap-succession-hold"),("wrap",STATE,dict(D,counter=0),e,"counter-hold"),("history",STATE,dict(D,history_pin=pin([])),e,"history-hold"),("scope",STATE,dict(D,scope="LIVE"),e,"scope-hold"),("stale_epoch",STATE,dict(D,epoch=15),e,"epoch-hold")]:
        got,a=advance(state,d,exp,n,[6,8]);assert got==want;assert a==state if got!="accepted" else a==NEXT
        rows.append(dict(case=label,result=got,epoch_after=a["epoch"],counter_after=a["counter"],cap_after=a["cap"],history_count=len(a["seen"]),state_unchanged=a==state))
    return dict(evidence_class="ACTUAL_HOST_KIT_RECOVERY_CAP_SUCCESSION",rows=rows,market_data_access=False,broker_connection=False,orders_submitted=0,real_money=False,actual_model_runs=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
