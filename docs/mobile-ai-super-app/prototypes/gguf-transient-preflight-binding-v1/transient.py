#!/usr/bin/env python3
"""Actual transient GGUF preflight change can survive endpoint digest checks."""
import hashlib,json,struct,sys,tempfile
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-combined-preflight-v1"))
sys.path.insert(0,str(base/"gguf-file-backed-preflight-v1"))
from combined import fixture,inspect,st
from file_preflight import inspect_file
def packet():
    good=fixture();pin=hashlib.sha256(good).digest()
    needle=st("f32")+struct.pack("<IQ",1,4);pos=good.index(needle)+len(needle)-8
    changed=good[:pos]+struct.pack("<Q",8)+good[pos+8:]
    ref=inspect(good,len(good));other=inspect(changed,len(changed));assert ref["tensor_payload_bytes"]==160 and other["tensor_payload_bytes"]==176
    rows=[]
    for mode in ("transient-file","verified-private-bytes"):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"stage";p.write_bytes(good)
            with p.open("r+b") as f:
                assert hashlib.sha256(f.read()).digest()==pin;f.seek(0)
                if mode=="transient-file":
                    f.seek(pos);f.write(struct.pack("<Q",8));f.flush();f.seek(0)
                    result=inspect_file(f,len(good))
                    f.seek(pos);f.write(struct.pack("<Q",4));f.flush();f.seek(0)
                    assert hashlib.sha256(f.read()).digest()==pin
                else:
                    snap=f.read();assert hashlib.sha256(snap).digest()==pin
                    f.seek(pos);f.write(struct.pack("<Q",8));f.flush()
                    result=inspect(snap,len(snap))
                    f.seek(pos);f.write(struct.pack("<Q",4));f.flush()
                assert hashlib.sha256(p.read_bytes()).digest()==pin
                assert result["tensor_payload_bytes"]==(176 if mode=="transient-file" else 160)
                rows.append(dict(mode=mode,endpoint_digest_match=True,preflight_payload_bytes=result["tensor_payload_bytes"],expected_payload_bytes=160,semantic_match=result==ref,published=False))
    return dict(evidence_class="ACTUAL_HOST_GGUF_TRANSIENT_PREFLIGHT_BINDING",rows=rows,native_devices=0,actual_qwen_bytes=0,protected_namespace=False)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
