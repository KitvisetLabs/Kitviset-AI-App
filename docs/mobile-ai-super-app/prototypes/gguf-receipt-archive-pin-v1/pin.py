#!/usr/bin/env python3
"""Independent exact Git blob of prior receipt observation, ordinary host fixture."""
import hashlib,json,sqlite3,sys,tempfile
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-release-receipt-content-binding-v1"))
from binding import canon,digest,recover
PATH=base/"gguf-release-receipt-content-binding-v1/validation-result.json"
BLOB="f6624795f7dd84bc658868241ef99faeb6740bbf"
def parse(raw):
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=BLOB:return None
    return json.loads(raw)
def packet():
    raw=PATH.read_bytes();observed=parse(raw);assert observed and observed["evidence_class"]=="ACTUAL_HOST_RELEASE_RECEIPT_CONTENT_BINDING"
    assert parse(raw+b"\n") is None
    pin=next(r["expected_receipt_sha256"] for r in observed["rows"] if r["mode"]=="exact")
    req=canon(dict(generation=2,nonce="current",task="release"));rp=digest(req)
    body=canon(dict(generation=2,nonce="current",request_digest=rp,status="complete"));assert digest(body)==pin
    rows=[]
    for mode in ("exact","different-body","different-request"):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"ledger"
            with sqlite3.connect(db) as c:
                c.execute("CREATE TABLE work(g INTEGER PRIMARY KEY,released INTEGER)")
                c.execute("CREATE TABLE permits(g INTEGER PRIMARY KEY,nonce TEXT,used INTEGER)")
                c.execute("CREATE TABLE receipt(g INTEGER PRIMARY KEY,request_digest TEXT,body BLOB)")
                c.execute("INSERT INTO work VALUES(2,1)");c.execute("INSERT INTO permits VALUES(2,'current',1)")
                c.execute("INSERT INTO receipt VALUES(2,?,?)",(rp if mode!="different-request" else "0"*64,body if mode!="different-body" else body+b" "))
            result=recover(db,2,"current",rp,pin);assert result==("existing" if mode=="exact" else "blocked")
            rows.append(dict(mode=mode,result=result,observed_digest_pin=pin,new_release=False))
    return dict(evidence_class="ACTUAL_HOST_RECEIPT_ARCHIVE_PIN",rows=rows,git_blob_sha1=BLOB,altered_archive_denied=True,external_authority=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
