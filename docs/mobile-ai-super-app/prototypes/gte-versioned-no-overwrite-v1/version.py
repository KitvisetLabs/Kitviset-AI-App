#!/usr/bin/env python3
"""Toy content-addressed no-overwrite versions and separate generation selector."""
import json,os,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-toy-pack-atomic-replace-v1"))
from replace import pack,setup,hashb,read_selected,durable_write
def inspect_version(root,p):
    f=root/(p.hex()+".pack")
    if not f.exists():return None
    raw=f.read_bytes()
    return raw if hashb(raw)==p and read_selected(raw,p,0,"doc","sparse") else None
def publish(root,raw):
    p=hashb(raw);target=root/(p.hex()+".pack");stage=root/"stage"
    if read_selected(raw,p,0,"doc","sparse") is None:return "invalid",p
    durable_write(stage,raw)
    try:os.link(stage,target);status="new-no-overwrite"
    except FileExistsError:status="idempotent" if inspect_version(root,p)==raw else "collision-hold"
    finally:stage.unlink()
    return status,p
def set_selector(root,expected_generation,p):
    path=root/"current.json";cur=json.loads(path.read_bytes()) if path.exists() else dict(generation=0)
    if cur["generation"]!=expected_generation:return "stale"
    if inspect_version(root,p) is None:return "invalid-version"
    data=json.dumps(dict(generation=expected_generation+1,version_sha256=p.hex()),sort_keys=True).encode()
    stage=root/"selector-stage";durable_write(stage,data);os.replace(stage,path)
    return "selected"
def packet():
    a=pack(setup(768,32,"sparse",False));b=pack(setup(768,64,"sparse",False));other=pack(setup(768,128,"sparse",False))
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);s,ap=publish(root,a);assert s=="new-no-overwrite";assert set_selector(root,0,ap)=="selected"
        s,bp=publish(root,b);assert s=="new-no-overwrite";assert set_selector(root,1,bp)=="selected"
        assert set_selector(root,1,ap)=="stale" and inspect_version(root,ap)==a
        assert publish(root,a)[0]=="idempotent"
        op=hashb(other);bad=root/(op.hex()+".pack");durable_write(bad,b"wrong")
        assert publish(root,other)[0]=="collision-hold" and bad.read_bytes()==b"wrong"
        assert set_selector(root,2,op)=="invalid-version"
        selected=json.loads((root/"current.json").read_bytes());assert selected["generation"]==2 and selected["version_sha256"]==bp.hex()
        # No-overwrite publication does not make a writable namespace immutable.
        durable_write(root/(bp.hex()+".pack"),b"mutated")
        assert inspect_version(root,bp) is None
        assert json.loads((root/"current.json").read_bytes())==selected
    return dict(evidence_class="ACTUAL_HOST_VERSIONED_NO_OVERWRITE_SCOPE",new_versions=2,idempotent_existing=True,wrong_existing_collision_denied=True,stale_selector_denied=True,invalid_version_selector_denied=True,old_version_retained=True,selected_mutation_detected_not_prevented=True,selector_generation=2,protected_namespace_or_crash_durability_not_established=True,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
