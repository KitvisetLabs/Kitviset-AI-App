#!/usr/bin/env python3
"""Signed declarative fixture manifest inspection, no untrusted execution."""
import hashlib
import json
import re
import cryptography
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature
CAPS={"model.discovery","model.inference.local","user.file.read","user.media.read",
      "camera","microphone","local.notification","agent.message","network.noninference"}
FIELDS={"schema","package_id","version","publisher","key_id","runtime","entrypoint",
        "capabilities","payload_sha256","payload_size","license"}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def no_duplicates(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,"duplicate field");out[k]=v
    return out
def inspect(raw,signature,payload,trust):
    require(type(raw) is bytes and len(raw)<=4096 and type(payload) is bytes and len(payload)<=4096,"bounds")
    require(type(signature) is bytes and len(signature)==64,"signature length")
    m=json.loads(raw,object_pairs_hook=no_duplicates)
    require(type(m) is dict and set(m)==FIELDS and canonical(m)==raw,"schema/canonical encoding")
    require(m["schema"]=="fixture-1" and m["runtime"]=="declarative-ui-v1" and m["entrypoint"]=="ui.json","runtime or entrypoint")
    require(type(m["package_id"]) is str and re.fullmatch(r"[a-z][a-z0-9.-]{1,63}",m["package_id"]),"package id")
    require(type(m["version"]) is str and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+",m["version"]),"version")
    require(type(m["key_id"]) is str and m["key_id"] in trust,"untrusted key")
    owner,key=trust[m["key_id"]]
    require(m["publisher"]==owner,"publisher mismatch")
    try:key.verify(signature,raw)
    except InvalidSignature as e:raise ValueError("bad signature") from e
    caps=m["capabilities"]
    require(type(caps) is list and all(type(c) is str and c in CAPS for c in caps) and len(set(caps))==len(caps),"mandatory capabilities")
    require(type(m["payload_size"]) is int and m["payload_size"]==len(payload)
            and m["payload_sha256"]==hashlib.sha256(payload).hexdigest(),"payload integrity")
    p=json.loads(payload,object_pairs_hook=no_duplicates)
    require(type(p) is dict and set(p)=={"kind","text"} and p["kind"]=="text" and type(p["text"]) is str,"declarative text only")
    require(m["license"] is None or (type(m["license"]) is str and bool(m["license"])),"license declaration")
    return {"decision":"INSPECT_ONLY_NOT_INSTALL","license_status":"UNKNOWN_NOT_CLEARED" if m["license"] is None else "DECLARED_NOT_REVIEWED"}
def packet():
    # Fixed public test seed: NEVER a real publisher key.
    key=Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    other=Ed25519PrivateKey.from_private_bytes(bytes(range(1,33)))
    trust={"test-key":("fixture publisher",key.public_key())}
    p=canonical({"kind":"text","text":"synthetic declarative fixture"})
    m={"schema":"fixture-1","package_id":"fixture.chat","version":"1.0.0","publisher":"fixture publisher",
        "key_id":"test-key","runtime":"declarative-ui-v1","entrypoint":"ui.json","capabilities":["model.inference.local"],
        "payload_sha256":hashlib.sha256(p).hexdigest(),"payload_size":len(p),"license":"fixture-declared"}
    def signed(obj,pk=key):
        raw=canonical(obj);return raw,pk.sign(raw)
    def check(obj,pk=key,payload=p):
        raw,sig=signed(obj,pk);return inspect(raw,sig,payload,trust)
    positives=[]
    require(check(m)["license_status"]=="DECLARED_NOT_REVIEWED","declared status");positives.append("trusted signed fixture")
    require(check(dict(m,license=None))["license_status"]=="UNKNOWN_NOT_CLEARED","unknown status");positives.append("unknown license inspection only")
    raw,sig=signed(m)
    malicious=canonical({"kind":"native","text":"fixture"})
    negatives=[("wrong key",lambda:check(m,other)),("unknown key id",lambda:check(dict(m,key_id="other"))),
       ("publisher substitution",lambda:check(dict(m,publisher="other"))),
       ("tampered manifest",lambda:inspect(canonical(dict(m,version="1.0.1")),sig,p,trust)),
       ("tampered payload",lambda:inspect(raw,sig,p+b" ",trust)),
       ("unknown capability",lambda:check(dict(m,capabilities=["native.execute"]))),
       ("traversal entrypoint",lambda:check(dict(m,entrypoint="../ui.json"))),
       ("native runtime",lambda:check(dict(m,runtime="native"))),
       ("signed nondeclarative payload",lambda:check(dict(m,payload_sha256=hashlib.sha256(malicious).hexdigest(),payload_size=len(malicious)),payload=malicious)),
       ("missing signature",lambda:inspect(raw,b"",p,trust)),
       ("noncanonical manifest",lambda:inspect(raw+b" ",key.sign(raw+b" "),p,trust))]
    rejected=[]
    for label,fn in negatives:
        try:fn()
        except (ValueError,TypeError):rejected.append(label);continue
        raise AssertionError(label)
    return {"evidence_class":"HOST_ED25519_DECLARATIVE_INSPECTION_FIXTURE_ONLY","cryptography_version":cryptography.__version__,
            "positive":positives,"negative_rejected":rejected,"physical_devices":0,"packages_executed":0,"production_keys_used":0}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
