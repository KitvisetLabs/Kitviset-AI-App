#!/usr/bin/env python3
"""Host-only bounded streamed model import integrity, no real model/file."""
import hashlib
import io
import json
class ImportRejected(ValueError):pass
def verify_stream(source, declared_size, expected_sha, max_bytes, chunk_size=8):
    if type(declared_size) is not int or declared_size<=0 or declared_size>max_bytes:
        raise ImportRejected("declared size outside bound")
    if type(expected_sha) is not str or len(expected_sha)!=64 or any(c not in "0123456789abcdef" for c in expected_sha):
        raise ImportRejected("invalid digest")
    if type(chunk_size) is not int or chunk_size<=0 or chunk_size>max_bytes:
        raise ImportRejected("invalid chunk size")
    digest=hashlib.sha256(); total=0; staged=io.BytesIO()
    try:
        while True:
            chunk=source.read(chunk_size)
            if type(chunk) is not bytes or len(chunk)>chunk_size:raise ImportRejected("invalid stream chunk")
            if not chunk:break
            total+=len(chunk)
            if total>declared_size or total>max_bytes:raise ImportRejected("oversize stream")
            digest.update(chunk);staged.write(chunk)
        if total!=declared_size or digest.hexdigest()!=expected_sha:raise ImportRejected("size or digest mismatch")
        return staged.getvalue()
    except OSError as e:
        raise ImportRejected("interrupted stream") from e
    finally:staged.close()
class Interrupted(io.BytesIO):
    def read(self,n=-1):
        if self.tell()>0:raise OSError("fixture interruption")
        return super().read(n)
def packet():
    data=b"synthetic fixture, not real weights"; digest=hashlib.sha256(data).hexdigest(); n=len(data)
    positives=[]
    for ch in (1,8,n):
        assert verify_stream(io.BytesIO(data),n,digest,64,ch)==data
        positives.append("chunk size "+str(ch))
    negatives=[("truncated",io.BytesIO(data[:-1]),n,digest,64,8),
               ("oversize",io.BytesIO(data+b"x"),n,digest,64,8),
               ("tampered",io.BytesIO(b"x"+data[1:]),n,digest,64,8),
               ("malformed digest",io.BytesIO(data),n,"x"*64,64,8),
               ("size above limit",io.BytesIO(data),n,digest,8,8),
               ("interrupted",Interrupted(data),n,digest,64,8),
               ("nonbytes stream",io.StringIO("x"),n,digest,64,8)]
    rejected=[]
    for label,*args in negatives:
        try:verify_stream(*args)
        except ImportRejected:rejected.append(label);continue
        raise AssertionError(label)
    return {"evidence_class":"HOST_IN_MEMORY_STREAM_INTEGRITY_ONLY","positive_controls":positives,
            "negative_controls_rejected":rejected,"real_models":0,"devices":0,
            "atomic_filesystem_or_restart_test":False}
if __name__=="__main__":
    print(json.dumps(packet(),indent=2))
