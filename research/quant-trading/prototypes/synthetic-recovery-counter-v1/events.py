import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
STATE={"scope":"TOY","epoch":13,"counter":4,"seen":["a","b"],"receipt":"prior"}
NEXT=dict(STATE,epoch=14,counter=5)
D={"scope":"TOY","prior":pin(STATE),"next":pin(NEXT),"epoch":14,"counter":5,"history_pin":pin(STATE["seen"])}
def advance(state,d,e,next_pin):
    if d.get("scope")!="TOY":return "scope-hold",state
    if d.get("prior")!=pin(state):return "prior-hold",state
    if d.get("epoch")!=state["epoch"]+1:return "epoch-hold",state
    if type(d.get("counter")) is not int or d["counter"]!=state["counter"]+1:return "counter-hold",state
    if d.get("history_pin")!=pin(state["seen"]):return "history-hold",state
    if pin(d)!=e:return "declaration-hold",state
    new=dict(state,epoch=d["epoch"],counter=d["counter"])
    if pin(new)!=next_pin or d["next"]!=next_pin:return "next-hold",state
    return "accepted",new
def packet():
    e=pin(D);n=pin(NEXT);rows=[];bad=dict(D,next="wrong")
    for label,state,d,exp,want in [("valid",STATE,D,e,"accepted"),("replay",NEXT,D,e,"prior-hold"),("counter_repeated",STATE,dict(D,counter=4),e,"counter-hold"),("counter_jump",STATE,dict(D,counter=6),e,"counter-hold"),("counter_bool",STATE,dict(D,counter=True),e,"counter-hold"),("history",STATE,dict(D,history_pin=pin([])),e,"history-hold"),("scope",STATE,dict(D,scope="LIVE"),e,"scope-hold"),("next_forged",STATE,bad,pin(bad),"next-hold")]:
        got,a=advance(state,d,exp,n);assert got==want;assert a==state if got!="accepted" else a==NEXT
        rows.append(dict(case=label,result=got,epoch_after=a["epoch"],counter_after=a["counter"],history_count=len(a["seen"]),state_unchanged=a==state))
    return dict(evidence_class="ACTUAL_HOST_KIT_RECOVERY_COUNTER",rows=rows,market_data_access=False,broker_connection=False,orders_submitted=0,real_money=False,actual_model_runs=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
