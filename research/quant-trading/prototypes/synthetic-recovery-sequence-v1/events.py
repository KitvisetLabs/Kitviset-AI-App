import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
STATE={"scope":"TOY","epoch":10,"seen":["a","b"],"receipt":"prior"}
D={"scope":"TOY","action":"recover","prior":pin(STATE),"next_epoch":11,"seen":["a","b"],"receipt":"prior"}
MID=dict(STATE,epoch=11)
N={"scope":"TOY","action":"recover","prior":pin(MID),"next_epoch":12,"seen":["a","b"],"receipt":"prior"}
def advance(state,seq,expected):
    work=dict(state)
    if len(seq)!=len(expected):return "count-hold",state
    for d,p in zip(seq,expected):
        if d.get("scope")!="TOY" or d.get("action")!="recover":return "scope-hold",state
        if d.get("prior")!=pin(work):return "prior-hold",state
        if d.get("next_epoch")!=work["epoch"]+1:return "epoch-hold",state
        if d.get("seen")!=work["seen"] or d.get("receipt")!=work["receipt"]:return "history-hold",state
        if pin(d)!=p:return "declaration-hold",state
        work=dict(work,epoch=d["next_epoch"])
    return "accepted",work
def packet():
    e=[pin(D),pin(N)];rows=[]
    for label,seq,want in [("valid",[D,N],"accepted"),("short",[D],"count-hold"),("reverse",[N,D],"prior-hold"),("replay",[D,D],"prior-hold"),("history",[D,dict(N,seen=[])],"history-hold"),("stale",[D,dict(N,next_epoch=11)],"epoch-hold"),("live",[D,dict(N,scope="LIVE")],"scope-hold"),("extra",[D,dict(N,extra=True)],"declaration-hold")]:
        got,a=advance(STATE,seq,e);assert got==want
        assert a==STATE if got!="accepted" else a["epoch"]==12
        rows.append(dict(case=label,result=got,epoch_after=a["epoch"],history_count=len(a["seen"]),state_unchanged=a==STATE))
    return dict(evidence_class="ACTUAL_HOST_KIT_RECOVERY_SEQUENCE",rows=rows,market_data_access=False,broker_connection=False,orders_submitted=0,real_money=False,actual_model_runs=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
