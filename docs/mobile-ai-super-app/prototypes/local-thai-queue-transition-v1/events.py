import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
STATE={"revision":6,"queue":[{"id":"ไทย-b","context":"toy-b"}],"history":["ไทย-a"]}
NEXT={"revision":7,"queue":[],"history":["ไทย-a","ไทย-b"]}
D={"scope":"local","action":"cancel","id":"ไทย-b","context":"toy-b","prior":pin(STATE),"next":pin(NEXT)}
def transition(state,d,expected,next_pin):
    if d.get("scope")!="local" or d.get("action")!="cancel":return "policy-hold",state
    if d.get("prior")!=pin(state):return "prior-hold",state
    if pin(d)!=expected:return "request-hold",state
    m=[x for x in state["queue"] if x["id"]==d["id"] and x["context"]==d["context"]]
    if len(m)!=1:return "identity-hold",state
    new={"revision":state["revision"]+1,"queue":[x for x in state["queue"] if x!=m[0]],"history":state["history"]+[d["id"]]}
    if pin(new)!=next_pin or d["next"]!=next_pin:return "next-hold",state
    return "accepted",new
def packet():
    exp=pin(D);np=pin(NEXT);rows=[]
    bad=dict(D,id="other");badnext=dict(D,next="wrong")
    for label,state,d,ep,nxt,want in [("valid",STATE,D,exp,np,"accepted"),("replay",NEXT,D,exp,np,"prior-hold"),("wrong_prior",STATE,dict(D,prior="wrong"),exp,np,"prior-hold"),("wrong_context",STATE,dict(D,context="other"),exp,np,"request-hold"),("unknown_id",STATE,bad,pin(bad),np,"identity-hold"),("next_forged",STATE,badnext,pin(badnext),np,"next-hold"),("cloud",STATE,dict(D,scope="cloud"),exp,np,"policy-hold"),("execute",STATE,dict(D,action="execute"),exp,np,"policy-hold")]:
        got,after=transition(state,d,ep,nxt);assert got==want
        assert after==state if got!="accepted" else after==NEXT
        rows.append(dict(case=label,result=got,revision_after=after["revision"],queue_after=len(after["queue"]),history_after=len(after["history"])))
    return dict(evidence_class="ACTUAL_HOST_KIT_THAI_QUEUE_TRANSITION",rows=rows,network_requests=0,native_devices=0,model_inference=0,actual_models=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2,ensure_ascii=False))
