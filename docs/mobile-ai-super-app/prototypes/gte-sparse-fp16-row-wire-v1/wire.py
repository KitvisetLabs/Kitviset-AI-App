#!/usr/bin/env python3
"""Strict original synthetic sparse FP16 row wire and ID/width binding."""
import hashlib,json,math,struct
H=struct.Struct("<4sII");E=struct.Struct("<H2s");Z=b"\0\0";NZ=b"\0\x80"
def encode(raw,n):
    if not 0<n<=65535 or len(raw)!=2*n:raise ValueError("width")
    pairs=[]
    for i in range(n):
        b=raw[2*i:2*i+2];x=struct.unpack("<e",b)[0]
        if not math.isfinite(x) or b==NZ:raise ValueError("noncanonical value")
        if b!=Z:pairs.append(E.pack(i,b))
    return H.pack(b"SPV1",n,len(pairs))+b"".join(pairs)
def pin(ident,wire):
    x=ident.encode();return hashlib.sha256(struct.pack("<I",len(x))+x+wire).hexdigest()
def decode(ident,wire,expected,n):
    if pin(ident,wire)!=expected or len(wire)<H.size:return None
    magic,width,count=H.unpack_from(wire)
    if magic!=b"SPV1" or width!=n or not 0<n<=65535 or count>n or len(wire)!=H.size+count*E.size:return None
    dst=bytearray(2*n);last=-1
    for i,b in E.iter_unpack(wire[H.size:]):
        x=struct.unpack("<e",b)[0]
        if not last<i<n or x==0 or not math.isfinite(x):return None
        dst[2*i:2*i+2]=b;last=i
    return bytes(dst)
def packet():
    rows=[]
    for n,k in [(8,3),(128,3),(768,3),(768,768)]:
        raw=struct.pack("<"+"e"*n,*[(.5 if i%2==0 else -.25) if i<k else 0 for i in range(n)])
        wire=encode(raw,n);p=pin("row-a",wire);assert decode("row-a",wire,p,n)==raw
        assert encode(decode("row-a",wire,p,n),n)==wire and decode("row-b",wire,p,n) is None
        rows.append(dict(width=n,nonzero=k,dense_bytes=len(raw),sparse_wire_bytes=len(wire),exact_bytes=True,sparse_smaller=len(wire)<len(raw),wrong_id_denied=True))
    good=encode(struct.pack("<8e",.5,.25,.125,0.,0.,0.,0.,0.),8)
    magic,n,c=H.unpack_from(good);tail=good[H.size:];a,b,other=[tail[i:i+E.size] for i in range(0,len(tail),E.size)]
    malformed={"duplicate":H.pack(magic,n,c)+a+a+other,"reorder":H.pack(magic,n,c)+b+a+other,"out-of-range":H.pack(magic,n,c)+a+b+E.pack(8,struct.pack("<e",.5)),"explicit-zero":H.pack(magic,n,c)+a+b+E.pack(2,Z),"nonfinite":H.pack(magic,n,c)+a+b+E.pack(2,struct.pack("<e",math.inf)),"short":good[:-1],"trailing":good+b"x","wrong-width":H.pack(magic,n+1,c)+tail}
    assert all(decode("a",w,pin("a",w),8) is None for w in malformed.values())
    for bad in [NZ,struct.pack("<e",math.inf)]:
        try:encode(bad,1)
        except ValueError:pass
        else:raise AssertionError("invalid dense")
    return dict(evidence_class="ACTUAL_HOST_SPARSE_FP16_ROW_WIRE",rows=rows,malformed_even_rehashed_denied=sorted(malformed),negative_zero_and_nonfinite_dense_denied=True,fixture_pin_not_external_authority=True,original_prequantized_zeros_not_inferred=True,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
