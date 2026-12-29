#!/usr/bin/env python3
"""Actual terminal event and reference closes in varied order, generation scope."""
import json,mmap,os,sqlite3,tempfile
from pathlib import Path
def update(db,kind,g,ref=None):
    with sqlite3.connect(db) as c:
        if kind=="terminal":return c.execute("UPDATE work SET terminal=1 WHERE generation=? AND terminal=0",(g,)).rowcount==1
        return c.execute("UPDATE refs SET closed=1 WHERE generation=? AND id=? AND closed=0",(g,ref)).rowcount==1
def ready(db,g):
    with sqlite3.connect(db) as c:
        state=c.execute("SELECT terminal,unknown FROM work WHERE generation=?",(g,)).fetchone()
        return bool(state==(1,0) and c.execute("SELECT COUNT(*) FROM refs WHERE generation=? AND closed=0",(g,)).fetchone()[0]==0)
def packet():
    rows=[]
    for order in (("terminal","map","dup"),("map","terminal","dup"),("map","dup","terminal")):
        for unknown in (0,1):
            with tempfile.TemporaryDirectory() as d:
                p=Path(d);db=p/"ledger";data=b"synthetic-order"*1024
                try:fd=os.open(p,os.O_TMPFILE|os.O_RDWR,0o600)
                except (AttributeError,OSError) as e:rows.append(dict(order=order,unknown=bool(unknown),supported=False,error=type(e).__name__));continue
                os.write(fd,data);os.fsync(fd);view=mmap.mmap(fd,len(data),access=mmap.ACCESS_READ);other=os.dup(fd);os.close(fd)
                with sqlite3.connect(db) as c:
                    c.execute("CREATE TABLE work(generation INTEGER PRIMARY KEY,terminal INTEGER,unknown INTEGER)")
                    c.execute("CREATE TABLE refs(generation INTEGER,id TEXT,closed INTEGER,PRIMARY KEY(generation,id))")
                    c.executemany("INSERT INTO work VALUES(?,0,?)",[(2,unknown),(3,1)])
                    c.executemany("INSERT INTO refs VALUES(?,?,0)",[(g,ref) for g in (2,3) for ref in ("map","dup")])
                assert not update(db,"terminal",1) and not update(db,"close",1,"map")
                progress=[]
                for event in order:
                    if event=="map":assert view[:]==data;view.close()
                    if event=="dup":os.lseek(other,0,0);assert os.read(other,len(data))==data;os.close(other)
                    kind="terminal" if event=="terminal" else "close";ref=None if event=="terminal" else event
                    assert update(db,kind,2,ref) and not update(db,kind,2,ref)
                    progress.append(ready(db,2))
                assert progress==[False,False,not bool(unknown)] and not ready(db,3)
                rows.append(dict(order=order,unknown=bool(unknown),supported=True,ready_after_each=progress,stale_and_duplicate_denied=True,new_generation_unready=True,actual_read_bytes=len(data)))
    return dict(evidence_class="ACTUAL_HOST_TERMINAL_CLOSURE_ORDER",rows=rows,unknown_reference_absence_proven=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
