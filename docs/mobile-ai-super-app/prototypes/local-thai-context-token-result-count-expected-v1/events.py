import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
STATE={"revision":30,"queue":[{"id":"ไทย-d","context":"toy-d","version":22},{"id":"ไทย-e","context":"toy-e","version":3},{"id":"ไทย-c","context":"toy-c","version":20}],"history":["ไทย-a","ไทย-b"],"consumed":["toy-batch-15","toy-batch-16","toy-batch-17","toy-batch-18","toy-batch-19","toy-batch-20","toy-batch-21","toy-batch-22","toy-batch-23","toy-batch-24","toy-batch-25","toy-batch-26","toy-batch-27","toy-batch-28","toy-batch-29","toy-batch-30"]}
NEXT=dict(STATE,revision=31,queue=[dict(STATE["queue"][0],version=23),STATE["queue"][1],dict(STATE["queue"][2],version=21)],consumed=STATE["consumed"]+["toy-batch-31"])
D={"scope":"local","action":"context-batch","prior":pin(STATE),"next":pin(NEXT),"changes":[["ไทย-d","toy-d",23],["ไทย-c","toy-c",21]],"scope_pin":pin([["ไทย-d","toy-d"],["ไทย-c","toy-c"]]),"token":"toy-batch-31","prior_token":"toy-batch-30","consumed_pin":pin(STATE["consumed"]),"consumed_count":16,"count_binding":pin({"count":16,"history":STATE["consumed"]}),"identity_binding":pin({"scope":[["ไทย-d","toy-d"],["ไทย-c","toy-c"]],"history":STATE["consumed"]}),"state_binding":pin({"revision":STATE["revision"],"queue":STATE["queue"],"history":STATE["consumed"]}),"context_declaration":"toy-local-context","declaration_lineage_pin":pin({"context":"toy-local-context","prior_token":"toy-batch-30"}),"result_binding":pin({"token":"toy-batch-31","result":NEXT}),"result_scope_pin":pin({"scope":"local","token":"toy-batch-31","result":NEXT}),"result_lineage_pin":pin({"prior_token":"toy-batch-30","token":"toy-batch-31","result":NEXT}),"result_state_pin":pin({"prior":STATE,"result":NEXT,"token":"toy-batch-31"}),"result_count_scope":17,"result_count_lineage_pin":pin({"prior":STATE,"result":NEXT,"count":17,"token":"toy-batch-31"}),"result_expected_pin":pin({"lineage":pin({"prior":STATE,"result":NEXT,"count":17,"token":"toy-batch-31"}),"count":17,"revision":31}),"result_count_pin":pin({"result":NEXT,"consumed_count":len(NEXT["consumed"])})}
def advance(state,d,e,n,scope):
    if d.get("scope")!="local" or d.get("action")!="context-batch":return "policy-hold",state
    if d.get("prior")!=pin(state):return "prior-hold",state
    changes=d.get("changes",[]);ids=[x[0] for x in changes]
    if len(ids)!=len(set(ids)):return "duplicate-hold",state
    if d.get("scope_pin")!=scope or pin([[i,c] for i,c,_ in changes])!=scope:return "scope-hold",state
    lookup={x["id"]:x for x in state["queue"]}
    for i,c,v in changes:
        if i not in lookup or lookup[i]["context"]!=c:return "identity-hold",state
        if type(v) is not int or v!=lookup[i]["version"]+1:return "version-hold",state
    if d.get("token") in state["consumed"]:return "consumed-hold",state
    if d.get("consumed_pin")!=pin(state["consumed"]):return "consumed-history-hold",state
    if type(d.get("consumed_count")) is not int or d["consumed_count"]!=len(state["consumed"]):return "consumed-count-hold",state
    if d.get("count_binding")!=pin({"count":len(state["consumed"]),"history":state["consumed"]}):return "count-binding-hold",state
    if d.get("identity_binding")!=pin({"scope":[[i,c] for i,c,_ in changes],"history":state["consumed"]}):return "identity-binding-hold",state
    if d.get("state_binding")!=pin({"revision":state["revision"],"queue":state["queue"],"history":state["consumed"]}):return "state-binding-hold",state
    if d.get("context_declaration")!="toy-local-context":return "context-declaration-hold",state
    if d.get("declaration_lineage_pin")!=pin({"context":"toy-local-context","prior_token":"toy-batch-30"}):return "declaration-lineage-hold",state
    if d.get("prior_token")!="toy-batch-30":return "token-lineage-hold",state
    if d.get("token")!="toy-batch-31":return "token-hold",state
    if d.get("result_binding")!=pin({"token":"toy-batch-31","result":NEXT}):return "result-binding-hold",state
    if d.get("result_scope_pin")!=pin({"scope":"local","token":"toy-batch-31","result":NEXT}):return "result-scope-hold",state
    if d.get("result_lineage_pin")!=pin({"prior_token":"toy-batch-30","token":"toy-batch-31","result":NEXT}):return "result-lineage-hold",state
    if d.get("result_state_pin")!=pin({"prior":state,"result":NEXT,"token":"toy-batch-31"}):return "result-state-hold",state
    if type(d.get("result_count_scope")) is not int or d["result_count_scope"]!=len(NEXT["consumed"]):return "result-count-scope-hold",state
    if d.get("result_count_pin")!=pin({"result":NEXT,"consumed_count":len(NEXT["consumed"])}):return "result-count-hold",state
    if d.get("result_count_lineage_pin")!=pin({"prior":state,"result":NEXT,"count":len(NEXT["consumed"]),"token":"toy-batch-31"}):return "result-count-lineage-hold",state
    if d.get("result_expected_pin")!=pin({"lineage":d["result_count_lineage_pin"],"count":17,"revision":31}):return "result-expected-hold",state
    if pin(d)!=e:return "request-hold",state
    vs={i:v for i,_,v in changes}
    new=dict(state,revision=state["revision"]+1,consumed=state["consumed"]+[d["token"]],queue=[dict(x,version=vs[x["id"]]) if x["id"] in vs else x for x in state["queue"]])
    if pin(new)!=n or d["next"]!=n:return "next-hold",state
    return "accepted",new
def packet():
    e=pin(D);n=pin(NEXT);scope=D["scope_pin"];rows=[];bad=dict(D,next="wrong");reverse=dict(D,changes=D["changes"][::-1],scope_pin=pin([["ไทย-c","toy-c"],["ไทย-d","toy-d"]]))
    for label,state,d,exp,want in [("valid",STATE,D,e,"accepted"),("replay",NEXT,D,e,"prior-hold"),("wrong_context",STATE,dict(D,changes=[D["changes"][0],["ไทย-c","wrong",18]]),e,"scope-hold"),("duplicate",STATE,dict(D,changes=[D["changes"][0]]*2),e,"duplicate-hold"),("jump_second",STATE,dict(D,changes=[D["changes"][0],["ไทย-c","toy-c",22]]),e,"version-hold"),("reverse_repin",STATE,reverse,pin(reverse),"scope-hold"),("next_forged",STATE,bad,pin(bad),"next-hold"),("cloud",STATE,dict(D,scope="cloud"),e,"policy-hold"),("wrong_token",STATE,dict(D,token="other"),pin(dict(D,token="other")),"token-hold"),("wrong_lineage",STATE,dict(D,prior_token="other"),pin(dict(D,prior_token="other")),"token-lineage-hold"),("used_token",STATE,dict(D,token="toy-batch-15"),pin(dict(D,token="toy-batch-15")),"consumed-hold"),("wrong_history_pin",STATE,dict(D,consumed_pin=pin([])),pin(dict(D,consumed_pin=pin([]))),"consumed-history-hold"),("wrong_count",STATE,dict(D,consumed_count=2),pin(dict(D,consumed_count=2)),"consumed-count-hold"),("bool_count",STATE,dict(D,consumed_count=True),pin(dict(D,consumed_count=True)),"consumed-count-hold"),("wrong_binding",STATE,dict(D,count_binding="wrong"),pin(dict(D,count_binding="wrong")),"count-binding-hold"),("wrong_identity_binding",STATE,dict(D,identity_binding="wrong"),pin(dict(D,identity_binding="wrong")),"identity-binding-hold"),("wrong_state_binding",STATE,dict(D,state_binding="wrong"),pin(dict(D,state_binding="wrong")),"state-binding-hold"),("wrong_context_declaration",STATE,dict(D,context_declaration="other"),pin(dict(D,context_declaration="other")),"context-declaration-hold"),("wrong_declaration_lineage",STATE,dict(D,declaration_lineage_pin="wrong"),pin(dict(D,declaration_lineage_pin="wrong")),"declaration-lineage-hold"),("wrong_result_binding",STATE,dict(D,result_binding="wrong"),pin(dict(D,result_binding="wrong")),"result-binding-hold"),("wrong_result_scope",STATE,dict(D,result_scope_pin="wrong"),pin(dict(D,result_scope_pin="wrong")),"result-scope-hold"),("wrong_result_lineage",STATE,dict(D,result_lineage_pin="wrong"),pin(dict(D,result_lineage_pin="wrong")),"result-lineage-hold"),("wrong_result_state",STATE,dict(D,result_state_pin="wrong"),pin(dict(D,result_state_pin="wrong")),"result-state-hold"),("wrong_result_expected",STATE,dict(D,result_expected_pin="wrong"),e,"result-expected-hold"),("wrong_count_lineage",STATE,dict(D,result_count_lineage_pin="wrong"),e,"result-count-lineage-hold"),("wrong_result_count_scope",STATE,dict(D,result_count_scope=14),e,"result-count-scope-hold"),("bool_result_count_scope",STATE,dict(D,result_count_scope=True),e,"result-count-scope-hold"),("wrong_result_count",STATE,dict(D,result_count_pin="wrong"),pin(dict(D,result_count_pin="wrong")),"result-count-hold")]:
        got,z=advance(state,d,exp,n,scope);assert got==want,(label,got,want);assert z==state if got!="accepted" else z==NEXT
        rows.append(dict(case=label,result=got,revision_after=z["revision"],versions_after=[x["version"] for x in z["queue"]],history_after=len(z["history"]),consumed_after=len(z["consumed"])))
    return dict(evidence_class="ACTUAL_HOST_KIT_THAI_CONTEXT_TOKEN_RESULT_COUNT_EXPECTED",rows=rows,network_requests=0,native_devices=0,model_inference=0,actual_models=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2,ensure_ascii=False))
