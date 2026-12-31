import json,unicodedata
TASKS={"สรุปข้อความ":"thai-summary-v1","จัดหมวดหมู่":"thai-category-v1"}
def route(query,manifest):
    text=unicodedata.normalize("NFC",query).strip()
    key=TASKS.get(text)
    if key is None:return "unknown-task"
    rows=[x for x in manifest if x.get("id")==key]
    if len(rows)!=1:return "identity-hold"
    item=rows[0]
    if item.get("network")!="none" or item.get("license_review")!="fixture-only":return "policy-hold"
    if item.get("available") is not True:return "local-unavailable"
    return item["id"]
def packet():
    base=[{"id":"thai-summary-v1","network":"none","license_review":"fixture-only","available":True},{"id":"thai-category-v1","network":"none","license_review":"fixture-only","available":True}]
    def mod(index,changes):return [{**x,**(changes if i==index else {})} for i,x in enumerate(base)]
    cases=[("thai-summary"," สรุปข้อความ ",base,"thai-summary-v1"),("thai-category","จัดหมวดหมู่",base,"thai-category-v1"),("unknown","ถามอื่น",base,"unknown-task"),("duplicate","สรุปข้อความ",base+[base[0]],"identity-hold"),("cloud","สรุปข้อความ",mod(0,{"network":"cloud"}),"policy-hold"),("rights","จัดหมวดหมู่",mod(1,{"license_review":"unknown"}),"policy-hold"),("missing-local","จัดหมวดหมู่",mod(1,{"available":False}),"local-unavailable")]
    rows=[]
    for name,query,manifest,expect in cases:
        actual=route(query,manifest);assert actual==expect
        rows.append(dict(case=name,result=actual))
    return dict(evidence_class="ACTUAL_HOST_KIT_THAI_LOCAL_TASK_ROUTING",rows=rows,network_requests=0,native_devices=0,model_inference=0,actual_models=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2,ensure_ascii=False))
