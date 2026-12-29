#!/usr/bin/env python3
"""Host file-backed catalog, verified orphan reconciliation, not mobile durability."""
import hashlib,importlib.util,io,json,sqlite3,tempfile,re
from pathlib import Path
def load_import():
    p=Path(__file__).resolve().parents[1]/"model-file-import-v1/import_file.py"
    s=importlib.util.spec_from_file_location("file_import",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def require(ok,msg):
    if not ok:raise ValueError(msg)
class Catalog:
    def __init__(self,root):
        self.root=Path(root);self.files=self.root/"artifacts";self.files.mkdir(exist_ok=True)
        self.db=sqlite3.connect(self.root/"catalog.sqlite3")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("CREATE TABLE IF NOT EXISTS artifact(digest TEXT PRIMARY KEY,size INTEGER NOT NULL,file_name TEXT NOT NULL);"
            "CREATE TABLE IF NOT EXISTS model(id TEXT,revision TEXT,digest TEXT NOT NULL REFERENCES artifact,publisher TEXT,license TEXT,PRIMARY KEY(id,revision));"
            "CREATE TABLE IF NOT EXISTS dependency(client TEXT,id TEXT,revision TEXT,PRIMARY KEY(client,id,revision),FOREIGN KEY(id,revision) REFERENCES model(id,revision));")
        self.imp=load_import()
    def name(self,digest):
        require(isinstance(digest,str) and re.fullmatch("[a-f0-9]{64}",digest),"digest")
        return digest+".blob"
    def verify(self,digest,size):
        p=self.files/self.name(digest)
        require(not p.is_symlink() and p.is_file() and p.stat().st_size==size,"file identity")
        h=hashlib.sha256()
        with p.open("rb") as f:
            for b in iter(lambda:f.read(65536),b""):h.update(b)
        require(h.hexdigest()==digest,"file digest")
        return p
    def install(self,model,source,fault=False):
        ident,revision,digest,size,publisher,license=(model[k] for k in ("id","revision","digest","size","publisher","license"))
        require(all(type(x) is str and x for x in (ident,revision,publisher)) and type(size) is int and size>0 and (license is None or type(license) is str and bool(license)),"manifest")
        row=(ident,revision,digest,publisher,license);name=self.name(digest)
        old=self.db.execute("SELECT * FROM model WHERE id=? AND revision=?",(ident,revision)).fetchone()
        require(old is None or old==row,"immutable revision conflict")
        p=self.files/name
        if p.exists() or p.is_symlink():self.verify(digest,size);action="reused-verified-file"
        else:self.imp.import_file(source,self.files,name,size,digest,size,min(size,65536));action="newly-published-file"
        # File publication precedes metadata transaction; failure leaves an
        # immutable, verified orphan, never delete it implicitly.
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO artifact VALUES(?,?,?)",(digest,size,name))
            require(self.db.execute("SELECT size,file_name FROM artifact WHERE digest=?",(digest,)).fetchone()==(size,name),"artifact conflict")
            if fault:raise RuntimeError("injected metadata rollback after publication")
            self.db.execute("INSERT OR IGNORE INTO model VALUES(?,?,?,?,?)",row)
        return action
    def orphans(self):
        known={r[0] for r in self.db.execute("SELECT file_name FROM artifact")}
        return sorted(p.name for p in self.files.iterdir() if re.fullmatch(r"[a-f0-9]{64}\.blob",p.name) and p.name not in known)
    def acquire(self,client,ident,revision):
        row=self.db.execute("SELECT artifact.digest,size FROM model JOIN artifact USING(digest) WHERE id=? AND revision=?",(ident,revision)).fetchone()
        require(row is not None,"unknown model");p=self.verify(*row)
        with self.db:self.db.execute("INSERT OR IGNORE INTO dependency VALUES(?,?,?)",(client,ident,revision))
        return p.name # actual bytes not loaded into DB or returned
    def counts(self):return [self.db.execute("SELECT count(*) FROM "+t).fetchone()[0] for t in ("artifact","model","dependency")]
    def close(self):self.db.close()
def packet():
    p=b"synthetic file alpha";q=b"synthetic file beta"
    def manifest(data,revision):return {"id":"fixture","revision":revision,"digest":hashlib.sha256(data).hexdigest(),
        "size":len(data),"publisher":"synthetic","license":None}
    a=manifest(p,"r1");b=manifest(p,"r2");c=manifest(q,"r3");rows=[]
    with tempfile.TemporaryDirectory() as td:
        st=Catalog(td)
        def expect(label,result,counts):
            assert st.counts()==counts,(label,st.counts())
            rows.append({"mode":label,"result":result,"counts":counts,"orphans":st.orphans()})
        expect("initial install",st.install(a,io.BytesIO(p)),[1,1,0])
        expect("same digest new revision",st.install(b,None),[1,2,0])
        try:st.install(dict(a,publisher="other"),io.BytesIO(p))
        except ValueError:expect("immutable revision conflict","denied",[1,2,0])
        else:raise AssertionError("revision conflict")
        try:st.install(c,io.BytesIO(q),True)
        except RuntimeError:expect("rollback after file publish","orphan-retained",[1,2,0])
        else:raise AssertionError("fault")
        assert st.orphans()==[st.name(c["digest"])]
        st.close();st=Catalog(td) # normal close/reopen, no crash claim
        expect("normal reopen orphan detected","retained",[1,2,0])
        expect("verified orphan reconciliation",st.install(c,None),[2,3,0])
        assert not st.orphans()
        expect("acquire existing revision",st.acquire("fixture-app","fixture","r2"),[2,3,1])
        # Corrupt a published file: never silently trust catalog metadata.
        (st.files/st.name(a["digest"])).write_bytes(b"x"*len(p))
        try:st.acquire("other","fixture","r1")
        except ValueError:expect("corrupt file acquire","denied",[2,3,1])
        else:raise AssertionError("corrupt file accepted")
        try:st.install(a,io.BytesIO(p))
        except ValueError:expect("corrupt existing import","denied",[2,3,1])
        else:raise AssertionError("corrupt file overwritten")
        st.close()
    return {"evidence_class":"HOST_FILE_CATALOG_ORPHAN_RECONCILIATION","rows":rows,"real_model_bytes":0,
        "physical_devices":0,"native_filesystem_claim":False,"crash_durability_claim":False,
        "deletion_policy_implemented":False,"concurrent_access_race_eliminated":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
