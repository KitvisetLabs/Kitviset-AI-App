import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
POLICY={"scope":"SYNTHETIC_ONLY","network":"none","capacity":2,"allowed_task":"สรุปข้อความ"}
A={"id":"toy-a","task":"สรุปข้อความ","context":"toy-context-a","permission":"local-read"}
B={"id":"toy-b","task":"สรุปข้อความ","context":"toy-context-b","permission":"local-read"}
C={"id":"toy-c","task":"สรุปข้อความ","context":"toy-context-c","permission":"local-read"}
def admit(policy,expected_policy,queue,item,expected_item):
    if pin(policy)!=expected_policy:return "policy-hold",queue
    if item.get("task")!=policy["allowed_task"] or item.get("permission")!="local-read":return "task-permission-hold",queue
    if pin(item)!=expected_item:return "context-pin-hold",queue
    if item["id"] in [x["id"] for x in queue]:return "duplicate-hold",queue
    if len(queue)>=policy["capacity"]:return "capacity-hold",queue
    return "accepted",queue+[item]
def packet():
    p=pin(POLICY)
    cases=[("first",POLICY,[],A,pin(A),"accepted"),("second",POLICY,[A],B,pin(B),"accepted"),("full",POLICY,[A,B],C,pin(C),"capacity-hold"),("duplicate",POLICY,[A],A,pin(A),"duplicate-hold"),("context",POLICY,[],{**A,"context":"other"},pin(A),"context-pin-hold"),("permission",POLICY,[],{**A,"permission":"network"},pin(A),"task-permission-hold"),("cloud",{**POLICY,"network":"cloud"},[],A,pin(A),"policy-hold"),("self_capacity",{**POLICY,"capacity":3},[A,B],C,pin(C),"policy-hold")]
    rows=[]
    for name,policy,q,item,exp,expect in cases:
        result,after=admit(policy,p,q,item,exp);assert result==expect
        assert len(after)==len(q)+(result=="accepted")
        rows.append(dict(case=name,result=result,queue_before=len(q),queue_after=len(after)))
    return dict(evidence_class="ACTUAL_HOST_KIT_THAI_QUEUE_ADMISSION",rows=rows,expected_policy_pin=p,network_requests=0,native_devices=0,model_inference=0,actual_models=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2,ensure_ascii=False))
