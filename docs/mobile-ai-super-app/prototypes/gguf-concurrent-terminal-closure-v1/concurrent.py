#!/usr/bin/env python3
"""Concurrent actual SQLite terminal and unique reference events."""
import json,mmap,os,sqlite3,tempfile,threading,sys
from queue import Queue
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-terminal-closure-order-v1"))
from order import update,ready
def packet():
    rows=[]
    for unknown in (0,1):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);db=p/"ledger";data=b"synthetic-concurrent"*1024
            try:fd=os.open(p,os.O_TMPFILE|os.O_RDWR,0o600)
            except (AttributeError,OSError) as e:rows.append(dict(unknown=bool(unknown),supported=False,error=type(e).__name__));continue
            os.write(fd,data);os.fsync(fd);view=mmap.mmap(fd,len(data),access=mmap.ACCESS_READ);other=os.dup(fd);os.close(fd)
            with sqlite3.connect(db) as c:
                c.execute("CREATE TABLE work(generation INTEGER PRIMARY KEY,terminal INTEGER,unknown INTEGER)")
                c.execute("CREATE TABLE refs(generation INTEGER,id TEXT,closed INTEGER,PRIMARY KEY(generation,id))")
                c.executemany("INSERT INTO work VALUES(?,0,?)",[(2,unknown),(3,1)])
                c.executemany("INSERT INTO refs VALUES(?,?,0)",[(g,r) for g in (2,3) for r in ("map","dup")])
            barrier=threading.Barrier(3)
            def worker(kind):
                barrier.wait(timeout=5)
                if kind=="map":assert view[:]==data;view.close()
                if kind=="dup":os.lseek(other,0,0);assert os.read(other,len(data))==data;os.close(other)
                op="terminal" if kind=="terminal" else "close";ref=None if kind=="terminal" else kind
                assert update(db,op,2,ref) and not update(db,op,2,ref) and not update(db,op,1,ref)
                return kind
            results=Queue()
            def wrapped(kind):
                try:results.put((worker(kind),None))
                except BaseException as e:results.put((kind,e))
            workers=[threading.Thread(target=wrapped,args=(k,)) for k in ("terminal","map","dup")]
            for t in workers:t.start()
            for t in workers:t.join(10);assert not t.is_alive()
            done=[]
            for _ in workers:
                kind,error=results.get(timeout=1)
                if error:raise error
                done.append(kind)
            assert ready(db,2)==(not unknown) and not ready(db,3)
            rows.append(dict(unknown=bool(unknown),supported=True,completed_events=sorted(done),duplicate_and_stale_denied=True,ready=ready(db,2),new_generation_unready=True,actual_read_bytes=len(data)))
    return dict(evidence_class="ACTUAL_HOST_CONCURRENT_TERMINAL_CLOSURE",rows=rows,unknown_reference_absence_proven=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
