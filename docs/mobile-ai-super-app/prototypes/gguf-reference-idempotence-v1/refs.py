#!/usr/bin/env python3
"""Actual duplicate close receipt cannot consume another distinct live reference."""
import json,mmap,os,sqlite3,tempfile
from pathlib import Path
def packet():
    rows=[]
    for mode in ("unsafe-counter","reference-id-gate"):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);db=p/"ledger";data=b"synthetic-reference"*1024
            try:fd=os.open(p,os.O_TMPFILE|os.O_RDWR,0o600)
            except (AttributeError,OSError) as e:rows.append(dict(mode=mode,supported=False,error=type(e).__name__));continue
            os.write(fd,data);os.fsync(fd);view=mmap.mmap(fd,len(data),access=mmap.ACCESS_READ);other=os.dup(fd);os.close(fd)
            with sqlite3.connect(db) as c:
                c.execute("CREATE TABLE refs(id TEXT PRIMARY KEY,closed INTEGER)")
                c.executemany("INSERT INTO refs VALUES(?,0)",[("map",),("dup",)])
                c.execute("CREATE TABLE work(refs INTEGER)");c.execute("INSERT INTO work VALUES(2)")
            view.close()
            with sqlite3.connect(db) as c:
                if mode=="unsafe-counter":
                    c.execute("UPDATE work SET refs=refs-1 WHERE refs>0")
                    c.execute("UPDATE work SET refs=refs-1 WHERE refs>0") # replay same close
                    remaining=c.execute("SELECT refs FROM work").fetchone()[0];assert remaining==0
                else:
                    assert c.execute("UPDATE refs SET closed=1 WHERE id='map' AND closed=0").rowcount==1
                    assert c.execute("UPDATE refs SET closed=1 WHERE id='map' AND closed=0").rowcount==0
                    remaining=c.execute("SELECT COUNT(*) FROM refs WHERE closed=0").fetchone()[0];assert remaining==1
            os.lseek(other,0,0);assert os.read(other,len(data))==data;os.close(other)
            if mode=="reference-id-gate":
                with sqlite3.connect(db) as c:
                    assert c.execute("UPDATE refs SET closed=1 WHERE id='dup' AND closed=0").rowcount==1
                    assert c.execute("SELECT COUNT(*) FROM refs WHERE closed=0").fetchone()[0]==0
            rows.append(dict(mode=mode,supported=True,duplicate_close_replay=True,remaining_after_replay=remaining,actual_other_read_bytes=len(data),unsafe_release_candidate=remaining==0,known_refs_finally_closed=True))
    return dict(evidence_class="ACTUAL_HOST_REFERENCE_IDEMPOTENCE",rows=rows,unknown_reference_absence_proven=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
