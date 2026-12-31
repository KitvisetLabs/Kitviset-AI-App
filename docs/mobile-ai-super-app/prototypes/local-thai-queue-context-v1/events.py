import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
STATE={"revision":8,"queue":[{"id":"ไทย-e","context":"toy-e"},{"id":"ไทย-c","context":"toy-c"},{"id":"ไทย-d","context":"toy-d"}],"history":["ไทย-a","ไทย-b"]}
NEXT=dict(STATE,revision=9,queue=[STATE["queue"][2],STATE["queue"][0],STATE["queue"][1]])
D={"scope":"local","action":"reorder","prior":pin(STATE),"next":pin(NEXT),"order":["ไทย-d","ไทย-e","ไทย-c"],"context_pin":pin(sorted((x["id"],x["context"]) for x in STATE["queue"]))}
def reorder(state,d,expected,next_pin,context_pin):
    if d.get("scope")!="local" or d.get("action")!="reorder":return "policy-hold",state
    if d.get("prior")!=pin(state):return "prior-hold",state
    if d.get("context_pin")!=context_pin or pin(sorted((x["id"],x["context"]) for x in state["queue"]))!=context_pin:return "context-hold",state
    order=d.get("order",[]);ids=[x["id"] for x in state["queue"]]
    if len(ids)!=len(order) or len(set(order))!=len(order) or set(order)!=set(ids):return "identity-hold",state
    if pin(d)!=expected:return "request-hold",state
    lookup={x["id"]:x for x in state["queue"]};new=dict(state,revision=state["revision"]+1,queue=[lookup[i] for i in order])
    if pin(new)!=next_pin or d["next"]!=next_pin:return "next-hold",state
    return "accepted",new
def packet():
    e=pin(D);n=pin(NEXT);ctx=D["context_pin"];rows=[];bad=dict(D,next="wrong");altered=dict(STATE,queue=[dict(STATE["queue"][0],context="other")]+STATE["queue"][1:]);forged=dict(D,prior=pin(altered))
    for label,state,d,exp,want in [("valid",STATE,D,e,"accepted"),("replay",NEXT,D,e,"prior-hold"),("wrong_context_pin",STATE,dict(D,context_pin="wrong"),e,"context-hold"),("changed_context",altered,forged,pin(forged),"context-hold"),("missing",STATE,dict(D,order=D["order"][:-1]),e,"identity-hold"),("different",STATE,dict(D,order=D["order"][::-1]),e,"request-hold"),("next_forged",STATE,bad,pin(bad),"next-hold"),("cloud",STATE,dict(D,scope="cloud"),e,"policy-hold")]:
        got,a=reorder(state,d,exp,n,ctx);assert got==want;assert a==state if got!="accepted" else a==NEXT
        rows.append(dict(case=label,result=got,revision_after=a["revision"],order_after=[x["id"] for x in a["queue"]],history_after=len(a["history"])))
    return dict(evidence_class="ACTUAL_HOST_KIT_THAI_QUEUE_CONTEXT",rows=rows,network_requests=0,native_devices=0,model_inference=0,actual_models=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2,ensure_ascii=False))
