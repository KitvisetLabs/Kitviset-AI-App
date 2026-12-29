#!/usr/bin/env python3
"""Actual synthetic compressed GGUF transport, separate retained logical quota."""
import hashlib,json,os,sys,tempfile,zlib
from pathlib import Path
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/"gguf-install-retained-quota-v1"))
from install import create,digest
def packet():
    rows=[]
    for mode in ("exact","short","unknown","trailing"):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);old=root/"old";source=root/"compressed";original=root/"fixture";stage=root/"stage"
            create(old,524288);create(original,1048576);raw=original.read_bytes();expanded=len(raw);pin=hashlib.sha256(raw).digest();original.unlink()
            data=zlib.compress(raw,9)+(b"x" if mode=="trailing" else b"");source.write_bytes(data);del raw
            required=old.stat().st_size+source.stat().st_size+expanded
            # Expanded size derives from generated fixture length, not compressed length.
            cap=required if mode in ("exact","trailing") else required-1 if mode=="short" else None
            copied=0;status="blocked-cap"
            if type(cap)is int and cap>=required:
                decoder=zlib.decompressobj();decoded=decoder.decompress(source.read_bytes(),expanded+1)
                if len(decoded)==expanded and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail and hashlib.sha256(decoded).digest()==pin:
                    with stage.open("xb") as f:f.write(decoded);f.flush();os.fsync(f.fileno())
                    copied=stage.stat().st_size;status="staged";assert sum(p.stat().st_size for p in (old,source,stage))==required
                else:status="blocked-codec"
            assert status=={"exact":"staged","short":"blocked-cap","unknown":"blocked-cap","trailing":"blocked-codec"}[mode]
            rows.append(dict(mode=mode,old_bytes=old.stat().st_size,compressed_source_bytes=source.stat().st_size,expanded_bytes=expanded,required_logical=required,created_bytes=copied,status=status,published=False))
    return dict(evidence_class="ACTUAL_HOST_GGUF_COMPRESSED_TRANSPORT_QUOTA",rows=rows,native_devices=0,actual_qwen_bytes=0,physical_capacity_authoritative=False)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
