#!/usr/bin/env python3
"""Host SQLite logical deletion vs named-file marker remnants, not forensic erasure."""
import json,sqlite3,tempfile
from pathlib import Path
ALPHA=b"SYNTHETIC-ALPHA-PRIVATE-HISTORY-MARKER-3982"
RECEIPT=b"SYNTHETIC-ALPHA-RECEIPT-MARKER-6749"
BETA=b"SYNTHETIC-BETA-UNRELATED-HISTORY-MARKER-1713"
def require(ok,msg):
    if not ok:raise ValueError(msg)
def scan(path):
    out={}
    for label,p in (("database",path),("wal",Path(str(path)+"-wal"))):
        raw=p.read_bytes() if p.exists() else b""
        out[label]={"bytes":len(raw),"alpha_history_marker":ALPHA in raw,"alpha_receipt_marker":RECEIPT in raw,"beta_marker":BETA in raw}
    return out
def contains(s,key):return any(v[key] for v in s.values())
def checkpoint(db):
    r=db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone();require(r[0]==0,"checkpoint busy")
def packet():
    rows=[]
    for secure in (0,1):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"synthetic.sqlite3";db=sqlite3.connect(p)
            try:
                require(db.execute("PRAGMA journal_mode=WAL").fetchone()[0]=="wal","WAL")
                db.execute("PRAGMA wal_autocheckpoint=0");db.execute("PRAGMA secure_delete="+str(secure))
                require(db.execute("PRAGMA secure_delete").fetchone()[0]==secure,"secure delete setting")
                db.executescript("CREATE TABLE history(scope TEXT,id TEXT,payload BLOB,PRIMARY KEY(scope,id));"
                    "CREATE TABLE receipts(scope TEXT,id TEXT,value BLOB,PRIMARY KEY(scope,id));")
                with db:
                    db.execute("INSERT INTO history VALUES(?,?,?)",("alpha","one",ALPHA))
                    db.execute("INSERT INTO receipts VALUES(?,?,?)",("alpha","one",RECEIPT))
                    db.execute("INSERT INTO history VALUES(?,?,?)",("beta","one",BETA))
                checkpoint(db);before=scan(p)
                require(contains(before,"alpha_history_marker") and contains(before,"alpha_receipt_marker") and contains(before,"beta_marker"),"markers written")
                with db:
                    db.execute("DELETE FROM receipts WHERE scope='alpha'")
                    db.execute("DELETE FROM history WHERE scope='alpha'")
                require(db.execute("SELECT count(*) FROM history WHERE scope='alpha'").fetchone()[0]==0 and
                        db.execute("SELECT count(*) FROM receipts WHERE scope='alpha'").fetchone()[0]==0 and
                        db.execute("SELECT payload FROM history WHERE scope='beta'").fetchone()[0]==BETA,"logical scoped delete")
                immediate=scan(p)
                require(contains(immediate,"alpha_history_marker") and contains(immediate,"alpha_receipt_marker"),"logical delete vs old DB page")
                checkpoint(db);after=scan(p)
                require(contains(after,"beta_marker"),"other scope retained")
                if secure:
                    require(not contains(after,"alpha_history_marker") and not contains(after,"alpha_receipt_marker"),"secure delete+checkpoint named-file scan")
                else:
                    require(contains(after,"alpha_history_marker") or contains(after,"alpha_receipt_marker"),"off remnant control")
                rows.append({"secure_delete":bool(secure),"alpha_logical_rows_deleted":True,"beta_logical_row_retained":True,
                    "before":before,"after_delete_before_checkpoint":immediate,"after_checkpoint_truncate":after})
            finally:db.close()
    return {"evidence_class":"HOST_SQLITE_NAMED_FILE_DELETION_REMANENCE_CONTROL","sqlite_version":sqlite3.sqlite_version,
        "rows":rows,"physical_devices":0,"real_user_data":0,"forensic_secure_erasure_claim":False,
        "filesystem_backups_ssd_os_cache_scanned":False,"native_history_deletion_gate_passed":None}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
