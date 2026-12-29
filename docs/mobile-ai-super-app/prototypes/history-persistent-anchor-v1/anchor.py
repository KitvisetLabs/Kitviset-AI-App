#!/usr/bin/env python3
"""Host separate SQLite deletion anchor; normal restart vs simultaneous rollback."""
import hashlib,json,sqlite3,tempfile
from pathlib import Path
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def copy_db(src,target):
    s=sqlite3.connect(src)
    try:s.backup(target)
    finally:s.close()
class Guard:
    def __init__(self,root,initialize=False):
        self.root=Path(root);hp=self.root/"history.sqlite3";ap=self.root/"anchor.sqlite3"
        if initialize:require(not hp.exists() and not ap.exists(),"explicit empty initialization")
        else:require(hp.is_file() and ap.is_file(),"missing existing anchor or history")
        self.db=sqlite3.connect(hp);self.anchor=sqlite3.connect(ap);self.healthy=True
        if initialize:
            self.db.executescript("CREATE TABLE history(scope TEXT,id TEXT,payload BLOB,PRIMARY KEY(scope,id));"
                                  "CREATE TABLE receipt(scope TEXT,id TEXT,digest TEXT,PRIMARY KEY(scope,id));")
            self.anchor.execute("CREATE TABLE tombstone(scope TEXT,id TEXT,PRIMARY KEY(scope,id))");self.anchor.commit()
        self.anchor.execute("PRAGMA synchronous=FULL")
        require(self.anchor.execute("PRAGMA synchronous").fetchone()[0]==2,"anchor sync mode")
    def tombstoned(self,scope,ident):
        return self.anchor.execute("SELECT 1 FROM tombstone WHERE scope=? AND id=?",(scope,ident)).fetchone() is not None
    def record(self,scope,ident,payload):
        if not self.healthy or self.tombstoned(scope,ident):return False
        with self.db:
            self.db.execute("INSERT INTO history VALUES(?,?,?)",(scope,ident,payload))
            self.db.execute("INSERT INTO receipt VALUES(?,?,?)",(scope,ident,sha(payload)))
        return True
    def query(self,scope,ident,digest):
        if not self.healthy:return "denied"
        if self.tombstoned(scope,ident):return "not-confirmed"
        row=self.db.execute("SELECT h.payload,r.digest FROM history h JOIN receipt r USING(scope,id) WHERE h.scope=? AND h.id=?",(scope,ident)).fetchone()
        return "confirmed" if row and row[1]==digest==sha(row[0]) else "not-confirmed"
    def purge(self):
        with self.db:
            for scope,ident in self.anchor.execute("SELECT scope,id FROM tombstone"):
                self.db.execute("DELETE FROM history WHERE scope=? AND id=?",(scope,ident))
                self.db.execute("DELETE FROM receipt WHERE scope=? AND id=?",(scope,ident))
    def delete(self,scope,ident,approved=False,fault=False):
        require(approved is True,"explicit deletion approval")
        with self.anchor:self.anchor.execute("INSERT OR IGNORE INTO tombstone VALUES(?,?)",(scope,ident))
        if fault:return "cleanup-pending"
        self.purge();return "logical-cleanup-complete"
    def restore_history(self,snapshot):
        self.healthy=False
        try:copy_db(snapshot,self.db);self.purge();self.healthy=True
        except Exception:return False
        return True
    def close(self):self.db.close();self.anchor.close()
def packet():
    p=b"synthetic alpha";q=b"synthetic beta";dp,dq=sha(p),sha(q);rows=[]
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);g=Guard(root,True);require(g.record("alpha","id",p) and g.record("beta","id",q),"setup")
        for db,path in ((g.db,root/"old_history.sqlite3"),(g.anchor,root/"old_anchor.sqlite3")):
            target=sqlite3.connect(path);db.backup(target);target.close()
        def expect(label,result,wanted):
            require(result==wanted,label);rows.append({"mode":label,"result":result})
        expect("delete anchor committed then cleanup fault",g.delete("alpha","id",True,True),"cleanup-pending")
        require(g.db.execute("SELECT count(*) FROM history WHERE scope='alpha'").fetchone()[0]==1,"cleanup not completed")
        g.close();g=Guard(root)
        expect("normal reopen persistent tombstone denies receipt",g.query("alpha","id",dp),"not-confirmed")
        expect("normal reopen denies old ID retry",g.record("alpha","id",p),False)
        g.purge();require(g.db.execute("SELECT count(*) FROM history WHERE scope='alpha'").fetchone()[0]==0,"reconcile")
        expect("restore old history with current anchor",g.restore_history(root/"old_history.sqlite3"),True)
        expect("restored deleted receipt stays denied",g.query("alpha","id",dp),"not-confirmed")
        expect("unrelated beta receipt retained",g.query("beta","id",dq),"confirmed")
        # Both databases rewound: normal persistence is not anti-rollback.
        copy_db(root/"old_anchor.sqlite3",g.anchor);copy_db(root/"old_history.sqlite3",g.db)
        g.close();g=Guard(root);g.purge()
        expect("simultaneous old history and anchor rollback resurrects receipt",g.query("alpha","id",dp),"confirmed")
        g.close()
        other=root/"missing";other.mkdir()
        target=sqlite3.connect(other/"history.sqlite3");copy_db(root/"old_history.sqlite3",target);target.close()
        try:Guard(other)
        except ValueError:rows.append({"mode":"missing anchor existing history","result":"denied"})
        else:raise AssertionError("silent new anchor")
    return {"evidence_class":"HOST_PERSISTENT_DELETION_ANCHOR_ROLLBACK_COUNTEREXAMPLE","rows":rows,
        "sqlite_version":sqlite3.sqlite_version,"physical_devices":0,"real_user_data":0,"crash_durability_claim":False,
        "secure_monotonic_anchor":False,"forensic_erasure_claim":False,"production_boundary_enforced":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
