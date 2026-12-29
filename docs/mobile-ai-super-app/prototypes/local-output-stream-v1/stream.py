#!/usr/bin/env python3
"""Bounded synthetic stream verification; never releases partial accepted result."""
import hashlib,json
def verify(chunks,expected_length,expected_hash,cap,allowed,final_permission):
    if not allowed:return "permission-denied"
    digest=hashlib.sha256();count=0;max_chunk=0
    for chunk in chunks:
        if type(chunk) is not bytes or not chunk:return "invalid-chunk"
        if len(chunk)>cap:return "chunk-over-cap"
        count+=len(chunk);max_chunk=max(max_chunk,len(chunk))
        if count>expected_length:return "output-too-long"
        digest.update(chunk)
    if count!=expected_length:return "incomplete-output"
    if digest.hexdigest()!=expected_hash:return "wrong-output-digest"
    if not final_permission:return "permission-revoked"
    return {"status":"verified-host-stream","bytes":count,"largest_chunk":max_chunk}
def packet():
    payload=("synthetic-Thai-output-0123456789-"*257).encode();expected=hashlib.sha256(payload).hexdigest();cap=64
    chunks=[payload[i:i+cap] for i in range(0,len(payload),cap)];rows=[]
    def chk(label,cs,want,start=True,end=True):
        got=verify(iter(cs),len(payload),expected,cap,start,end)
        status=got["status"] if type(got) is dict else got;assert status==want,(label,status)
        rows.append({"case":label,"result":got})
    chk("exact stream",chunks,"verified-host-stream")
    chk("missing final chunk",chunks[:-1],"incomplete-output")
    chk("duplicate final chunk",chunks+[chunks[-1]],"output-too-long")
    # Distinct chunks, same total length, different order.
    bad=list(chunks);i=next(i for i in range(1,len(bad)-1) if bad[i]!=bad[0]);bad[0],bad[i]=bad[i],bad[0]
    chk("reordered chunks",bad,"wrong-output-digest")
    bad=list(chunks);bad[0]=bytes([bad[0][0]^1])+bad[0][1:]
    chk("changed byte",bad,"wrong-output-digest")
    chk("oversized chunk",[chunks[0]+chunks[1]]+chunks[2:],"chunk-over-cap")
    chk("empty chunk",[b""]+chunks,"invalid-chunk")
    chk("start denied",chunks,"permission-denied",False)
    chk("permission revoked at final check",chunks,"permission-revoked",True,False)
    return {"evidence_class":"ACTUAL_HOST_LOCAL_OUTPUT_STREAM_CONTROL","rows":rows,"expected_bytes":len(payload),
            "fixture_chunk_cap_bytes":cap,"actual_peak_memory":None,"native_devices":0,"real_model_runs":0,
            "real_user_data":0,"production_permission_enforced":False}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
