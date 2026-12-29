#!/usr/bin/env python3
"""Actual private mode identity negative and anonymous temp-file capability probe."""
import json,os,stat,subprocess,sys,tempfile
from pathlib import Path
CHILD="""from pathlib import Path
import sys
p=Path(sys.argv[1]);(p/'stage').rename(p/'old-owned');(p/'stage').write_bytes(b'unowned')
"""
def packet():
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"private";p.mkdir(mode=0o700);stage=p/"stage";stage.write_bytes(b"owned")
        mode=stat.S_IMODE(p.stat().st_mode);assert mode==0o700
        child=subprocess.run([sys.executable,"-c",CHILD,str(p)],capture_output=True,text=True,check=True,timeout=10)
        assert stage.read_bytes()==b"unowned" and (p/"old-owned").read_bytes()==b"owned"
        rows=[dict(case="mode0700-same-uid",mode=oct(mode),child_succeeded=True,namespace_protected=False,release_candidate=False,preserved_both=True)]
        # Distinct actual capability probe; no named unlink needed for isolated anonymous file.
        try:fd=os.open(p,os.O_TMPFILE|os.O_RDWR,0o600)
        except (AttributeError,OSError) as e:rows.append(dict(case="anonymous-temp",supported=False,error=type(e).__name__,release_candidate=False))
        else:
            try:
                data=b"synthetic-stage"*1024;os.write(fd,data);os.fsync(fd);os.lseek(fd,0,0)
                st=os.fstat(fd);assert st.st_nlink==0 and os.read(fd,len(data))==data
                rows.append(dict(case="anonymous-temp",supported=True,actual_bytes=len(data),link_count=st.st_nlink,named_paths_before_close=sorted(x.name for x in p.iterdir()),release_candidate=False))
            finally:os.close(fd)
            assert sorted(x.name for x in p.iterdir())==["old-owned","stage"]
    return dict(evidence_class="ACTUAL_HOST_PRIVATE_NAMESPACE_CAPABILITY",rows=rows,protected_namespace=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
