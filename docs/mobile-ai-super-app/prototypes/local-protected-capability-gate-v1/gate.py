#!/usr/bin/env python3
"""Read-only local output audit, fail closed without protected freshness."""
import hashlib,json,os,platform,sqlite3,tempfile
from pathlib import Path
def audit(path,scope,expected_scope,expected):
    if scope!=expected_scope:return "blocked-scope"
    if expected is None:return "blocked-unknown-digest"
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(128),b""):h.update(b)
    return "read-only-match" if h.hexdigest()==expected else "blocked-digest"
def action(audit_status,selector,permit,capability):
    if audit_status!="read-only-match":return "blocked-evidence"
    if selector!="selector-evidence-only":return "blocked-selector"
    if permit!="fixture-permitted":return "blocked-final-permit"
    # This host fixture has no independent native attestation or protected current-state capability.
    # User/config booleans, ordinary file persistence, or device-node presence do not establish one.
    return "blocked-unverified-protected-freshness"
def packet(data,expected,scope,evidence):
    assert hashlib.sha256(data).hexdigest()==expected
    rows=[]
    for case,want in [("valid-readonly-no-capability","blocked-unverified-protected-freshness"),
        ("ordinary-sqlite-claim","blocked-unverified-protected-freshness"),("sealed-memfd-claim","blocked-unverified-protected-freshness"),
        ("self-asserted-native-protected","blocked-unverified-protected-freshness"),("device-node-presence-claim","blocked-unverified-protected-freshness"),
        ("selector-missing","blocked-selector"),("final-revoked","blocked-final-permit"),("final-unknown","blocked-final-permit"),
        ("wrong-scope","blocked-evidence"),("unknown-digest","blocked-evidence"),("wrong-bytes","blocked-evidence")]:
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"evidence";p.write_bytes(data if case!="wrong-bytes" else data[:-1]+bytes([data[-1]^1]))
            before=p.read_bytes();cap={"kind":case};s="blocked-unavailable" if case=="selector-missing" else "selector-evidence-only"
            permit="blocked-final-revoked" if case=="final-revoked" else ("blocked-unknown-permit" if case=="final-unknown" else "fixture-permitted")
            a=audit(p,"other" if case=="wrong-scope" else scope,scope,None if case=="unknown-digest" else expected)
            result=action(a,s,permit,cap);assert result==want and p.read_bytes()==before and not (root/"accepted").exists()
            rows.append({"case":case,"review_status":a,"action_status":result,"action_taken":False})
    return {"evidence_class":evidence,"rows":rows,"host_system":platform.system(),"sqlite_version":sqlite3.sqlite_version,
            "memfd_api_present":hasattr(os,"memfd_create"),"tpm_device_paths_present":{p:os.path.exists(p) for p in ("/dev/tpm0","/dev/tpmrm0")},
            "tpm_command_executed":False,"protected_freshness_verified":False,"native_devices":0,"real_user_data":0}

if __name__=="__main__":print(json.dumps(packet(b"synthetic-output"*257,"03455357696bb5e1766e013aaea27e2a743225a91e8602dc47afac3582c1c03c","local-synthetic-output-alpha-epoch4","ACTUAL_HOST_LOCAL_PROTECTED_CAPABILITY_FAIL_CLOSED"),indent=2))
