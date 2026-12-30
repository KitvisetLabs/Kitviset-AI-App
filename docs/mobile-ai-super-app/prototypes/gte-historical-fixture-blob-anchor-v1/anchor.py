#!/usr/bin/env python3
"""Historical prior fixture blob anchor distinct from mutable toy current state."""
import hashlib,json,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-selector-history-chain-v1"))
from history import append,head,verify,publish,pack,setup
PRIOR=Path(__file__).resolve().parent.parent/"gte-cooperative-pack-lock-v1"/"validation-result.json"
BLOB="3e07a5648b8987d7092c793a97591c34d8d0a123"
def gitblob(x):return hashlib.sha1(("blob "+str(len(x))+"\0").encode()+x).hexdigest()
def anchor(raw):
    if gitblob(raw)!=BLOB:return None
    d=json.loads(raw);pins={}
    for row in d["paired_process_rows"]:
        for w in row["worker_results"]:
            if w["status"]=="published":pins[w["kind"]]=w["candidate_sha256"]
    return pins
def packet():
    prev=PRIOR.read_bytes();pins=anchor(prev);assert pins and set(pins)=={"64","128"}
    # A new toy history order is declared explicitly; prior result establishes version bytes only, not current order.
    expected=append(append([],pins["64"]),pins["128"]);expected_head=head(expected)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for k in ("64","128"):
            status,p=publish(root,pack(setup(768,int(k),"sparse",False)));assert status=="new-no-overwrite" and p.hex()==pins[k]
        selector=dict(generation=2,version_sha256=pins["128"])
        assert verify(root,expected,expected_head,2,selector)
        alternate=append(append([],pins["128"]),pins["64"]);wrong=dict(generation=2,version_sha256=pins["64"])
        assert not verify(root,alternate,expected_head,2,wrong) and verify(root,alternate,head(alternate),2,wrong)
        altered=json.loads(prev);altered["paired_process_rows"][0]["worker_results"][1]["candidate_sha256"]="0"*64
        altered_bytes=json.dumps(altered).encode();assert anchor(altered_bytes) is None
        assert anchor(prev+b" ") is None
    return dict(evidence_class="ACTUAL_HOST_HISTORICAL_FIXTURE_BLOB_ANCHOR",source_commit="441e8c1a1f0ac69770e69228932309d935267855",source_git_blob=BLOB,observed_version_pins=pins,new_declared_history_head=expected_head,actual_version_bytes_reproduced=True,altered_prior_blob_denied=True,independent_declared_head_denies_reorder=True,caller_rehash_alternate_accepts=True,historical_blob_not_live_freshness_or_external_authority=True,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
