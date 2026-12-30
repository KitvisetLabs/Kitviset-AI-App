#!/usr/bin/env python3
"""Synthetic asymmetric source proof; trusted current selector remains a separate premise."""
import copy,json
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature
def payload(r):return b"kit-fixture-asymmetric-v1\0"+json.dumps(r,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def claim(source="A",epoch=2,field="pickup",value="synthetic storefront"):
    return dict(source=source,epoch=epoch,subject="fresh-grass",field=field,status="known",value=value)
def sign(r,key):return dict(record=r,signature=key.sign(payload(r)))
def verify(records,pubs,expected,epoch):
    if not expected or set(records)!=expected:return None,"incomplete source set"
    values=set()
    for id,entry in records.items():
        r=entry["record"]
        if r["source"]!=id or r["epoch"]!=epoch:return None,"source/epoch mismatch"
        try:pubs[id].verify(entry["signature"],payload(r))
        except InvalidSignature:return None,"invalid signature"
        if r["subject"]!="fresh-grass" or r["field"]!="pickup" or r["status"]!="known" or not r["value"]:return None,"scope/value mismatch"
        values.add(r["value"])
    if len(values)!=1:return None,"conflict"
    return next(iter(values)),"synthetic verified signature only"
def packet():
    a,b=(Ed25519PrivateKey.generate() for _ in range(2));pubs={"A":a.public_key(),"B":b.public_key()}
    good=sign(claim(),a);old=sign(claim(epoch=1),a);tamper=copy.deepcopy(good);tamper["record"]["value"]="changed"
    fake=Ed25519PrivateKey.from_private_bytes(pubs["A"].public_bytes_raw())
    forged=sign(claim(value="public-bytes-derived fake"),fake)
    cases=[
      ("exact",{"A":good},pubs,{"A"},2,"synthetic storefront"),
      ("tampered",{"A":tamper},pubs,{"A"},2,None),
      ("public-bytes-derived-signature",{"A":forged},pubs,{"A"},2,None),
      ("wrong-source-key",{"A":sign(claim(),b)},pubs,{"A"},2,None),
      ("old-with-current-selector",{"A":old},pubs,{"A"},2,None),
      ("selector-rollback-boundary",{"A":old},pubs,{"A"},1,"synthetic storefront"),
      ("missing-source",{"A":good},pubs,{"A","B"},2,None),
      ("complete-conflict",{"A":good,"B":sign(claim("B",value="other synthetic location"),b)},pubs,{"A","B"},2,None),
      ("verifier-key-substitution-boundary",{"A":forged},{"A":fake.public_key()},{"A"},2,"public-bytes-derived fake"),
    ]
    rows=[]
    for label,records,verifiers,expected,epoch,want in cases:
        value,reason=verify(records,verifiers,expected,epoch);assert value==want
        rows.append(dict(case=label,synthetic_value=value,reason=reason,real_answer_authorized=False))
    return dict(evidence_class="ACTUAL_HOST_THAI_CLAIM_ASYMMETRIC_PROOF",rows=rows,ephemeral_keys=True,private_keys_exported=False,protected_key_or_selector=False,actual_model_inference=0,native_devices=0,private_records=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
