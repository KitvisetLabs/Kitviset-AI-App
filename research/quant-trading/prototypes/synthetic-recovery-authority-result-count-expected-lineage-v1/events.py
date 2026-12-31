import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
STATE={"scope":"TOY","epoch":35,"counter":26,"cap":27,"seen":["a","b"],"receipt":"prior"}
NEXT=dict(STATE,epoch=36,counter=27,cap=28)
AUTH={"source":"toy-cap-v21","prior_cap":27,"new_cap":28,"prior_authority":"toy-cap-v20","valid_from":36,"valid_to":37,"scope":"toy-recovery","history_pin":pin(STATE["seen"]),"receipt_pin":pin(STATE["receipt"]),"receipt_lineage_pin":pin({"receipt":STATE["receipt"],"prior_authority":"toy-cap-v20"}),"state_scope_pin":pin({"scope":STATE["scope"],"epoch":STATE["epoch"],"receipt":STATE["receipt"]}),"history_count":2,"history_count_pin":pin({"history":STATE["seen"],"count":2}),"continuity_pin":pin({"epoch":STATE["epoch"],"counter":STATE["counter"],"cap":STATE["cap"]}),"continuity_scope_pin":pin({"scope":"toy-recovery","epoch":STATE["epoch"],"counter":STATE["counter"],"cap":STATE["cap"]}),"continuity_result_pin":pin({"prior":STATE,"next":NEXT}),"result_scope_pin":pin({"scope":"toy-recovery","prior":STATE,"next":NEXT}),"result_count_scope":2,"result_count_lineage_pin":pin({"prior":STATE,"result":NEXT,"count":2,"source":"toy-cap-v21"}),"result_expected_pin":pin({"lineage":pin({"prior":STATE,"result":NEXT,"count":2,"source":"toy-cap-v21"}),"count":2,"epoch":36}),"expected_lineage_pin":pin({"source":"toy-cap-v21","prior_authority":"toy-cap-v20","expected_count":2,"result":NEXT}),"result_count_pin":pin({"result":NEXT,"history_count":len(NEXT["seen"])})}
D={"scope":"TOY","prior":pin(STATE),"next":pin(NEXT),"epoch":36,"counter":27,"authority":AUTH,"history_pin":pin(STATE["seen"])}
def advance(state,d,e,next_pin,auth):
    if d.get("scope")!="TOY":return "scope-hold",state
    if d.get("prior")!=pin(state):return "prior-hold",state
    if d.get("epoch")!=state["epoch"]+1:return "epoch-hold",state
    if d.get("authority",{}).get("prior_authority")!="toy-cap-v20":return "authority-lineage-hold",state
    if not d["authority"].get("valid_from",999)<=d["epoch"]<=d["authority"].get("valid_to",-1):return "authority-expiry-hold",state
    if d["authority"].get("scope")!="toy-recovery":return "authority-scope-hold",state
    if d["authority"].get("history_pin")!=pin(state["seen"]):return "authority-history-hold",state
    if d["authority"].get("receipt_pin")!=pin(state["receipt"]):return "authority-receipt-hold",state
    if d["authority"].get("receipt_lineage_pin")!=pin({"receipt":state["receipt"],"prior_authority":d["authority"]["prior_authority"]}):return "receipt-lineage-hold",state
    if d["authority"].get("state_scope_pin")!=pin({"scope":state["scope"],"epoch":state["epoch"],"receipt":state["receipt"]}):return "state-scope-hold",state
    if type(d["authority"].get("history_count")) is not int or d["authority"]["history_count"]!=len(state["seen"]):return "authority-count-hold",state
    if d["authority"].get("history_count_pin")!=pin({"history":state["seen"],"count":len(state["seen"])}):return "authority-count-binding-hold",state
    if d["authority"].get("continuity_pin")!=pin({"epoch":state["epoch"],"counter":state["counter"],"cap":state["cap"]}):return "authority-continuity-hold",state
    if d["authority"].get("continuity_scope_pin")!=pin({"scope":"toy-recovery","epoch":state["epoch"],"counter":state["counter"],"cap":state["cap"]}):return "continuity-scope-hold",state
    if d["authority"].get("continuity_result_pin")!=pin({"prior":state,"next":NEXT}):return "continuity-result-hold",state
    if d["authority"].get("result_scope_pin")!=pin({"scope":"toy-recovery","prior":state,"next":NEXT}):return "result-scope-hold",state
    if type(d["authority"].get("result_count_scope")) is not int or d["authority"]["result_count_scope"]!=len(NEXT["seen"]):return "result-count-scope-hold",state
    if d["authority"].get("result_count_pin")!=pin({"result":NEXT,"history_count":len(NEXT["seen"])}):return "result-count-hold",state
    if d["authority"].get("result_count_lineage_pin")!=pin({"prior":state,"result":NEXT,"count":len(NEXT["seen"]),"source":"toy-cap-v21"}):return "result-count-lineage-hold",state
    if d["authority"].get("result_expected_pin")!=pin({"lineage":d["authority"]["result_count_lineage_pin"],"count":2,"epoch":36}):return "result-expected-hold",state
    if d["authority"].get("expected_lineage_pin")!=pin({"source":"toy-cap-v21","prior_authority":"toy-cap-v20","expected_count":2,"result":NEXT}):return "expected-lineage-hold",state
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
    for label,state,d,exp,want in [("valid",STATE,D,e,"accepted"),("replay",NEXT,D,e,"prior-hold"),("self_authority",STATE,bad,pin(bad),"authority-hold"),("self_cap",STATE,badcap,pin(badcap),"authority-hold"),("wrong_lineage",STATE,dict(D,authority=dict(AUTH,prior_authority="unknown")),e,"authority-lineage-hold"),("expired",STATE,dict(D,authority=dict(AUTH,valid_to=31)),e,"authority-expiry-hold"),("premature",STATE,dict(D,authority=dict(AUTH,valid_from=37)),e,"authority-expiry-hold"),("wrong_authority_scope",STATE,dict(D,authority=dict(AUTH,scope="other")),e,"authority-scope-hold"),("wrong_authority_history",STATE,dict(D,authority=dict(AUTH,history_pin=pin([]))),e,"authority-history-hold"),("wrong_authority_receipt",STATE,dict(D,authority=dict(AUTH,receipt_pin=pin("other"))),e,"authority-receipt-hold"),("wrong_receipt_lineage",STATE,dict(D,authority=dict(AUTH,receipt_lineage_pin="wrong")),e,"receipt-lineage-hold"),("wrong_state_scope",STATE,dict(D,authority=dict(AUTH,state_scope_pin="wrong")),e,"state-scope-hold"),("wrong_authority_count",STATE,dict(D,authority=dict(AUTH,history_count=3)),e,"authority-count-hold"),("bool_authority_count",STATE,dict(D,authority=dict(AUTH,history_count=True)),e,"authority-count-hold"),("wrong_count_binding",STATE,dict(D,authority=dict(AUTH,history_count_pin="wrong")),e,"authority-count-binding-hold"),("wrong_continuity",STATE,dict(D,authority=dict(AUTH,continuity_pin="wrong")),e,"authority-continuity-hold"),("wrong_continuity_scope",STATE,dict(D,authority=dict(AUTH,continuity_scope_pin="wrong")),e,"continuity-scope-hold"),("wrong_continuity_result",STATE,dict(D,authority=dict(AUTH,continuity_result_pin="wrong")),e,"continuity-result-hold"),("wrong_result_scope",STATE,dict(D,authority=dict(AUTH,result_scope_pin="wrong")),e,"result-scope-hold"),("wrong_result_count_scope",STATE,dict(D,authority=dict(AUTH,result_count_scope=3)),e,"result-count-scope-hold"),("bool_result_count_scope",STATE,dict(D,authority=dict(AUTH,result_count_scope=True)),e,"result-count-scope-hold"),("wrong_result_count",STATE,dict(D,authority=dict(AUTH,result_count_pin="wrong")),e,"result-count-hold"),("wrong_count_lineage",STATE,dict(D,authority=dict(AUTH,result_count_lineage_pin="wrong")),e,"result-count-lineage-hold"),("wrong_result_expected",STATE,dict(D,authority=dict(AUTH,result_expected_pin="wrong")),e,"result-expected-hold"),("wrong_expected_lineage",STATE,dict(D,authority=dict(AUTH,expected_lineage_pin="wrong")),e,"expected-lineage-hold"),("wrap",STATE,dict(D,counter=0),e,"counter-hold"),("history",STATE,dict(D,history_pin=pin([])),e,"history-hold"),("scope",STATE,dict(D,scope="LIVE"),e,"scope-hold"),("stale_epoch",STATE,dict(D,epoch=35),e,"epoch-hold")]:
        got,z=advance(state,d,exp,n,a);assert got==want;assert z==state if got!="accepted" else z==NEXT
        rows.append(dict(case=label,result=got,epoch_after=z["epoch"],counter_after=z["counter"],cap_after=z["cap"],history_count=len(z["seen"]),state_unchanged=z==state))
    return dict(evidence_class="ACTUAL_HOST_KIT_RECOVERY_AUTHORITY_RESULT_COUNT_EXPECTED_LINEAGE",rows=rows,market_data_access=False,broker_connection=False,orders_submitted=0,real_money=False,actual_model_runs=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
