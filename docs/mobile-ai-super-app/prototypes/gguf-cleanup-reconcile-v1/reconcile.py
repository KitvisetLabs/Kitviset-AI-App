#!/usr/bin/env python3
"""Host reconciliation after cleanup uncertainty with separate recorded intent."""
import json,sqlite3,tempfile,os,sys
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/"gguf-atomic-staging-reservation-v1"))
from reserve import prepare,reserve,release
def intent(db,path,identity):
    with sqlite3.connect(db) as c:
        c.execute("CREATE TABLE cleanup(item TEXT PRIMARY KEY, path TEXT, dev INTEGER, ino INTEGER)")
        c.execute("INSERT INTO cleanup VALUES(?,?,?,?)",("stage",path.name,*identity))
def reconcile(db,root,path):
    with sqlite3.connect(db) as c:
        row=c.execute("SELECT path,dev,ino FROM cleanup WHERE item='stage'").fetchone()
    if row is None or row[0]!=path.name:return "blocked-no-intent"
    try:st=path.lstat()
    except FileNotFoundError:st=None
    if st is not None:return "blocked-present-or-replaced"
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    with sqlite3.connect(db,isolation_level=None) as c:
        c.execute("BEGIN IMMEDIATE")
        assert c.execute("DELETE FROM leases WHERE item='stage'").rowcount==1
        assert c.execute("DELETE FROM cleanup WHERE item='stage'").rowcount==1
        c.execute("COMMIT")
    return "released-after-reconcile"
def packet():
    rows=[]
    for case in ("absent-with-intent","present","replacement","absent-no-intent"):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);db=root/"lease.sqlite";p=root/"stage";prepare(db)
            assert reserve(db,"stage",1024,2048,3072,1024)=="reserved"
            p.write_bytes(b"x"*1024);st=p.lstat()
            if case!="absent-no-intent":intent(db,p,(st.st_dev,st.st_ino))
            else:
                with sqlite3.connect(db) as c:c.execute("CREATE TABLE cleanup(item TEXT PRIMARY KEY,path TEXT,dev INTEGER,ino INTEGER)")
            if case.startswith("absent"):p.unlink()
            if case=="replacement":p.rename(root/"owned-old");p.write_bytes(b"unowned")
            result=reconcile(db,root,p)
            if case=="absent-with-intent":
                assert result=="released-after-reconcile" and reconcile(db,root,p)=="blocked-no-intent"
            else:assert result.startswith("blocked")
            retry=reserve(db,"other",1024,2048,3072,1024)
            assert retry==("reserved" if case=="absent-with-intent" else "blocked-aggregate")
            if case=="replacement":assert p.read_bytes()==b"unowned"
            rows.append(dict(case=case,status=result,retry=retry,stage_visible=p.exists(),publication=False))
    return dict(evidence_class="ACTUAL_HOST_CLEANUP_RECONCILE",rows=rows,protected_freshness=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
