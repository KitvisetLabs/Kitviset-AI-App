#!/usr/bin/env python3
"""Synthetic atomic replace, quota and visibility versus durability boundary."""
import json,os,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-indexed-pack-coexistence-quota-v1"))
from index import pack,setup,hashb,read_selected
def durable_write(p,raw):
    with p.open("wb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
def publish(root,oldpin,candidate,cap,inject):
    current=root/"current";stage=root/"stage";newpin=hashb(candidate)
    if current.stat().st_size+len(candidate)>cap:return "quota-hold"
    durable_write(stage,candidate)
    if read_selected(stage.read_bytes(),newpin,0,"doc","sparse") is None:return "stage-hold"
    if inject=="before-replace":return "staged-not-published"
    if hashb(current.read_bytes())!=oldpin:return "stale-old-hold"
    if inject=="race":
        durable_write(current,pack(setup(768,64,"sparse",False)))
    os.replace(stage,current)
    if inject=="after-replace":return "visible-durability-unknown"
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return "directory-fsync-observed"
def packet():
    old=pack(setup(768,32,"sparse",False));new=pack(setup(768,128,"sparse",False));other=pack(setup(768,64,"sparse",False))
    rows=[]
    for label,cap,inject in [("quota",2000,None),("before",4000,"before-replace"),("normal",4000,None),("after",4000,"after-replace"),("stale",4000,None),("race",4000,"race")]:
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);current=root/"current";stage=root/"stage";durable_write(current,other if label=="stale" else old)
            result=publish(root,hashb(old),new,cap,inject)
            seen=current.read_bytes();visible="old" if seen==old else "new" if seen==new else "other" if seen==other else "invalid"
            rows.append(dict(case=label,cap_bytes=cap,outcome=result,current_visible=visible,stage_exists=stage.exists(),logical_current_bytes=len(seen),old_new_peak_bytes=len(old)+len(new)))
    assert [(r["outcome"],r["current_visible"]) for r in rows]==[("quota-hold","old"),("staged-not-published","old"),("directory-fsync-observed","new"),("visible-durability-unknown","new"),("stale-old-hold","other"),("directory-fsync-observed","new")]
    return dict(evidence_class="ACTUAL_HOST_TOY_PACK_ATOMIC_REPLACE",rows=rows,check_to_replace_race_overwrites_other=True,no_crash_or_powerloss_test=True,protected_namespace_or_external_authority=False,logical_quota_not_physical_allocation=True,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
