#!/usr/bin/env python3
"""Strict indexed cache pack and logical coexistence quota."""
import json,hashlib,struct,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-cache-file-block-scope-v1"))
from blocks import setup,verify,write
H=struct.Struct("<4sI");I=struct.Struct("<QQ32s");L=struct.Struct("<II")
def hashb(x):return hashlib.sha256(x).digest()
def pack(vals):
    records=[L.pack(len(w),len(m))+w+m for ident,w,p,m in vals]
    offset=H.size+I.size*len(records);idx=[]
    for r in records:idx.append(I.pack(offset,len(r),hashb(r)));offset+=len(r)
    return H.pack(b"KCI1",len(records))+b"".join(idx)+b"".join(records)
def read_selected(raw,expected,which,ident,kind):
    if hashb(raw)!=expected or len(raw)<H.size:return None
    magic,count=H.unpack_from(raw)
    if magic!=b"KCI1" or count!=3 or not 0<=which<count:return None
    start=H.size+I.size*count
    if len(raw)<start:return None
    chosen=None
    for i in range(count):
        off,size,p=I.unpack_from(raw,H.size+i*I.size)
        if off!=start or size<L.size or off+size>len(raw):return None
        rec=raw[off:off+size]
        if hashb(rec)!=p:return None
        a,b=L.unpack_from(rec)
        if L.size+a+b!=len(rec):return None
        w,m=rec[L.size:L.size+a],rec[L.size+a:]
        if len(m)<8:return None
        z=struct.unpack_from("<I",m)[0]
        if len(m)!=z+40:return None
        try:actual=m[4:4+z].decode();verify(w,m,kind)
        except (AssertionError,ValueError,UnicodeError,struct.error):return None
        if i==which:
            if actual!=ident:return None
            chosen=w,m
        start+=size
    return chosen if start==len(raw) else None
def packet():
    vals=setup(768,32,"sparse",False);raw=pack(vals);p=hashb(raw)
    for i,(ident,w,_,m) in enumerate(vals):assert read_selected(raw,p,i,ident,"sparse")== (w,m)
    assert read_selected(raw,p,1,"q1","sparse") is None
    bad=bytearray(raw);bad[-1]^=1;assert read_selected(bytes(bad),p,0,"doc","sparse") is None and read_selected(bytes(bad),hashb(bad),0,"doc","sparse") is None
    bad=bytearray(raw);a,b,d=I.unpack_from(raw,H.size);I.pack_into(bad,H.size,a+1,b,d);assert read_selected(bytes(bad),hashb(bad),0,"doc","sparse") is None
    assert read_selected(raw+b"x",hashb(raw+b"x"),0,"doc","sparse") is None
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);old=root/"old";new=root/"new";write(old,raw)
        for k,cap in [(32,1000),(32,2000),(128,2000),(128,4000)]:
            candidate=pack(setup(768,k,"sparse",False));peak=old.stat().st_size+len(candidate)
            admit=peak<=cap
            actual=None
            if admit:
                write(new,candidate);actual=old.stat().st_size+new.stat().st_size;assert actual==peak
                assert read_selected(new.read_bytes(),hashb(candidate),0,"doc","sparse")
                new.unlink()
            assert old.read_bytes()==raw
            rows.append(dict(candidate_k=k,logical_cap_bytes=cap,old_bytes=len(raw),candidate_bytes=len(candidate),coexistence_peak_bytes=peak,admitted=admit,actual_coexistence_bytes=actual,old_retained=True))
    assert [r["admitted"] for r in rows]==[False,True,False,True]
    return dict(evidence_class="ACTUAL_HOST_INDEXED_PACK_COEXISTENCE_QUOTA",rows=rows,full_pack_digest_and_all_records_validated=True,wrong_id_unselected_mutation_rehashed_index_trailing_denied=True,logical_bytes_not_physical_allocation=True,publication_not_tested=True,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
