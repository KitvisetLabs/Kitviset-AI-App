#!/usr/bin/env python3
"""Local SQLite checkpoint head fixture, not secure anti-rollback."""
import sys
from pathlib import Path
base=Path(__file__).resolve().parent.parent
for folder in ("local-indexed-chunks-v1","local-scoped-checkpoint-resume-v1","local-checkpoint-freshness-v1"):
    sys.path.insert(0,str(base/folder))
from chunks import fixture,pin
from freshness import make,expected_head,gate
from resume import resume
import json,sqlite3,tempfile
from pathlib import Path
def encode(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def init(path,head):
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE state(id INTEGER PRIMARY KEY CHECK(id=1),generation INTEGER,head TEXT)")
        db.execute("INSERT INTO state VALUES(1,1,?)",(encode(head),))
def read(path):
    if not path.is_file():return None
    with sqlite3.connect(path) as db:
        row=db.execute("SELECT generation,head FROM state WHERE id=1").fetchone()
        return (row[0],json.loads(row[1])) if row else None
def advance(path,old_generation,old_head,new_head):
    if old_head["scope"]!=new_head["scope"] or old_head["manifest_pin"]!=new_head["manifest_pin"]:return False
    if new_head["next_index"]<=old_head["next_index"]:return False
    with sqlite3.connect(path) as db:
        result=db.execute("UPDATE state SET generation=generation+1,head=? WHERE id=1 AND generation=? AND head=?",
                          (encode(new_head),old_generation,encode(old_head)))
        return result.rowcount==1
def execute(root,anchor,m,records,body,tag,prefix,permit):
    retained=read(anchor);verdict=gate(body,tag,retained[1] if retained else None)
    if verdict!="head-matched-fixture":return verdict,False
    (root/"prefix").write_bytes(prefix);result,_=resume(root,m,retained[1],body,tag,len(prefix)+m["whole_length"],iter(records[body["next_index"]:]),permit)
    return result,(root/"accepted").exists()
def packet(data,expected,scope,manifest_pin,evidence):
    m,records=fixture(data,expected,scope);assert pin(m)==manifest_pin
    old,ot,op=make(m,records,2,"attempt-1");new,nt,np=make(m,records,3,"attempt-2")
    oh,nh=expected_head(old),expected_head(new);rows=[]
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);anchor=root/"independent.db";init(anchor,oh);old_db=anchor.read_bytes()
        assert advance(anchor,1,oh,nh);assert read(anchor)==(2,nh)
        assert not advance(anchor,1,oh,nh) # stale CAS
        assert not advance(anchor,2,nh,oh) # decreasing index
        assert not advance(anchor,2,nh,{**nh,"scope":"other","next_index":4})
        for case,body,tag,prefix,permit,want in [
            ("current",new,nt,np,True,"resumed-whole-host-receipt"),
            ("local-correlated-rollback",old,ot,op,True,"blocked-freshness"),
            ("current-final-revoke",new,nt,np,False,"blocked-final-permit")]:
            local=root/case;local.mkdir();status,vis=execute(local,anchor,m,records,body,tag,prefix,permit)
            assert status==want and vis==(case=="current");rows.append({"case":case,"status":status,"visible":vis})
        local=root/"missing-anchor";local.mkdir();status,vis=execute(local,root/"missing.db",m,records,new,nt,np,True)
        assert status=="blocked-unknown-head" and not vis;rows.append({"case":"missing-anchor","status":status,"visible":vis})
        # Ordinary file-backed database is not a protected monotonic primitive.
        anchor.write_bytes(old_db);assert read(anchor)==(1,oh)
        local=root/"all-rollback";local.mkdir();status,vis=execute(local,anchor,m,records,old,ot,op,True)
        assert status=="resumed-whole-host-receipt" and vis and (local/"accepted").read_bytes()==data
        rows.append({"case":"all-correlated-rollback-including-anchor","status":status,"visible":vis})
    return {"evidence_class":evidence,"rows":rows,"stale_cas_blocked":True,"regression_blocked":True,"wrong_scope_update_blocked":True,
            "actual_sqlite_version":sqlite3.sqlite_version,"secure_monotonic_storage":False,"native_devices":0,"actual_production_authority":False}

if __name__=="__main__":print(json.dumps(packet(b"synthetic-output"*257,"03455357696bb5e1766e013aaea27e2a743225a91e8602dc47afac3582c1c03c","local-synthetic-output-alpha-epoch4","6124915599ae67449a41cdc4b0fdadd0c2e98ec6eadd2d7ba35efa93a9e2058a","ACTUAL_HOST_LOCAL_INDEPENDENT_CHECKPOINT_ANCHOR"),indent=2))
