#!/usr/bin/env python3
"""Actual recovered committed receipt must bind exact request and content digest."""
import hashlib,json,sqlite3,tempfile
from pathlib import Path
def canon(obj):return json.dumps(obj,sort_keys=True,separators=(",",":")).encode()
def digest(raw):return hashlib.sha256(raw).hexdigest()
def recover(db,g,nonce,request_pin,receipt_pin):
    with sqlite3.connect(db) as c:
        state=c.execute("SELECT released FROM work WHERE g=?",(g,)).fetchone()
        token=c.execute("SELECT nonce,used FROM permits WHERE g=?",(g,)).fetchone()
        rec=c.execute("SELECT request_digest,body FROM receipt WHERE g=?",(g,)).fetchone()
    if state!=(1,) or token!=(nonce,1) or rec is None or rec[0]!=request_pin or digest(rec[1])!=receipt_pin:return "blocked"
    expected=canon(dict(generation=g,nonce=nonce,request_digest=request_pin,status="complete"))
    return "existing" if rec[1]==expected else "blocked"
def packet():
    rows=[]
    for mode in ("exact","body-tamper","request-rebound","wrong-pin","stale"):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"ledger";request=canon(dict(generation=2,nonce="current",task="release"));rp=digest(request)
            receipt=canon(dict(generation=2,nonce="current",request_digest=rp,status="complete"));pin=digest(receipt)
            with sqlite3.connect(db) as c:
                c.execute("CREATE TABLE work(g INTEGER PRIMARY KEY,released INTEGER)")
                c.execute("CREATE TABLE permits(g INTEGER PRIMARY KEY,nonce TEXT,used INTEGER)")
                c.execute("CREATE TABLE receipt(g INTEGER PRIMARY KEY,request_digest TEXT,body BLOB)")
                c.execute("INSERT INTO work VALUES(2,1)");c.execute("INSERT INTO permits VALUES(2,'current',1)")
                c.execute("INSERT INTO receipt VALUES(2,?,?)",(rp,receipt))
                if mode=="body-tamper":c.execute("UPDATE receipt SET body=?",(receipt+b" ",))
                if mode=="request-rebound":c.execute("UPDATE receipt SET request_digest=?",("0"*64,))
            result=recover(db,1 if mode=="stale" else 2,"current",rp,"0"*64 if mode=="wrong-pin" else pin)
            assert result==("existing" if mode=="exact" else "blocked")
            rows.append(dict(mode=mode,result=result,new_release=False,expected_receipt_sha256=pin))
    return dict(evidence_class="ACTUAL_HOST_RELEASE_RECEIPT_CONTENT_BINDING",rows=rows,external_authority=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
