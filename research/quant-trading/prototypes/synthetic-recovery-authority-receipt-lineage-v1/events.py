import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
STATE={"scope":"TOY","epoch":23,"counter":14,"cap":15,"seen":["a","b"],"receipt":"prior"}
NEXT=dict(STATE,epoch=24,counter=15,cap=16)
AUTH={"source":"toy-cap-v9","prior_cap":15,"new_cap":16,"prior_authority":"toy-cap-v8","valid_from":24,"valid_to":25,"scope":"toy-recovery","history_pin":pin(STATE["seen"]),"receipt_pin":pin(STATE["receipt"]),"receipt_lineage_pin":pin({"receipt":STATE["receipt"],"prior_authority":"toy-cap-v8"})}
D={"scope":"TOY","prior":pin(STATE),"next":pin(NEXT),"epoch":24,"counter":15,"authority":AUTH,"history_pin":pin(STATE["seen"])}
def advance(state,d,e,next_pin,auth):
    if d.get("scope")!="TOY":return "scope-hold",state
    if d.get("prior")!=pin(state):return "prior-hold",state
    if d.get("epoch")!=state["epoch"]+1:return "epoch-hold",state
    if d.get("authority",{}).get("prior_authority")!="toy-cap-v8":return "authority-lineage-hold",state
    if not d["authority"].get("valid_from",999)<=d["epoch"]<=d["authority"].get("valid_to",-1):return "authority-expiry-hold",state
    if d["authority"].get("scope")!="toy-recovery":return "authority-scope-hold",state
    if d["authority"].get("history_pin")!=pin(state["seen"]):return "authority-history-hold",state
    if d["authority"].get("receipt_pin")!=pin(state["receipt"]):return "authority-receipt-hold",state
    if d["authority"].get("receipt_lineage_pin")!=pin({"receipt":state["receipt"],"prior_authority":d["authority"]["prior_authority"]}):return "receipt-lineage-hold",state
    if pin(d.get("authority"))!=auth or d["authority"]["prior_cap"]!=state["cap"]:return "authority-hold",state
    if type(d.get("counter")) is not int or d["counter"]!=state["counter"]+1:return "counter-hold",state
    if d["counter"]>d["authority"]["new_cap"]:return "cap-hold",state
    if d.get("history_pin")!=pin(state["seen"]):return "history-hold",state
    if pin(d)!=e:return "declaration-hold",state
    new=dict(state,epoch=d["epoch"],counter=d["counter"],cap=d["authority"]["new_cap"])
    if pin(new)!=next_pin or d["next"]!=next_pin:return "next-hold",state
    return "accepted",new
def packet():
    e=pin(D);n=pin(NEXT);a=pin(AUTH);rows=[];bad=dict(D,authority=dict(AUTH,source="other"));badcap=dict(D,authority=dict(AUTH,new_cap=99))
    for label,state,d,exp,want in [("valid",STATE,D,e,"accepted"),("replay",NEXT,D,e,"prior-hold"),("self_authority",STATE,bad,pin(bad),"authority-hold"),("self_cap",STATE,badcap,pin(badcap),"authority-hold"),("wrong_lineage",STATE,dict(D,authority=dict(AUTH,prior_authority="unknown")),e,"authority-lineage-hold"),("expired",STATE,dict(D,authority=dict(AUTH,valid_to=23)),e,"authority-expiry-hold"),("premature",STATE,dict(D,authority=dict(AUTH,valid_from=25)),e,"authority-expiry-hold"),("wrong_authority_scope",STATE,dict(D,authority=dict(AUTH,scope="other")),e,"authority-scope-hold"),("wrong_authority_history",STATE,dict(D,authority=dict(AUTH,history_pin=pin([]))),e,"authority-history-hold"),("wrong_authority_receipt",STATE,dict(D,authority=dict(AUTH,receipt_pin=pin("other"))),e,"authority-receipt-hold"),("wrong_receipt_lineage",STATE,dict(D,authority=dict(AUTH,receipt_lineage_pin="wrong")),e,"receipt-lineage-hold"),("wrap",STATE,dict(D,counter=0),e,"counter-hold"),("history",STATE,dict(D,history_pin=pin([])),e,"history-hold"),("scope",STATE,dict(D,scope="LIVE"),e,"scope-hold"),("stale_epoch",STATE,dict(D,epoch=23),e,"epoch-hold")]:
        got,z=advance(state,d,exp,n,a);assert got==want;assert z==state if got!="accepted" else z==NEXT
        rows.append(dict(case=label,result=got,epoch_after=z["epoch"],counter_after=z["counter"],cap_after=z["cap"],history_count=len(z["seen"]),state_unchanged=z==state))
    return dict(evidence_class="ACTUAL_HOST_KIT_RECOVERY_AUTHORITY_RECEIPT_LINEAGE",rows=rows,market_data_access=False,broker_connection=False,orders_submitted=0,real_money=False,actual_model_runs=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
