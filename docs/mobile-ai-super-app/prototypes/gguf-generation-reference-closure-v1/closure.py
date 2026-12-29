#!/usr/bin/env python3
"""Actual unique generation/reference closure order and idempotence."""
import json,mmap,os,sqlite3,tempfile
from pathlib import Path
def close(db,g,ref):
    with sqlite3.connect(db) as c:return c.execute("UPDATE refs SET closed=1 WHERE generation=? AND id=? AND closed=0",(g,ref)).rowcount==1
def ready(db,g):
    with sqlite3.connect(db) as c:
        state=c.execute("SELECT terminal,unknown FROM work WHERE generation=?",(g,)).fetchone()
        return bool(state and state==(1,0) and c.execute("SELECT COUNT(*) FROM refs WHERE generation=? AND closed=0",(g,)).fetchone()[0]==0)
def packet():
    rows=[]
    for unknown in (0,1):
        for order in (("map","dup"),("dup","map")):
            with tempfile.TemporaryDirectory() as d:
                p=Path(d);db=p/"ledger";data=b"synthetic-closure"*1024
                try:fd=os.open(p,os.O_TMPFILE|os.O_RDWR,0o600)
                except (AttributeError,OSError) as e:rows.append(dict(unknown=bool(unknown),supported=False,error=type(e).__name__));continue
                os.write(fd,data);os.fsync(fd);view=mmap.mmap(fd,len(data),access=mmap.ACCESS_READ);other=os.dup(fd);os.close(fd)
                with sqlite3.connect(db) as c:
                    c.execute("CREATE TABLE refs(generation INTEGER,id TEXT,closed INTEGER,PRIMARY KEY(generation,id))")
                    c.executemany("INSERT INTO refs VALUES(?,?,0)",[(2,"map"),(2,"dup"),(3,"map"),(3,"dup")])
                    c.execute("CREATE TABLE work(generation INTEGER PRIMARY KEY,terminal INTEGER,unknown INTEGER)")
                    c.executemany("INSERT INTO work VALUES(?,1,?)",[(2,unknown),(3,1)])
                assert not close(db,1,"map") and not close(db,2,"wrong") and not ready(db,2)
                for pos,ref in enumerate(order):
                    if ref=="map":assert view[:]==data;view.close()
                    else:os.lseek(other,0,0);assert os.read(other,len(data))==data;os.close(other)
                    assert close(db,2,ref) and not close(db,2,ref)
                    if pos==0:assert not ready(db,2)
                assert ready(db,2)==(not unknown) and not ready(db,3)
                with sqlite3.connect(db) as c:assert c.execute("SELECT COUNT(*) FROM refs WHERE generation=3 AND closed=0").fetchone()[0]==2
                rows.append(dict(unknown=bool(unknown),supported=True,closure_order=order,duplicate_and_wrong_generation_denied=True,new_generation_untouched=True,known_refs_closed=True,release_candidate=ready(db,2),actual_read_bytes=len(data)))
    return dict(evidence_class="ACTUAL_HOST_GENERATION_REFERENCE_CLOSURE",rows=rows,unknown_reference_absence_proven=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
