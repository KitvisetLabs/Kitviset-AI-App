#!/usr/bin/env python3
"""Host no-replace local file publish contract, explicit failure cleanup."""
import hashlib,json,os,tempfile
from pathlib import Path
DATA=b"synthetic-local-output"*257
def publish(root,case):
    stage=root/"pending";target=root/"accepted"
    if case=="destination-exists":target.write_bytes(b"prior-approved")
    try:
        with stage.open("xb") as f:
            f.write(DATA[:100])
            if case=="write-interrupted":raise OSError("synthetic interruption")
            f.write(DATA[100:]);f.flush();os.fsync(f.fileno())
        if case=="corrupt-stage":stage.write_bytes(DATA[:-1]+b"!")
        if hashlib.sha256(stage.read_bytes()).digest()!=hashlib.sha256(DATA).digest():return "denied-integrity"
        if case=="final-revoked":return "denied-final-permission"
        try:os.link(stage,target)
        except FileExistsError:return "denied-destination-exists"
        # Directory sync observed on host only; not an actual power loss test.
        stage.unlink()
        fd=os.open(root,os.O_DIRECTORY|os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)
        return "published-and-dir-fsync-host"
    except OSError:return "denied-write-interruption"
    finally:
        if stage.exists():stage.unlink()
def packet():
    rows=[]
    for case,want in [("normal","published-and-dir-fsync-host"),("destination-exists","denied-destination-exists"),
        ("write-interrupted","denied-write-interruption"),("corrupt-stage","denied-integrity"),("final-revoked","denied-final-permission")]:
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);status=publish(root,case);assert status==want
            assert not (root/"pending").exists()
            target=root/"accepted"
            if case=="normal":assert target.read_bytes()==DATA
            elif case=="destination-exists":assert target.read_bytes()==b"prior-approved"
            else:assert not target.exists()
            rows.append({"case":case,"status":status,"pending_exists":False,"accepted_exists":target.exists()})
    return {"evidence_class":"ACTUAL_HOST_LOCAL_NO_REPLACE_OUTPUT_PUBLICATION","rows":rows,"actual_directory_fsync":True,
            "actual_crash_durability":False,"native_devices":0,"real_user_data":0,"production_permission_enforced":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
