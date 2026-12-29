#!/usr/bin/env python3
"""Authenticated deletion journal is not freshness; host synthetic HMAC only."""
import copy,hmac,hashlib,json
GENESIS="0"*64
KEY=b"synthetic host fixture key; not a real secret"
def canonical(record):return json.dumps(record,sort_keys=True,separators=(",",":")).encode()
def tag(record,key=KEY):return hmac.new(key,canonical(record),hashlib.sha256).hexdigest()
def append(chain,scope,ident):
    body={"seq":len(chain)+1,"prior":chain[-1]["tag"] if chain else GENESIS,
          "action":"delete","scope":scope,"opaque_id":ident}
    return chain+[{"body":body,"tag":tag(body)}]
def authenticate(chain,key=KEY):
    previous=GENESIS
    for i,record in enumerate(chain,1):
        if set(record)!={"body","tag"}:return None
        body=record["body"];sig=record["tag"]
        if (set(body)!={"seq","prior","action","scope","opaque_id"} or body["seq"]!=i or body["prior"]!=previous
                or body["action"]!="delete" or not isinstance(body["scope"],str) or not isinstance(body["opaque_id"],str)
                or not isinstance(sig,str) or not hmac.compare_digest(sig,tag(body,key))):return None
        previous=sig
    return (len(chain),previous)
def admit(chain,trusted_head):
    actual=authenticate(chain)
    if actual is None:return "rejected-authentication"
    if trusted_head is None:return "blocked-freshness-unknown"
    if type(trusted_head) not in (tuple,list) or len(trusted_head)!=2:return "rejected-head"
    if actual[0]!=trusted_head[0] or not hmac.compare_digest(actual[1],trusted_head[1]):return "rejected-stale-or-different-head"
    return "authenticated-current-head"
def packet():
    old=append([],"alpha","id1");current=append(old,"alpha","id2");head=authenticate(current);oldhead=authenticate(old)
    assert head and oldhead and oldhead!=head
    rows=[]
    def expect(label,result,wanted):
        assert result==wanted,(label,result);rows.append({"mode":label,"result":result})
    expect("current authentic journal with trusted current head",admit(current,head),"authenticated-current-head")
    expect("old prefix still authentic with same key",authenticate(old)==oldhead,True)
    expect("old prefix rejected by retained current head",admit(old,head),"rejected-stale-or-different-head")
    expect("valid journal but unknown fresh head",admit(current,None),"blocked-freshness-unknown")
    expect("old journal plus old head rolled back",admit(old,oldhead),"authenticated-current-head")
    bad=copy.deepcopy(current);bad[0]["body"]["opaque_id"]="other"
    expect("modified event",admit(bad,head),"rejected-authentication")
    expect("reordered records",admit(list(reversed(current)),head),"rejected-authentication")
    expect("missing sequence record",admit(current[1:],head),"rejected-authentication")
    expect("duplicate record",admit(current+[current[-1]],head),"rejected-authentication")
    expect("wrong key cannot authenticate",authenticate(current,b"different synthetic key") is None,True)
    return {"evidence_class":"HOST_AUTHENTICATED_JOURNAL_FRESHNESS_COUNTEREXAMPLE","rows":rows,
        "physical_devices":0,"real_user_data":0,"native_keystore_used":False,"secure_monotonic_head":False,
        "production_boundary_enforced":False,"forensic_erasure_claim":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
