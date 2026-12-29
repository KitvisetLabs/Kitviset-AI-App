#!/usr/bin/env python3
"""Actual generation-scoped terminal receipt with live refs and fail-closed unknown."""
import hashlib,json,mmap,os,sqlite3,tempfile
from pathlib import Path
def init(db):
    with sqlite3.connect(db) as c:c.execute("CREATE TABLE work(item TEXT PRIMARY KEY,generation INTEGER,terminal INTEGER,refs INTEGER,unknown INTEGER)")
def terminal(db,item,generation):
    with sqlite3.connect(db) as c:return c.execute("UPDATE work SET terminal=1 WHERE item=? AND generation=?",(item,generation)).rowcount==1
def release(db,item,generation):
    with sqlite3.connect(db) as c:return c.execute("DELETE FROM work WHERE item=? AND generation=? AND terminal=1 AND refs=0 AND unknown=0",(item,generation)).rowcount==1
def close_ref(db,item,generation):
    with sqlite3.connect(db) as c:return c.execute("UPDATE work SET refs=refs-1 WHERE item=? AND generation=? AND refs>0",(item,generation)).rowcount==1
def packet():
    rows=[]
    for unknown in (0,1):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);db=p/"ledger";init(db);data=b"synthetic-generation"*1024
            try:fd=os.open(p,os.O_TMPFILE|os.O_RDWR,0o600)
            except (AttributeError,OSError) as e:rows.append(dict(unknown=bool(unknown),supported=False,error=type(e).__name__));continue
            os.write(fd,data);os.fsync(fd);view=mmap.mmap(fd,len(data),access=mmap.ACCESS_READ);other=os.dup(fd);os.close(fd)
            with sqlite3.connect(db) as c:c.execute("INSERT INTO work VALUES('stage',2,0,2,?)",(unknown,))
            assert not terminal(db,"stage",1) and not release(db,"stage",1)
            assert terminal(db,"stage",2) and not release(db,"stage",2)
            assert hashlib.sha256(view[:]).digest()==hashlib.sha256(data).digest()
            view.close();assert close_ref(db,"stage",2) and not release(db,"stage",2)
            os.lseek(other,0,0);assert os.read(other,len(data))==data;os.close(other)
            assert not close_ref(db,"stage",1) and close_ref(db,"stage",2)
            accepted=release(db,"stage",2);assert accepted==not_bool(unknown)
            if accepted:
                with sqlite3.connect(db) as c:c.execute("INSERT INTO work VALUES('stage',3,0,0,0)")
                assert not terminal(db,"stage",2) and not release(db,"stage",2)
            rows.append(dict(unknown=bool(unknown),supported=True,stale_generation_denied=True,terminal_with_live_refs_denied=True,known_refs_closed=True,release_accepted=accepted,replay_against_new_generation_denied=accepted,actual_read_bytes=len(data)))
    return dict(evidence_class="ACTUAL_HOST_TERMINAL_GENERATION_GATE",rows=rows,unknown_reference_absence_proven=False,native_devices=0,actual_qwen_bytes=0)
def not_bool(x):return not bool(x)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
