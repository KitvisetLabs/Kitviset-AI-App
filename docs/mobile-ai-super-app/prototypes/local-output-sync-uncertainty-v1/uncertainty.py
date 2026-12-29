#!/usr/bin/env python3
"""Host injected post-link sync fault: visible is not durable or accepted."""
import hashlib,json,os,tempfile
from pathlib import Path
DATA=b"synthetic-local-output"*257
def publish(root,case):
    stage=root/"pending";target=root/"accepted";linked=False
    try:
        with stage.open("xb") as f:f.write(DATA);f.flush();os.fsync(f.fileno())
        if case=="pre-link-fault":raise OSError("injected before link")
        try:os.link(stage,target)
        except FileExistsError:return "existing-target-unresolved"
        linked=True;stage.unlink()
        fd=os.open(root,os.O_DIRECTORY|os.O_RDONLY)
        try:
            if case=="post-link-fsync-fault":raise OSError("injected directory sync error")
            os.fsync(fd)
        finally:os.close(fd)
        return "published-and-dir-fsync-host"
    except OSError:return "visible-durability-unconfirmed" if linked else "pre-publication-failure"
    finally:
        if stage.exists():stage.unlink()
def packet():
    rows=[]
    for case,want,visible in [("normal","published-and-dir-fsync-host",True),
                              ("pre-link-fault","pre-publication-failure",False),
                              ("post-link-fsync-fault","visible-durability-unconfirmed",True)]:
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);status=publish(root,case);target=root/"accepted"
            assert status==want and target.exists()==visible and not (root/"pending").exists()
            digest=hashlib.sha256(target.read_bytes()).hexdigest() if visible else None
            if visible:assert target.read_bytes()==DATA
            retry=None
            if case=="post-link-fsync-fault":retry=publish(root,"normal");assert retry=="existing-target-unresolved" and target.read_bytes()==DATA
            rows.append({"case":case,"status":status,"visible":visible,"sha256":digest,"retry_status":retry,"accepted":status=="published-and-dir-fsync-host"})
    return {"evidence_class":"ACTUAL_HOST_LOCAL_PUBLICATION_SYNC_UNCERTAINTY_CONTROL","rows":rows,"fault_injected":True,
            "actual_power_loss":False,"native_devices":0,"production_permission_enforced":False,"real_user_data":0}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
