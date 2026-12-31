import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
STATE={"revision":9,"queue":[{"id":"ไทย-d","context":"toy-d","version":2},{"id":"ไทย-e","context":"toy-e","version":1},{"id":"ไทย-c","context":"toy-c","version":1}],"history":["ไทย-a","ไทย-b"]}
NEXT=dict(STATE,revision=10,queue=[dict(STATE["queue"][0],version=3),*STATE["queue"][1:]])
D={"scope":"local","action":"context-version","prior":pin(STATE),"next":pin(NEXT),"id":"ไทย-d","version":3,"context":"toy-d"}
def advance(state,d,e,n):
    if d.get("scope")!="local" or d.get("action")!="context-version":return "policy-hold",state
    if d.get("prior")!=pin(state):return "prior-hold",state
    rows=[x for x in state["queue"] if x["id"]==d["id"]]
    if len(rows)!=1 or rows[0]["context"]!=d["context"]:return "identity-hold",state
    if type(d.get("version")) is not int or d["version"]!=rows[0]["version"]+1:return "version-hold",state
    if pin(d)!=e:return "request-hold",state
    new=dict(state,revision=state["revision"]+1,queue=[dict(x,version=d["version"]) if x==rows[0] else x for x in state["queue"]])
    if pin(new)!=n or d["next"]!=n:return "next-hold",state
    return "accepted",new
def packet():
    e=pin(D);n=pin(NEXT);rows=[];bad=dict(D,next="wrong")
    for label,state,d,exp,want in [("valid",STATE,D,e,"accepted"),("replay",NEXT,D,e,"prior-hold"),("wrong_context",STATE,dict(D,context="wrong"),e,"identity-hold"),("wrong_id",STATE,dict(D,id="x"),e,"identity-hold"),("repeat_version",STATE,dict(D,version=2),e,"version-hold"),("jump_version",STATE,dict(D,version=4),e,"version-hold"),("next_forged",STATE,bad,pin(bad),"next-hold"),("cloud",STATE,dict(D,scope="cloud"),e,"policy-hold")]:
        got,a=advance(state,d,exp,n);assert got==want;assert a==state if got!="accepted" else a==NEXT
        rows.append(dict(case=label,result=got,revision_after=a["revision"],versions_after=[x["version"] for x in a["queue"]],history_after=len(a["history"])))
    return dict(evidence_class="ACTUAL_HOST_KIT_THAI_CONTEXT_VERSION",rows=rows,network_requests=0,native_devices=0,model_inference=0,actual_models=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2,ensure_ascii=False))
