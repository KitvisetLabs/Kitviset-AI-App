#!/usr/bin/env python3
"""Local manifest provenance fixture; no production key or approval."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"local-indexed-chunks-v1"))
from chunks import fixture,pin
import hashlib,hmac,json,copy
KEY=b"synthetic manifest-trust fixture, not a secret"
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def seal(body,key=KEY):return {"body":body,"mac":hmac.new(key,canonical(body),hashlib.sha256).hexdigest()}
def check(env,trust):
    if trust is None:return "blocked-unknown-trust"
    if type(env) is not dict or set(env)!={"body","mac"} or type(env["body"]) is not dict or type(env["mac"]) is not str:return "blocked-shape"
    b=env["body"]
    if set(b)!={"scope","version","key_id","manifest"}:return "blocked-shape"
    if b["key_id"]!=trust["key_id"]:return "blocked-signer"
    if not hmac.compare_digest(env["mac"],seal(b,trust["key"])["mac"]):return "blocked-mac"
    if b["scope"]!=trust["scope"] or b["manifest"].get("scope")!=trust["scope"]:return "blocked-scope"
    if type(b["version"]) is not int or b["version"]!=trust["version"]:return "blocked-version"
    if pin(b["manifest"])!=trust["manifest_sha256"]:return "blocked-manifest-pin"
    return "verified-manifest-only"
def packet(data,expected,scope,manifest_pin,evidence):
    m,_=fixture(data,expected,scope);assert pin(m)==manifest_pin
    trusted={"scope":scope,"version":2,"key_id":"fixture-publisher","manifest_sha256":manifest_pin,"key":KEY}
    body={"scope":scope,"version":2,"key_id":"fixture-publisher","manifest":m};good=seal(body);rows=[]
    altered=copy.deepcopy(m);altered["whole_sha256"]="0"*64
    bad=copy.deepcopy(good);bad["body"]["manifest"]["whole_sha256"]="0"*64
    cases=[("normal",good,trusted,"verified-manifest-only"),("unknown-trust",good,None,"blocked-unknown-trust"),
           ("unknown-signer",seal({**body,"key_id":"other"}),trusted,"blocked-signer"),
           ("wrong-key",seal(body,b"wrong fixture key"),trusted,"blocked-mac"),
           ("tampered-without-resign",bad,trusted,"blocked-mac"),
           ("resigned-altered-manifest",seal({**body,"manifest":altered}),trusted,"blocked-manifest-pin"),
           ("resigned-wrong-scope",seal({**body,"scope":"other"}),trusted,"blocked-scope"),
           ("resigned-inner-wrong-scope",seal({**body,"manifest":{**m,"scope":"other"}}),trusted,"blocked-scope"),
           ("valid-old-version-replay",seal({**body,"version":1}),trusted,"blocked-version"),
           ("future-version",seal({**body,"version":3}),trusted,"blocked-version"),
           ("boolean-version",seal({**body,"version":True}),trusted,"blocked-version"),
           ("wrong-shape",{"body":body},trusted,"blocked-shape")]
    for label,env,t,want in cases:
        got=check(env,t);assert got==want,(label,got,want);rows.append({"case":label,"status":got,"task_authorized":False})
    # Correct old signed envelope plus a rolled-back trusted version admits; freshness depends independently retained trust.
    old=seal({**body,"version":1});assert check(old,{**trusted,"version":1})=="verified-manifest-only"
    return {"evidence_class":evidence,"manifest_pin":manifest_pin,"rows":rows,"co_rollback_old_trust_admits_manifest_only":True,
            "production_signer_authenticated":False,"secure_monotonic_trust":False,"native_devices":0,"actual_model_runs":0}

if __name__=="__main__":print(json.dumps(packet(b"synthetic-output"*257,"03455357696bb5e1766e013aaea27e2a743225a91e8602dc47afac3582c1c03c","local-synthetic-output-alpha-epoch4","6124915599ae67449a41cdc4b0fdadd0c2e98ec6eadd2d7ba35efa93a9e2058a","ACTUAL_HOST_LOCAL_MANIFEST_PROVENANCE_CONTROL"),indent=2))
