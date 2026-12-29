#!/usr/bin/env python3
"""Local resumed publication sync uncertainty; synthetic host fixture."""
import sys
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"local-indexed-chunks-v1"));sys.path.insert(0,str(base/"local-scoped-checkpoint-resume-v1"))
from chunks import fixture,pin,sha
from resume import checkpoint,resume
import hashlib,json,os,tempfile
from pathlib import Path
def reconcile(root,request,expected,permit,inject=False):
    if permit is not True:return "blocked-final-permit"
    if expected is None or request!=expected:return "blocked-scope"
    target=root/"accepted"
    if not target.exists():return "missing-output"
    with target.open("rb") as f:
        if sha(f.read())!=expected["whole_sha256"]:return "blocked-digest"
        os.fsync(f.fileno());fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
        try:
            if inject:raise OSError("injected reconcile sync failure")
            os.fsync(fd)
        except OSError:return "visible-durability-unconfirmed"
        finally:os.close(fd)
        f.seek(0)
        if sha(f.read())!=expected["whole_sha256"]:return "blocked-digest"
    return "reconciled-host-sync"
def packet(data,expected,scope,manifest_pin,evidence):
    m,records=fixture(data,expected,scope);assert pin(m)==manifest_pin
    body,tag,prefix=checkpoint(m,records,3);trust={"scope":scope,"manifest_pin":manifest_pin,"version":2,"next_index":3}
    receipt={"scope":scope,"manifest_pin":manifest_pin,"whole_sha256":expected,"version":2};rows=[]
    for case,want in [("normal","resumed-whole-host-receipt"),("wrong-scope","blocked-scope"),("revoke","blocked-final-permit"),
                      ("post-link-fault","visible-durability-unconfirmed")]:
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"prefix").write_bytes(prefix);t=trust if case!="wrong-scope" else {**trust,"scope":"other"}
            status,n=resume(root,m,t,body,tag,len(prefix)+len(data),iter(records[3:]),case!="revoke",case=="post-link-fault")
            assert status==want;target=root/"accepted";visible=target.exists()
            assert visible==(case in ("normal","post-link-fault"))
            assert (root/"prefix").read_bytes()==prefix and not (root/"new-pending").exists()
            row={"case":case,"status":status,"visible":visible,"host_receipt":status=="resumed-whole-host-receipt"}
            if case=="post-link-fault":
                assert target.read_bytes()==data
                retry,_=resume(root,m,trust,body,tag,len(prefix)+len(data),iter(records[3:]),True)
                assert retry=="existing-unresolved"
                tests=[("wrong-scope",{**receipt,"scope":"other"},True,False,"blocked-scope"),
                       ("revoked",receipt,False,False,"blocked-final-permit"),
                       ("sync-failure",receipt,True,True,"visible-durability-unconfirmed"),
                       ("proper",receipt,True,False,"reconciled-host-sync")]
                row["retry"]=retry;row["reconcile"]=[]
                for lab,request,allowed,inj,w in tests:
                    got=reconcile(root,request,receipt,allowed,inj);assert got==w and target.read_bytes()==data
                    row["reconcile"].append({"case":lab,"status":got})
            rows.append(row)
    return {"evidence_class":evidence,"rows":rows,"prefix_bytes":len(prefix),"whole_bytes":len(data),
            "actual_power_loss":False,"injected_sync_failure":True,"real_owner_authorization":False,"native_devices":0}

if __name__=="__main__":print(json.dumps(packet(b"synthetic-output"*257,"03455357696bb5e1766e013aaea27e2a743225a91e8602dc47afac3582c1c03c","local-synthetic-output-alpha-epoch4","6124915599ae67449a41cdc4b0fdadd0c2e98ec6eadd2d7ba35efa93a9e2058a","ACTUAL_HOST_LOCAL_RESUMED_PUBLICATION_SYNC"),indent=2))
