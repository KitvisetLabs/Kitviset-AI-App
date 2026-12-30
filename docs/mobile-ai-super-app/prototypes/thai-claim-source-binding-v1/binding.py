#!/usr/bin/env python3
"""Synthetic source-bound claim set: full authority enumeration differs from retrieval."""
import hashlib,hmac,json,copy
KEYS={"fixture-A":b"public-fixture-A","fixture-E":b"public-fixture-E"}
def payload(record):return b"kit-fixture-claim-v1\0"+json.dumps(record,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def signed(record):
    return dict(record=record,tag=hmac.digest(KEYS[record["source"]],payload(record),"sha256").hex())
def gate(records,expected_sources,subject,field,epoch,revoked):
    if not expected_sources or set(records)!=expected_sources:return None,"missing/excess authoritative source"
    values=set()
    for source,envelope in records.items():
        r=envelope["record"]
        if source in revoked or r.get("source")!=source or r.get("epoch")!=epoch:return None,"revoked/stale/source mismatch"
        if not hmac.compare_digest(envelope["tag"],hmac.digest(KEYS[source],payload(r),"sha256").hex()):return None,"tag mismatch"
        if r.get("subject")!=subject or r.get("field")!=field:return None,"scope mismatch"
        if r.get("status")!="known" or not isinstance(r.get("value"),str) or not r["value"]:return None,"unknown"
        values.add(r["value"])
    if len(values)!=1:return None,"authoritative conflict"
    return next(iter(values)),"synthetic scoped claim only"
def claim(source="fixture-A",epoch=2,subject="fresh-grass",field="pickup",value="synthetic storefront"):
    return dict(source=source,epoch=epoch,subject=subject,field=field,status="known",value=value)
def packet():
    a=signed(claim());e=signed(claim("fixture-E",value="different synthetic location"));tamper=copy.deepcopy(a);tamper["record"]["value"]="altered"
    cases=[
      ("exact",{"fixture-A":a},{"fixture-A"},set(),"synthetic storefront"),
      ("tampered",{"fixture-A":tamper},{"fixture-A"},set(),None),
      ("stale",{"fixture-A":signed(claim(epoch=1))},{"fixture-A"},set(),None),
      ("revoked",{"fixture-A":a},{"fixture-A"},{"fixture-A"},None),
      ("wrong-scope",{"fixture-A":signed(claim(field="delivery"))},{"fixture-A"},set(),None),
      ("missing-unretrieved-source",{"fixture-A":a},{"fixture-A","fixture-E"},set(),None),
      ("complete-conflict",{"fixture-A":a,"fixture-E":e},{"fixture-A","fixture-E"},set(),None),
      ("public-key-forgery-boundary",{"fixture-A":signed(claim(value="forged with public fixture key"))},{"fixture-A"},set(),"forged with public fixture key"),
    ]
    rows=[]
    for label,records,expected,revoked,want in cases:
        value,reason=gate(records,expected,"fresh-grass","pickup",2,revoked);assert value==want
        rows.append(dict(case=label,synthetic_value=value,reason=reason,real_answer_authorized=False))
    return dict(evidence_class="ACTUAL_HOST_THAI_CLAIM_SOURCE_BINDING",rows=rows,fixture_keys_public=True,protected_key_or_currentness=False,actual_model_inference=0,native_devices=0,private_records=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2,ensure_ascii=False))
