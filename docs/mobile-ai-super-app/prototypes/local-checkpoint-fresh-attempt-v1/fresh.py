#!/usr/bin/env python3
"""Fail-closed local fresh attempt under unknown checkpoint head."""
import sys
from pathlib import Path
base=Path(__file__).resolve().parent.parent
for folder in ("local-indexed-chunks-v1","local-scoped-checkpoint-resume-v1","local-checkpoint-freshness-v1"):
    sys.path.insert(0,str(base/folder))
from chunks import fixture,pin
from freshness import make,expected_head,gate
from resume import resume,tagged
import json,tempfile
from pathlib import Path
def begin(root,m,records,old,challenge,request,known_head,approved,quota,permit):
    if known_head is not None:return "blocked-known-head"
    if approved is not True:return "blocked-explicit-approval"
    if challenge is None:return "blocked-unknown-challenge"
    if request!=challenge or challenge["scope"]!=m["scope"] or challenge["prior_attempt"]!=old["attempt_id"]:return "blocked-scope-or-challenge"
    if challenge["new_attempt"]==old["attempt_id"]:return "blocked-reused-attempt"
    if type(quota) is not int or quota<m["whole_length"]:return "blocked-quota"
    # Quarantine old prefix, start at zero under a different attempt. Do not delete prior evidence.
    fresh=root/"fresh";fresh.mkdir();body,tag,prefix=make(m,records,0,challenge["new_attempt"])
    assert prefix==b""
    current=expected_head(body)
    assert gate(old,tagged(old),current)!="head-matched-fixture"
    (fresh/"prefix").write_bytes(prefix)
    status,_=resume(fresh,m,current,body,tag,quota,iter(records),permit)
    return status
def packet(data,expected,scope,manifest_pin,evidence):
    m,records=fixture(data,expected,scope);assert pin(m)==manifest_pin
    old,ot,op=make(m,records,3,"prior-attempt")
    challenge={"scope":scope,"prior_attempt":"prior-attempt","new_attempt":"fresh-challenge-fixture","intent":"rerun-from-zero"}
    rows=[]
    for case,want in [("fresh-approved","resumed-whole-host-receipt"),("known-head","blocked-known-head"),
        ("no-approval","blocked-explicit-approval"),("unknown-challenge","blocked-unknown-challenge"),
        ("wrong-scope","blocked-scope-or-challenge"),("wrong-challenge","blocked-scope-or-challenge"),
        ("reused-attempt","blocked-reused-attempt"),("unknown-quota","blocked-quota"),
        ("short-quota","blocked-quota"),("late-revoke","blocked-final-permit")]:
        c=challenge;r=challenge;head=None;quota=len(data)
        if case=="known-head":head=expected_head(old)
        if case=="unknown-challenge":c=None
        if case=="wrong-scope":r={**challenge,"scope":"other"}
        if case=="wrong-challenge":r={**challenge,"new_attempt":"wrong"}
        if case=="reused-attempt":c=r={**challenge,"new_attempt":old["attempt_id"]}
        if case=="unknown-quota":quota=None
        if case=="short-quota":quota-=1
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"quarantined-prefix").write_bytes(op)
            status=begin(root,m,records,old,c,r,head,case!="no-approval",quota,case!="late-revoke")
            assert status==want and (root/"quarantined-prefix").read_bytes()==op
            target=root/"fresh"/"accepted";assert target.exists()==(case=="fresh-approved")
            if target.exists():assert target.read_bytes()==data
            rows.append({"case":case,"status":status,"visible":target.exists(),"old_prefix_preserved":True})
    return {"evidence_class":evidence,"rows":rows,"old_prefix_bytes":len(op),"fresh_start_prefix_bytes":0,
            "synthetic_explicit_authority":True,"secure_fresh_challenge":False,"actual_native_owner_auth":False,"native_devices":0,
            "actual_user_data_deleted":False,"actual_crash_durability":False}

if __name__=="__main__":print(json.dumps(packet(b"synthetic-output"*257,"03455357696bb5e1766e013aaea27e2a743225a91e8602dc47afac3582c1c03c","local-synthetic-output-alpha-epoch4","6124915599ae67449a41cdc4b0fdadd0c2e98ec6eadd2d7ba35efa93a9e2058a","ACTUAL_HOST_LOCAL_FAIL_CLOSED_FRESH_ATTEMPT"),indent=2))
