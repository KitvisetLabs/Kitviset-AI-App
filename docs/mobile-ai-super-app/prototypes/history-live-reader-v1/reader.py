#!/usr/bin/env python3
"""Host WAL reader snapshot and busy checkpoint after scoped deletion."""
import importlib.util,json,sqlite3,tempfile
from pathlib import Path
def load_prior():
    p=Path(__file__).resolve().parents[1]/"history-wal-deletion-v1/deletion.py"
    s=importlib.util.spec_from_file_location("prior",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def require(ok,msg):
    if not ok:raise ValueError(msg)
def packet():
    m=load_prior()
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"synthetic.sqlite3";writer=sqlite3.connect(p,timeout=0);reader=None
        try:
            require(writer.execute("PRAGMA journal_mode=WAL").fetchone()[0]=="wal","WAL")
            writer.execute("PRAGMA wal_autocheckpoint=0");writer.execute("PRAGMA secure_delete=ON")
            require(writer.execute("PRAGMA secure_delete").fetchone()[0]==1,"secure_delete")
            writer.executescript("CREATE TABLE history(scope TEXT,id TEXT,payload BLOB,PRIMARY KEY(scope,id));"
                                 "CREATE TABLE receipts(scope TEXT,id TEXT,value BLOB,PRIMARY KEY(scope,id));")
            with writer:
                writer.execute("INSERT INTO history VALUES(?,?,?)",("alpha","one",m.ALPHA))
                writer.execute("INSERT INTO receipts VALUES(?,?,?)",("alpha","one",m.RECEIPT))
                writer.execute("INSERT INTO history VALUES(?,?,?)",("beta","one",m.BETA))
            m.checkpoint(writer)
            reader=sqlite3.connect(p,timeout=0);reader.execute("BEGIN")
            require(reader.execute("SELECT payload FROM history WHERE scope='alpha'").fetchone()[0]==m.ALPHA,"reader start")
            require(reader.execute("SELECT value FROM receipts WHERE scope='alpha'").fetchone()[0]==m.RECEIPT,"reader receipt start")
            with writer:
                writer.execute("DELETE FROM receipts WHERE scope='alpha'");writer.execute("DELETE FROM history WHERE scope='alpha'")
            require(writer.execute("SELECT count(*) FROM history WHERE scope='alpha'").fetchone()[0]==0 and
                    writer.execute("SELECT count(*) FROM receipts WHERE scope='alpha'").fetchone()[0]==0,"writer deleted")
            stale_history=reader.execute("SELECT payload FROM history WHERE scope='alpha'").fetchone()[0]==m.ALPHA
            stale_receipt=reader.execute("SELECT value FROM receipts WHERE scope='alpha'").fetchone()[0]==m.RECEIPT
            require(stale_history and stale_receipt,"old reader snapshot")
            busy=writer.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone();require(busy[0]==1,"reader must block truncate")
            blocked=m.scan(p);require(m.contains(blocked,"alpha_history_marker") and m.contains(blocked,"alpha_receipt_marker"),"blocked checkpoint markers")
            reader.rollback();reader.close();reader=None
            m.checkpoint(writer);after=m.scan(p)
            require(not m.contains(after,"alpha_history_marker") and not m.contains(after,"alpha_receipt_marker") and m.contains(after,"beta_marker"),"post-drain scan")
            require(writer.execute("SELECT payload FROM history WHERE scope='beta'").fetchone()[0]==m.BETA,"unrelated scope retained")
            return {"evidence_class":"HOST_WAL_READER_PINNED_DELETION_CONTROL","sqlite_version":sqlite3.sqlite_version,
                    "writer_alpha_rows_deleted":True,"reader_old_history_visible_after_delete":stale_history,
                    "reader_old_receipt_visible_after_delete":stale_receipt,"blocked_checkpoint_tuple":list(busy),
                    "while_reader_active":blocked,"after_reader_close_and_retry_checkpoint":after,"beta_retained":True,
                    "physical_devices":0,"real_user_data":0,"native_history_deletion_gate_passed":None,
                    "forensic_erasure_claim":False,"old_reader_copied_memory_erased":False}
        finally:
            if reader is not None:reader.close()
            writer.close()
if __name__=="__main__":print(json.dumps(packet(),indent=2))
