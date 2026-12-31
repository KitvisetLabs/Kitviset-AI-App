import json,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
START={"scope":"TOY","id":"q0","seq":0,"prior":"GENESIS"}
def nxt(last,i):return {"scope":"TOY","id":"q"+str(i),"seq":i,"prior":pin(last)}
A=nxt(START,1);B=nxt(A,2)
DECL={"scope":"TOY","initial":pin(START),"count":2,"ordered_pins":[pin(A),pin(B)]}
def receive(declaration,expected_declaration,batch,state):
    if pin(declaration)!=expected_declaration:return "declaration-hold",state
    if declaration["initial"]!=pin(state):return "state-hold",state
    if len(batch)!=declaration["count"]:return "count-hold",state
    last=state;seen={state["id"]}
    for row,expected in zip(batch,declaration["ordered_pins"]):
        if row.get("scope")!="TOY":return "scope-hold",state
        if row["id"] in seen:return "duplicate-hold",state
        if row["seq"]!=last["seq"]+1 or row["prior"]!=pin(last):return "chain-hold",state
        if pin(row)!=expected:return "event-pin-hold",state
        last=row;seen.add(row["id"])
    return "accepted",last
def packet():
    p=pin(DECL)
    cases=[("base",DECL,[A,B],START,"accepted"),("trailing",DECL,[A,B,nxt(B,3)],START,"count-hold"),("short",DECL,[A],START,"count-hold"),("self_redeclared",{**DECL,"count":1,"ordered_pins":[pin(A)]},[A],START,"declaration-hold"),("changed_order",{**DECL,"ordered_pins":[pin(B),pin(A)]},[B,A],START,"declaration-hold"),("wrong_state",DECL,[A,B],A,"state-hold"),("replay",DECL,[A,A],START,"duplicate-hold"),("changed_event",DECL,[A,{**B,"id":"other"}],START,"event-pin-hold"),("live_scope",DECL,[A,{**B,"scope":"LIVE"}],START,"scope-hold")]
    rows=[]
    for name,decl,batch,state,expect in cases:
        result,after=receive(decl,p,batch,state);assert result==expect
        assert after==(B if result=="accepted" else state)
        rows.append(dict(case=name,result=result,unchanged=result!="accepted"))
    return dict(evidence_class="ACTUAL_HOST_KIT_BATCH_DECLARATION",rows=rows,expected_declaration_pin=p,market_data_access=False,broker_connection=False,orders_submitted=0,real_money=False,actual_model_runs=0,native_devices=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
