#!/usr/bin/env python3
"""Root-signed synthetic selector distinguishes signed source proof from root trust."""
import copy,json,sys
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"thai-claim-asymmetric-proof-v1"))
from proof import claim,sign,verify
def encoded(m):return b"kit-synthetic-selector-v1\0"+json.dumps(m,sort_keys=True,separators=(",",":")).encode()
def selector(root,epoch,keys):
    m=dict(epoch=epoch,subject="fresh-grass",field="pickup",keys={k:v.public_key().public_bytes_raw().hex() for k,v in keys.items()})
    return dict(manifest=m,signature=root.sign(encoded(m)))
def gate(env,root_pub,highwater,records):
    if root_pub is None or highwater is None:return None,"independent root or freshness absent"
    m=env["manifest"]
    try:root_pub.verify(env["signature"],encoded(m))
    except InvalidSignature:return None,"selector signature"
    if m["epoch"]!=highwater or m["subject"]!="fresh-grass" or m["field"]!="pickup":return None,"selector scope/epoch"
    keys={k:Ed25519PublicKey.from_public_bytes(bytes.fromhex(v)) for k,v in m["keys"].items()}
    return verify(records,keys,set(keys),highwater)
def packet():
    root,a,b,fake=(Ed25519PrivateKey.generate() for _ in range(4));pub=root.public_key()
    cur=selector(root,2,{"A":a});old=selector(root,1,{"A":a});expanded=selector(root,2,{"A":a,"B":b})
    good=sign(claim(),a);oldclaim=sign(claim(epoch=1),a);forged=sign(claim(value="synthetic forged"),fake)
    altered=copy.deepcopy(cur);altered["manifest"]["keys"]["A"]=fake.public_key().public_bytes_raw().hex()
    fake_root=selector(fake,2,{"A":fake})
    cases=[
      ("exact",cur,pub,2,{"A":good},"synthetic storefront"),
      ("altered-source-key",altered,pub,2,{"A":forged},None),
      ("new-untrusted-root",fake_root,pub,2,{"A":forged},None),
      ("old-signed-current-epoch",old,pub,2,{"A":oldclaim},None),
      ("missing-freshness",cur,pub,None,{"A":good},None),
      ("missing-root",cur,None,2,{"A":good},None),
      ("signed-expanded-missing-source",expanded,pub,2,{"A":good},None),
      ("ordinary-highwater-co-rollback",old,pub,1,{"A":oldclaim},"synthetic storefront"),
      ("root-substitution-boundary",fake_root,fake.public_key(),2,{"A":forged},"synthetic forged"),
    ]
    rows=[]
    for name,env,key,epoch,records,want in cases:
        v,reason=gate(env,key,epoch,records);assert v==want
        rows.append(dict(case=name,synthetic_value=v,reason=reason,real_answer_authorized=False))
    return dict(evidence_class="ACTUAL_HOST_THAI_CLAIM_ROOT_SELECTOR",rows=rows,ephemeral_keys=True,protected_root_or_highwater=False,actual_model_inference=0,native_devices=0,private_records=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
