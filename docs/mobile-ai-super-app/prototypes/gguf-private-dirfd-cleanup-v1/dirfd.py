#!/usr/bin/env python3
"""Actual directory descriptor cleanup under directory pathname substitution."""
import json,os,tempfile,subprocess,sys
from pathlib import Path
CHILD="""from pathlib import Path
import sys
r=Path(sys.argv[1]);(r/'private').rename(r/'old-private');(r/'private').mkdir();(r/'private'/'stage').write_bytes(b'unowned')
"""
def packet():
    rows=[]
    for case in ("normal","substituted"):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);p=r/"private";p.mkdir();stage=p/"stage";stage.write_bytes(b"owned")
            fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
            try:
                st=os.fstat(fd);identity=(st.st_dev,st.st_ino)
                if case=="substituted":subprocess.run([sys.executable,"-c",CHILD,d],check=True,timeout=10)
                current=p.stat();same=(current.st_dev,current.st_ino)==identity
                # Descriptor cleanup affects original owned directory, not replacement name.
                os.unlink("stage",dir_fd=fd);os.fsync(fd)
                try:os.stat("stage",dir_fd=fd)
                except FileNotFoundError:owned_absent=True
                else:owned_absent=False
                assert owned_absent
                if case=="substituted":assert not same and stage.read_bytes()==b"unowned" and not (r/"old-private"/"stage").exists()
                else:assert same and not stage.exists()
                rows.append(dict(case=case,original_descriptor_cleanup=True,path_identity_same=same,owned_absent=owned_absent,replacement_preserved=stage.exists(),release_candidate=same,published=False))
            finally:os.close(fd)
    return dict(evidence_class="ACTUAL_HOST_PRIVATE_DIRFD_CLEANUP",rows=rows,protected_namespace=False,native_devices=0,actual_qwen_bytes=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
