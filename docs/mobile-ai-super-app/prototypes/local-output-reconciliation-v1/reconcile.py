#!/usr/bin/env python3
"""Explicitly scoped local output recovery; no blind publish retry."""
import hashlib,json,os,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"local-output-sync-uncertainty-v1"))
from uncertainty import DATA,publish
def sha(data):return hashlib.sha256(data).hexdigest()
def reconcile(root,request,record,owner_approved,fail=False):
    if owner_approved is not True:return "blocked-owner-confirmation"
    if record is None:return "blocked-unknown-receipt"
    if request!=record:return "blocked-scope-mismatch"
    target=root/"accepted"
    if not target.exists():return "missing-output"
    with target.open("rb") as f:
        if sha(f.read())!=record["sha256"]:return "blocked-digest-mismatch"
        os.fsync(f.fileno())
        fd=os.open(root,os.O_DIRECTORY|os.O_RDONLY)
        try:
            if fail:raise OSError("injected reconcile sync fault")
            os.fsync(fd)
        except OSError:return "visible-durability-unconfirmed"
        finally:os.close(fd)
        f.seek(0)
        if sha(f.read())!=record["sha256"]:return "blocked-digest-mismatch"
    return "reconciled-host-sync"
def packet():
    trusted={"task":"synthetic-local-task","epoch":7,"scope":"alpha","sha256":sha(DATA)}
    rows=[]
    for case,want in [("approved","reconciled-host-sync"),("no-owner-confirmation","blocked-owner-confirmation"),
        ("unknown-record","blocked-unknown-receipt"),("wrong-scope","blocked-scope-mismatch"),("wrong-epoch","blocked-scope-mismatch"),
        ("corrupt","blocked-digest-mismatch"),("missing","missing-output"),("repeat-sync-failure","visible-durability-unconfirmed")]:
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);assert publish(root,"post-link-fsync-fault")=="visible-durability-unconfirmed"
            target=root/"accepted";request=trusted;record=trusted
            if case=="unknown-record":record=None
            if case=="wrong-scope":request={**trusted,"scope":"beta"}
            if case=="wrong-epoch":request={**trusted,"epoch":6}
            if case=="corrupt":target.write_bytes(DATA[:-1]+b"!")
            if case=="missing":target.unlink()
            before=target.read_bytes() if target.exists() else None
            result=reconcile(root,request,record,case!="no-owner-confirmation",case=="repeat-sync-failure")
            assert result==want and (target.read_bytes() if target.exists() else None)==before
            rows.append({"case":case,"status":result,"visible":target.exists(),"accepted":result=="reconciled-host-sync"})
    return {"evidence_class":"ACTUAL_HOST_LOCAL_SCOPED_OUTPUT_RECONCILIATION","rows":rows,"owner_approval_fixture_only":True,
            "concurrent_hostile_path_test":False,"actual_crash_durability":False,"native_devices":0,"real_user_data":0}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
