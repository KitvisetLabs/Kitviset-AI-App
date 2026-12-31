import json,unicodedata,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
MANIFEST={"id":"thai-summary-v3","revision":3,"network":"none","permission":"local-read","fixture_rights":"fixture-only"}
CONTEXT={"task":"สรุปข้อความ","context_id":"toy-context-01","revision":1,"input_class":"SYNTHETIC_ONLY"}
def route(query,manifest,context,expected_manifest,expected_context):
    query=unicodedata.normalize("NFC",query).strip()
    if query!="สรุปข้อความ":return "unknown-task"
    if manifest.get("network")!="none" or manifest.get("fixture_rights")!="fixture-only":return "policy-hold"
    if manifest.get("permission")!="local-read":return "permission-hold"
    if pin(manifest)!=expected_manifest:return "manifest-hold"
    if context.get("input_class")!="SYNTHETIC_ONLY":return "context-scope-hold"
    if context.get("task")!=query:return "task-context-hold"
    if pin(context)!=expected_context:return "context-pin-hold"
    return "thai-summary-v3"
def packet():
    m,c=pin(MANIFEST),pin(CONTEXT)
    cases=[("base"," สรุปข้อความ ",MANIFEST,CONTEXT,"thai-summary-v3"),("unknown","อื่น",MANIFEST,CONTEXT,"unknown-task"),("cloud","สรุปข้อความ",{**MANIFEST,"network":"cloud"},CONTEXT,"policy-hold"),("invalid_rights","สรุปข้อความ",{**MANIFEST,"fixture_rights":"unknown"},CONTEXT,"policy-hold"),("extra_permission","สรุปข้อความ",{**MANIFEST,"permission":"network"},CONTEXT,"permission-hold"),("old_revision","สรุปข้อความ",{**MANIFEST,"revision":2},CONTEXT,"manifest-hold"),("wrong_scope","สรุปข้อความ",MANIFEST,{**CONTEXT,"input_class":"LIVE"},"context-scope-hold"),("wrong_task","สรุปข้อความ",MANIFEST,{**CONTEXT,"task":"จัดหมวดหมู่"},"task-context-hold"),("wrong_context","สรุปข้อความ",MANIFEST,{**CONTEXT,"context_id":"toy-context-02"},"context-pin-hold")]
    rows=[]
    for name,q,man,ctx,expect in cases:
        result=route(q,man,ctx,m,c);assert result==expect
        rows.append(dict(case=name,result=result))
    return dict(evidence_class="ACTUAL_HOST_KIT_THAI_TASK_CONTEXT",rows=rows,expected_manifest_pin=m,expected_context_pin=c,network_requests=0,native_devices=0,model_inference=0,actual_models=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2,ensure_ascii=False))
