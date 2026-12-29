#!/usr/bin/env python3
"""Actual host read-only file/mapping controls do not imply immutable backing."""
import hashlib,json,mmap,os,platform,stat,tempfile
from pathlib import Path
def require(ok,msg):
    if not ok:raise ValueError(msg)
def packet(root):
    prior=json.loads((root/"model-disk-verity-v1/validation-result.json").read_text())
    require(prior["evidence_class"]=="HOST_DISK_FS_VERITY_CAPABILITY_PROBE_ONLY" and not prior["disk_candidate_admitted"],"prior host verity status")
    data=b"synthetic model mapping";bad=b"x"*len(data);expected=hashlib.sha256(data).hexdigest();rows=[]
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"synthetic";p.write_bytes(data);p.chmod(0o444)
        require(stat.S_IMODE(p.stat().st_mode)==0o444,"read-only mode")
        # Owner may restore write permission. Record actual open result while
        # read-only, without assuming effective UID or global privileges.
        try:w=os.open(p,os.O_WRONLY)
        except PermissionError:rows.append({"mode":"write open while 0444","denied":True})
        else:os.close(w);rows.append({"mode":"write open while 0444","denied":False})
        fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW);initial=os.fstat(fd).st_ino
        shared=mmap.mmap(fd,len(data),flags=mmap.MAP_SHARED,prot=mmap.PROT_READ)
        private=mmap.mmap(fd,len(data),flags=mmap.MAP_PRIVATE,prot=mmap.PROT_READ)
        try:
            require(shared[:]==data and private[:]==data,"initial verified bytes")
            try:shared[0]=ord("z")
            except (TypeError,ValueError):rows.append({"mode":"direct read-only map write","denied":True})
            else:raise AssertionError("direct map writable")
            p.chmod(0o600);require(p.stat().st_ino==initial,"same inode")
            w=os.open(p,os.O_WRONLY)
            try:require(os.pwrite(w,bad,0)==len(bad),"synthetic write");os.fsync(w)
            finally:os.close(w)
            require(shared[:]==bad and os.fstat(fd).st_ino==initial,"shared map changed")
            rows.append({"mode":"owner restores mode and writes same inode","shared_mapping_read_tampered":True,
                         "private_mapping_read_tampered_observed":private[:]==bad})
            w=os.open(p,os.O_WRONLY)
            try:require(os.pwrite(w,data,0)==len(data),"restore");os.fsync(w)
            finally:os.close(w)
            require(hashlib.sha256(p.read_bytes()).hexdigest()==expected and shared[:]==data,"restored")
            rows.append({"mode":"transient mapped read then restore","earlier_read_tampered":True,"raw_final_hash_matches":True})
        finally:shared.close();private.close();os.close(fd)
    return {"evidence_class":"HOST_READONLY_MAPPING_NOT_IMMUTABLE_CONTROL","kernel":platform.release(),
        "rows":rows,"prior_fsverity_host_status":prior["status"],"readonly_mode_is_immutable":False,
        "private_mapping_guarantees_unchanged_backing":False,"mobile_storage_choice":"blocked-native-evidence-required",
        "automatic_mutable_fallback":False,"real_model_bytes":0,"physical_devices":0,"actual_model_outputs":0}
if __name__=="__main__":print(json.dumps(packet(Path(__file__).resolve().parents[1]),indent=2))
