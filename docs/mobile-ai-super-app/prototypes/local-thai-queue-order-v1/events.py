import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
STATE={"revision":7,"queue":[{"id":"ไทย-c","context":"toy-c"},{"id":"ไทย-d","context":"toy-d"},{"id":"ไทย-e","context":"toy-e"}],"history":["ไทย-a","ไทย-b"]}
NEXT={"revision":8,"queue":[STATE["queue"][2],STATE["queue"][0],STATE["queue"][1]],"history":STATE["history"]}
D={"scope":"local","action":"reorder","prior":pin(STATE),"next":pin(NEXT),"order":["ไทย-e","ไทย-c","ไทย-d"]}
def reorder(state,d,expected,next_pin):
    if d.get("scope")!="local" or d.get("action")!="reorder":return "policy-hold",state
    if d.get("prior")!=pin(state):return "prior-hold",state
    order=d.get("order",[]);ids=[x["id"] for x in state["queue"]]
    if len(ids)!=len(order) or len(set(order))!=len(order) or set(order)!=set(ids):return "identity-hold",state
    if pin(d)!=expected:return "request-hold",state
    lookup={x["id"]:x for x in state["queue"]}
    new=dict(state,revision=state["revision"]+1,queue=[lookup[i] for i in order])
    if pin(new)!=next_pin or d["next"]!=next_pin:return "next-hold",state
    return "accepted",new
def packet():
    e=pin(D);n=pin(NEXT);rows=[];bad=dict(D,next="wrong")
    for label,state,d,exp,want in [("valid",STATE,D,e,"accepted"),("replay",NEXT,D,e,"prior-hold"),("missing",STATE,dict(D,order=D["order"][:-1]),e,"identity-hold"),("duplicate",STATE,dict(D,order=["ไทย-e","ไทย-e","ไทย-d"]),e,"identity-hold"),("unknown",STATE,dict(D,order=["ไทย-e","ไทย-c","x"]),e,"identity-hold"),("different",STATE,dict(D,order=D["order"][::-1]),e,"request-hold"),("next_forged",STATE,bad,pin(bad),"next-hold"),("cloud",STATE,dict(D,scope="cloud"),e,"policy-hold")]:
        got,a=reorder(state,d,exp,n);assert got==want;assert a==state if got!="accepted" else a==NEXT
        rows.append(dict(case=label,result=got,revision_after=a["revision"],order_after=[x["id"] for x in a["queue"]],history_after=len(a["history"])))
    return dict(evidence_class="ACTUAL_HOST_KIT_THAI_QUEUE_ORDER",rows=rows,network_requests=0,native_devices=0,model_inference=0,actual_models=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2,ensure_ascii=False))
