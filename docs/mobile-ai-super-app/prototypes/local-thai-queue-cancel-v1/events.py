import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
POL={"scope":"TOY","network":"none","permission":"local-cancel","revision":3}
STATE={"revision":5,"queue":[{"id":"ไทย-a","context":"toy-a"},{"id":"ไทย-b","context":"toy-b"}]}
REQ={"action":"cancel","id":"ไทย-a","context":"toy-a","expected_state":pin(STATE),"expected_revision":5}
def cancel(policy,expected_policy,state,request,expected_request):
    if pin(policy)!=expected_policy:return "policy-hold",state
    if request.get("expected_revision")!=state["revision"] or request.get("expected_state")!=pin(state):return "state-hold",state
    if request.get("action")!="cancel":return "action-hold",state
    if pin(request)!=expected_request:return "request-hold",state
    matches=[x for x in state["queue"] if x["id"]==request["id"] and x["context"]==request["context"]]
    if len(matches)!=1:return "identity-hold",state
    return "accepted",{"revision":state["revision"]+1,"queue":[x for x in state["queue"] if x!=matches[0]]}
def packet():
    p=pin(POL);q=pin(REQ);ok,after=cancel(POL,p,STATE,REQ,q);assert ok=="accepted"
    cases=[("base",POL,STATE,REQ,q,"accepted"),("replay",POL,after,REQ,q,"state-hold"),("stale_revision",POL,STATE,{**REQ,"expected_revision":4},q,"state-hold"),("wrong_context",POL,STATE,{**REQ,"context":"other"},q,"request-hold"),("cloud",{**POL,"network":"cloud"},STATE,REQ,q,"policy-hold"),("permission",{**POL,"permission":"local-run"},STATE,REQ,q,"policy-hold"),("missing_id",POL,STATE,{**REQ,"id":"other"},pin({**REQ,"id":"other"}),"identity-hold"),("changed_action",POL,STATE,{**REQ,"action":"execute"},q,"action-hold")]
    rows=[]
    for name,pol,state,req,exp,expect in cases:
        result,new=cancel(pol,p,state,req,exp);assert result==expect
        assert new==state if result!="accepted" else new["revision"]==state["revision"]+1
        rows.append(dict(case=name,result=result,queue_before=len(state["queue"]),queue_after=len(new["queue"]),revision_after=new["revision"]))
    return dict(evidence_class="ACTUAL_HOST_KIT_THAI_QUEUE_CANCEL",rows=rows,expected_policy_pin=p,expected_request_pin=q,network_requests=0,native_devices=0,model_inference=0,actual_models=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2,ensure_ascii=False))
