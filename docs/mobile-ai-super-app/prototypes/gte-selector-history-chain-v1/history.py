#!/usr/bin/env python3
"""Toy selector history chain with independently expected current head."""
import json,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-versioned-no-overwrite-v1"))
from version import pack,setup,hashb,publish,inspect_version,durable_write
def entry(g,previous,version):return dict(generation=g,previous_sha256=previous,version_sha256=version)
def raw(d):return json.dumps(d,sort_keys=True,separators=(",",":")).encode()
def head(chain):return hashb(raw(chain[-1])).hex()
def append(chain,version):
    return chain+[entry(len(chain)+1,head(chain) if chain else "0"*64,version)]
def verify(root,chain,expected_head,expected_generation,selector):
    if not chain or len(chain)!=expected_generation or head(chain)!=expected_head:return False
    prev="0"*64
    for i,d in enumerate(chain,1):
        if set(d)!={"generation","previous_sha256","version_sha256"} or type(d["generation"]) is not int or d["generation"]!=i or d["previous_sha256"]!=prev:return False
        try:p=bytes.fromhex(d["version_sha256"])
        except (ValueError,TypeError):return False
        if len(p)!=32 or inspect_version(root,p) is None:return False
        prev=hashb(raw(d)).hex()
    return selector==dict(generation=expected_generation,version_sha256=chain[-1]["version_sha256"])
def packet():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);_,a=publish(root,pack(setup(768,32,"sparse",False)));_,b=publish(root,pack(setup(768,64,"sparse",False)));_,c=publish(root,pack(setup(768,128,"sparse",False)))
        first=append([],a.hex());second=append(first,b.hex());current=append(second,c.hex());expected=head(current);selector=dict(generation=3,version_sha256=c.hex())
        assert verify(root,current,expected,3,selector)
        altered=append(append(append([],a.hex()),c.hex()),b.hex());wrong=dict(generation=3,version_sha256=b.hex())
        assert not verify(root,altered,expected,3,wrong) and verify(root,altered,head(altered),3,wrong)
        prior_selector=dict(generation=2,version_sha256=b.hex())
        assert not verify(root,second,expected,3,prior_selector) and verify(root,second,head(second),2,prior_selector)
        broken=[dict(x) for x in current];broken[1]["previous_sha256"]="0"*64
        assert not verify(root,broken,head(broken),3,selector)
        assert not verify(root,current,expected,3,wrong)
        durable_write(root/(b.hex()+".pack"),b"historical mutation");assert not verify(root,current,expected,3,selector)
    return dict(evidence_class="ACTUAL_HOST_SELECTOR_HISTORY_CHAIN_SCOPE",active_chain_accept=True,rehashed_history_independent_head_denies=True,caller_rehash_history_accepts=True,rollback_current_head_denies=True,co_rollback_head_generation_accepts=True,broken_link_wrong_selector_denied=True,historical_version_mutation_denied=True,fixture_head_not_protected_authority=True,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
