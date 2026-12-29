#!/usr/bin/env python3
"""Local independent persisted selector and final-permit ledgers."""
import sys
from pathlib import Path
base=Path(__file__).resolve().parent.parent
for folder in ("local-indexed-chunks-v1","local-checkpoint-freshness-v1","local-scoped-checkpoint-resume-v1","local-selector-ipc-v1","local-persistent-selector-v1"):
    sys.path.insert(0,str(base/folder))
from chunks import fixture,pin
from freshness import make,expected_head
from resume import resume
from selector import ask,verify,stop
from ledger import init,start_db
import json,sqlite3,tempfile
from pathlib import Path
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def init_permit(path,receipt):
    db=sqlite3.connect(path)
    try:
        with db:
            db.execute("CREATE TABLE permit(id INTEGER PRIMARY KEY CHECK(id=1),receipt TEXT,allowed INTEGER)")
            db.execute("INSERT INTO permit VALUES(1,?,1)",(canonical(receipt),))
    finally:db.close()
def revoke(path):
    db=sqlite3.connect(path)
    try:
        with db:db.execute("UPDATE permit SET allowed=0 WHERE id=1")
    finally:db.close()
def final_check(path,request):
    if not path.is_file():return "blocked-unknown-final-permit"
    db=sqlite3.connect(path)
    try:row=db.execute("SELECT receipt,allowed FROM permit WHERE id=1").fetchone()
    finally:db.close()
    if row is None:return "blocked-unknown-final-permit"
    if row[0]!=canonical(request):return "blocked-final-scope"
    return "fixture-permitted" if row[1]==1 else "blocked-final-revoked"
def use(root,m,records,body,tag,prefix,response,head,nonce,permit_path,request):
    selector=verify(response,m["scope"],nonce,head)
    if selector!="selector-evidence-only":return selector,False
    state=final_check(permit_path,request)
    if state!="fixture-permitted":return state,False
    (root/"prefix").write_bytes(prefix)
    result,_=resume(root,m,head,body,tag,len(prefix)+m["whole_length"],iter(records[body["next_index"]:]),True)
    return result,(root/"accepted").exists()
def packet(data,expected,scope,manifest_pin,evidence):
    m,records=fixture(data,expected,scope);assert pin(m)==manifest_pin
    body,tag,prefix=make(m,records,3,"current");head=expected_head(body)
    receipt={"scope":scope,"attempt_id":body["attempt_id"],"checkpoint_sha256":head["checkpoint_sha256"],"whole_sha256":expected}
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);s=root/"selector.db";p=root/"permit.db";init(s,head);init_permit(p,receipt);sold=s.read_bytes();pold=p.read_bytes()
        def run(label,response,nonce,path,request,want):
            dest=root/label;dest.mkdir();status,vis=use(dest,m,records,body,tag,prefix,response,head,nonce,path,request)
            assert status==want,(label,status);assert vis==(status=="resumed-whole-host-receipt")
            if vis:assert (dest/"accepted").read_bytes()==data
            rows.append({"case":label,"status":status,"visible":vis})
        conn,proc=start_db(s)
        try:
            captured=ask(conn,scope,"nonce-1")
            run("normal-before-revoke",captured,"nonce-1",p,receipt,"resumed-whole-host-receipt")
            conn.send({"op":"revoke"});assert conn.poll(5) and conn.recv()["status"]=="revoked"
        finally:stop(conn,proc)
        revoke(p)
        run("captured-after-final-revoke",captured,"nonce-1",p,receipt,"blocked-final-revoked")
        conn,proc=start_db(s)
        try:run("both-revoked",ask(conn,scope,"nonce-2"),"nonce-2",p,receipt,"blocked-revoked")
        finally:stop(conn,proc)
        s.write_bytes(sold)
        conn,proc=start_db(s)
        try:
            run("selector-only-rollback",ask(conn,scope,"nonce-3"),"nonce-3",p,receipt,"blocked-final-revoked")
            run("missing-permit",ask(conn,scope,"nonce-4"),"nonce-4",root/"none.db",receipt,"blocked-unknown-final-permit")
        finally:stop(conn,proc)
        p.write_bytes(pold);s.write_bytes(sold)
        conn,proc=start_db(s)
        try:
            run("wrong-final-scope",ask(conn,scope,"nonce-5"),"nonce-5",p,{**receipt,"scope":"other"},"blocked-final-scope")
            run("both-ledgers-rollback",ask(conn,scope,"nonce-6"),"nonce-6",p,receipt,"resumed-whole-host-receipt")
        finally:stop(conn,proc)
    return {"evidence_class":evidence,"rows":rows,"actual_sqlite_version":sqlite3.sqlite_version,
            "co_rollback_both_ordinary_ledgers_resumes":True,"actual_production_authority":False,"secure_monotonic_state":False,"native_devices":0}

if __name__=="__main__":print(json.dumps(packet(b"synthetic-output"*257,"03455357696bb5e1766e013aaea27e2a743225a91e8602dc47afac3582c1c03c","local-synthetic-output-alpha-epoch4","6124915599ae67449a41cdc4b0fdadd0c2e98ec6eadd2d7ba35efa93a9e2058a","ACTUAL_HOST_LOCAL_INDEPENDENT_FINAL_PERMIT_LEDGER"),indent=2))
