import json,unicodedata,hashlib
def pin(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
BASE={"id":"thai-summary-v2","revision":2,"task":"สรุปข้อความ","network":"none","permissions":["local-read"],"license_review":"fixture-only","available":True}
def route(query,manifest,expected,allowed):
    query=unicodedata.normalize("NFC",query).strip()
    if query!="สรุปข้อความ":return "unknown-task"
    if len(manifest)!=1:return "identity-hold"
    row=manifest[0]
    if row.get("id")!="thai-summary-v2" or row.get("revision")!=2:return "revision-hold"
    if row.get("network")!="none" or row.get("license_review")!="fixture-only":return "policy-hold"
    if set(row.get("permissions",[]))!=set(allowed):return "permission-hold"
    if row.get("available") is not True:return "local-unavailable"
    if pin(row)!=expected:return "manifest-hold"
    return "thai-summary-v2"
def packet():
    p=pin(BASE)
    cases=[("base"," สรุปข้อความ ",[BASE],["local-read"],"thai-summary-v2"),("stale","สรุปข้อความ",[{**BASE,"revision":1}],["local-read"],"revision-hold"),("extra_permission","สรุปข้อความ",[{**BASE,"permissions":["local-read","network"]}],["local-read"],"permission-hold"),("missing_permission","สรุปข้อความ",[BASE],[],"permission-hold"),("remote","สรุปข้อความ",[{**BASE,"network":"cloud"}],["local-read"],"policy-hold"),("unknown_rights","สรุปข้อความ",[{**BASE,"license_review":"unknown"}],["local-read"],"policy-hold"),("wrong_content","สรุปข้อความ",[{**BASE,"task":"อื่น"}],["local-read"],"manifest-hold"),("duplicate","สรุปข้อความ",[BASE,BASE],["local-read"],"identity-hold"),("not_available","สรุปข้อความ",[{**BASE,"available":False}],["local-read"],"local-unavailable")]
    rows=[]
    for name,query,manifest,allowed,expect in cases:
        result=route(query,manifest,p,allowed);assert result==expect
        rows.append(dict(case=name,result=result))
    return dict(evidence_class="ACTUAL_HOST_KIT_THAI_MANIFEST_REVISION",rows=rows,expected_manifest_pin=p,network_requests=0,native_devices=0,model_inference=0,actual_models=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2,ensure_ascii=False))
