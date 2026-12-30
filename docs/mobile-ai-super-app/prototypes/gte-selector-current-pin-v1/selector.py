#!/usr/bin/env python3
"""Fixture selector current pin and generation versus rollback/self-rehash."""
import hashlib,json,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-versioned-no-overwrite-v1"))
from version import pack,setup,hashb,publish,set_selector,inspect_version,durable_write
def use(root,expected_pin,expected_generation):
    path=root/"current.json";raw=path.read_bytes()
    if hashb(raw)!=expected_pin:return None
    try:
        d=json.loads(raw)
        if set(d)!={"generation","version_sha256"} or type(d["generation"]) is not int or d["generation"]!=expected_generation:return None
        if json.dumps(d,sort_keys=True).encode()!=raw:return None
        p=bytes.fromhex(d["version_sha256"])
        if len(p)!=32:return None
    except (ValueError,TypeError,KeyError):return None
    result=inspect_version(root,p)
    return p.hex() if result is not None else None
def packet():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);a=pack(setup(768,32,"sparse",False));b=pack(setup(768,64,"sparse",False));_,ap=publish(root,a);_,bp=publish(root,b)
        assert set_selector(root,0,ap)=="selected";path=root/"current.json";old=path.read_bytes();oldpin=hashb(old)
        assert set_selector(root,1,bp)=="selected";current=path.read_bytes();curpin=hashb(current)
        assert use(root,curpin,2)==bp.hex()
        fake=json.dumps(dict(generation=2,version_sha256=ap.hex()),sort_keys=True).encode()
        durable_write(path,fake);assert use(root,curpin,2) is None and use(root,hashb(fake),2)==ap.hex()
        durable_write(path,old);assert use(root,curpin,2) is None and use(root,oldpin,1)==ap.hex()
        durable_write(path,current);assert use(root,oldpin,1) is None and use(root,curpin,1) is None
        malformed=json.dumps(dict(generation=True,version_sha256=bp.hex()),sort_keys=True).encode()
        durable_write(path,malformed);assert use(root,hashb(malformed),True) is None
        durable_write(path,current);durable_write(root/(bp.hex()+".pack"),b"tamper");assert use(root,curpin,2) is None
    return dict(evidence_class="ACTUAL_HOST_SELECTOR_CURRENT_PIN_SCOPE",active_current_accept=True,forged_generation_same_version_scope_independent_pin_denies=True,caller_self_rehash_wrong_version_accepts=True,rollback_current_pin_denies=True,co_rollback_expected_pin_and_generation_accepts=True,wrong_generation_and_boolean_denied=True,selected_version_mutation_denied=True,fixture_expected_pin_not_protected_authority=True,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
