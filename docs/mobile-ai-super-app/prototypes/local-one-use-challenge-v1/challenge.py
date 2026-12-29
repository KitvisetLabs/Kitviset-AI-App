#!/usr/bin/env python3
"""SQLite one-use local challenge fixture; ordinary ledger can roll back."""
import sys
from pathlib import Path
base=Path(__file__).resolve().parent.parent
for folder in ("local-indexed-chunks-v1","local-checkpoint-freshness-v1","local-scoped-checkpoint-resume-v1","local-checkpoint-fresh-attempt-v1"):
    sys.path.insert(0,str(base/folder))
from chunks import fixture,pin
from freshness import make
from fresh import begin
import json,sqlite3,tempfile
from pathlib import Path
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def init(path,challenge):
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE permit(id TEXT PRIMARY KEY,body TEXT,used INTEGER CHECK(used IN (0,1)))")
        db.execute("INSERT INTO permit VALUES(?,?,0)",(challenge["new_attempt"],canon(challenge)))
def redeem(path,request,approved):
    if approved is not True:return "blocked-approval"
    if not path.is_file():return "blocked-unknown-ledger"
    with sqlite3.connect(path) as db:
        row=db.execute("UPDATE permit SET used=1 WHERE id=? AND body=? AND used=0",
                       (request["new_attempt"],canon(request)))
        return "redeemed" if row.rowcount==1 else "blocked-replay-or-scope"
def attempt(root,ledger,m,records,old,op,challenge,request,approved,permit):
    status=redeem(ledger,request,approved)
    if status!="redeemed":return status,False
    (root/"quarantined-prefix").write_bytes(op)
    status=begin(root,m,records,old,challenge,request,None,approved,m["whole_length"],permit)
    assert (root/"quarantined-prefix").read_bytes()==op
    return status,(root/"fresh"/"accepted").exists()
def packet(data,expected,scope,manifest_pin,evidence):
    m,records=fixture(data,expected,scope);assert pin(m)==manifest_pin
    old,_,op=make(m,records,3,"prior-attempt")
    challenge={"scope":scope,"prior_attempt":"prior-attempt","new_attempt":"one-use-fixture","intent":"rerun-from-zero"}
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);ledger=root/"permit.db";init(ledger,challenge);unspent=ledger.read_bytes()
        cases=[("wrong-scope",{**challenge,"scope":"other"},True,True,"blocked-replay-or-scope"),
               ("no-approval",challenge,False,True,"blocked-approval"),
               ("first",challenge,True,True,"resumed-whole-host-receipt"),
               ("replay",challenge,True,True,"blocked-replay-or-scope")]
        for lab,request,approved,permit,want in cases:
            r=root/lab;r.mkdir();status,visible=attempt(r,ledger,m,records,old,op,challenge,request,approved,permit)
            assert status==want and visible==(lab=="first");rows.append({"case":lab,"status":status,"visible":visible})
        ledger.write_bytes(unspent)
        r=root/"ledger-rollback";r.mkdir();status,visible=attempt(r,ledger,m,records,old,op,challenge,challenge,True,True)
        assert status=="resumed-whole-host-receipt" and visible;rows.append({"case":"ledger-rollback","status":status,"visible":visible})
        ledger2=root/"revoke.db";init(ledger2,challenge)
        for lab,permit,want in [("late-revoked",False,"blocked-final-permit"),("retry-after-revoke",True,"blocked-replay-or-scope")]:
            r=root/lab;r.mkdir();status,visible=attempt(r,ledger2,m,records,old,op,challenge,challenge,True,permit)
            assert status==want and not visible;rows.append({"case":lab,"status":status,"visible":visible})
        assert redeem(root/"absent.db",challenge,True)=="blocked-unknown-ledger"
        rows.append({"case":"missing-ledger","status":"blocked-unknown-ledger","visible":False})
    return {"evidence_class":evidence,"rows":rows,"actual_sqlite_version":sqlite3.sqlite_version,
            "ordinary_ledger_rollback_replay_succeeded":True,"secure_monotonic_storage":False,"production_owner_authority":False,"native_devices":0}

if __name__=="__main__":print(json.dumps(packet(b"synthetic-output"*257,"03455357696bb5e1766e013aaea27e2a743225a91e8602dc47afac3582c1c03c","local-synthetic-output-alpha-epoch4","6124915599ae67449a41cdc4b0fdadd0c2e98ec6eadd2d7ba35efa93a9e2058a","ACTUAL_HOST_LOCAL_ONE_USE_CHALLENGE"),indent=2))
