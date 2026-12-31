import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
STATE={"revision":11,"queue":[{"id":"ไทย-d","context":"toy-d","version":4},{"id":"ไทย-e","context":"toy-e","version":2},{"id":"ไทย-c","context":"toy-c","version":1}],"history":["ไทย-a","ไทย-b"]}
NEXT=dict(STATE,revision=12,queue=[dict(STATE["queue"][0],version=5),STATE["queue"][1],dict(STATE["queue"][2],version=2)])
D={"scope":"local","action":"context-batch","prior":pin(STATE),"next":pin(NEXT),"changes":[["ไทย-d","toy-d",5],["ไทย-c","toy-c",2]]}
def advance(state,d,e,n,order):
    if d.get("scope")!="local" or d.get("action")!="context-batch":return "policy-hold",state
    if d.get("prior")!=pin(state):return "prior-hold",state
    changes=d.get("changes",[]);ids=[x[0] for x in changes]
    if len(ids)!=len(set(ids)):return "duplicate-hold",state
    if ids!=order:return "order-hold",state
    lookup={x["id"]:x for x in state["queue"]}
    for i,c,v in changes:
        if i not in lookup or lookup[i]["context"]!=c:return "identity-hold",state
        if type(v) is not int or v!=lookup[i]["version"]+1:return "version-hold",state
    if pin(d)!=e:return "request-hold",state
    vs={i:v for i,_,v in changes}
    new=dict(state,revision=state["revision"]+1,queue=[dict(x,version=vs[x["id"]]) if x["id"] in vs else x for x in state["queue"]])
    if pin(new)!=n or d["next"]!=n:return "next-hold",state
    return "accepted",new
def packet():
    e=pin(D);n=pin(NEXT);rows=[];bad=dict(D,next="wrong");reverse=dict(D,changes=D["changes"][::-1])
    for label,state,d,exp,want in [("valid",STATE,D,e,"accepted"),("replay",NEXT,D,e,"prior-hold"),("wrong_context",STATE,dict(D,changes=[D["changes"][0],["ไทย-c","wrong",2]]),e,"identity-hold"),("duplicate",STATE,dict(D,changes=[D["changes"][0]]*2),e,"duplicate-hold"),("jump_second",STATE,dict(D,changes=[D["changes"][0],["ไทย-c","toy-c",3]]),e,"version-hold"),("reverse_repin",STATE,reverse,pin(reverse),"order-hold"),("next_forged",STATE,bad,pin(bad),"next-hold"),("cloud",STATE,dict(D,scope="cloud"),e,"policy-hold")]:
        got,a=advance(state,d,exp,n,["ไทย-d","ไทย-c"]);assert got==want;assert a==state if got!="accepted" else a==NEXT
        rows.append(dict(case=label,result=got,revision_after=a["revision"],versions_after=[x["version"] for x in a["queue"]],history_after=len(a["history"])))
    return dict(evidence_class="ACTUAL_HOST_KIT_THAI_CONTEXT_BATCH_ORDER",rows=rows,network_requests=0,native_devices=0,model_inference=0,actual_models=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2,ensure_ascii=False))
