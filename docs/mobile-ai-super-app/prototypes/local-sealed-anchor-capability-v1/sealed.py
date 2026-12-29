#!/usr/bin/env python3
"""Linux sealed local head bytes not monotic protected freshness."""
import sys
from pathlib import Path
base=Path(__file__).resolve().parent.parent
for folder in ("local-indexed-chunks-v1","local-checkpoint-freshness-v1","local-scoped-checkpoint-resume-v1"):
    sys.path.insert(0,str(base/folder))
from chunks import fixture,pin
from freshness import make,expected_head,gate
from resume import resume
import errno,fcntl,json,os,tempfile
from pathlib import Path
MASK=fcntl.F_SEAL_WRITE|fcntl.F_SEAL_GROW|fcntl.F_SEAL_SHRINK|fcntl.F_SEAL_SEAL
def seal(head):
    raw=json.dumps(head,sort_keys=True,separators=(",",":")).encode()
    fd=os.memfd_create("synthetic-head",os.MFD_ALLOW_SEALING)
    os.write(fd,raw);fcntl.fcntl(fd,fcntl.F_ADD_SEALS,MASK)
    assert fcntl.fcntl(fd,fcntl.F_GET_SEALS)==MASK
    return fd
def read(fd):
    return json.loads(os.pread(fd,os.fstat(fd).st_size,0)) if fd is not None else None
def deny_mutations(fd):
    codes=[]
    for fn in (lambda:os.pwrite(fd,b"x",0),lambda:os.ftruncate(fd,os.fstat(fd).st_size+1),lambda:os.ftruncate(fd,1)):
        try:fn()
        except OSError as e:assert e.errno==errno.EPERM;codes.append(e.errno)
        else:raise AssertionError("sealed mutation accepted")
    return codes
def packet(data,expected,scope,manifest_pin,evidence):
    m,records=fixture(data,expected,scope);assert pin(m)==manifest_pin
    old,ot,op=make(m,records,2,"old-attempt");new,nt,np=make(m,records,3,"new-attempt")
    a=seal(expected_head(old));b=seal(expected_head(new));rows=[]
    try:
        denied=deny_mutations(a)+deny_mutations(b)
        for case,body,tag,prefix,selected,want in [
            ("current-selected",new,nt,np,b,"resumed-whole-host-receipt"),
            ("old-checkpoint-current-selected",old,ot,op,b,"blocked-freshness"),
            ("unknown-selector",new,nt,np,None,"blocked-unknown-head"),
            ("old-sealed-head-selected",old,ot,op,a,"resumed-whole-host-receipt")]:
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);head=read(selected);status=gate(body,tag,head)
                if status=="head-matched-fixture":
                    (root/"prefix").write_bytes(prefix)
                    status,_=resume(root,m,head,body,tag,len(prefix)+len(data),iter(records[body["next_index"]:]),True)
                assert status==want
                visible=(root/"accepted").exists()
                if visible:assert (root/"accepted").read_bytes()==data
                rows.append({"case":case,"status":status,"visible":visible})
        # Actual old and new sealed descriptors coexist, both immutable. Selector is not protected.
        assert read(a)==expected_head(old) and read(b)==expected_head(new)
    finally:os.close(a);os.close(b)
    return {"evidence_class":evidence,"rows":rows,"actual_seal_mask":MASK,"mutation_denied_errno":denied,
            "host_tpm_device_paths_present":{p:os.path.exists(p) for p in ("/dev/tpm0","/dev/tpmrm0")},
            "tpm_command_executed":False,"volatile_sealed_descriptor":True,"protected_current_selector":False,
            "secure_monotonic_storage":False,"native_devices":0,"actual_production_authority":False}

if __name__=="__main__":print(json.dumps(packet(b"synthetic-output"*257,"03455357696bb5e1766e013aaea27e2a743225a91e8602dc47afac3582c1c03c","local-synthetic-output-alpha-epoch4","6124915599ae67449a41cdc4b0fdadd0c2e98ec6eadd2d7ba35efa93a9e2058a","ACTUAL_HOST_LOCAL_SEALED_ANCHOR_CAPABILITY"),indent=2))
