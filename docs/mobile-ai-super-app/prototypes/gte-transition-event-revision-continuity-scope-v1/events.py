#!/usr/bin/env python3
"""Toy event membership revision continuity versus separately valid scopes."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import raw
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    events=["toy-120","second"]
    def manifest(ep,rev):return raw(dict(epoch=ep,revision=rev,source="toy-A",events=[dict(index=i,event=x) for i,x in enumerate(events)]))
    p=manifest(1,7);n=manifest(2,8);skip=manifest(3,9);wrong=manifest(2,9)
    def valid(b,expect):return pin(b)==expect
    def chain(a,b,ap,bp):
        x=json.loads(a);y=json.loads(b)
        return valid(a,ap) and valid(b,bp) and x["source"]==y["source"] and y["epoch"]==x["epoch"]+1 and y["revision"]==x["revision"]+1
    assert chain(p,n,pin(p),pin(n))
    assert valid(skip,pin(skip)) and not chain(p,skip,pin(p),pin(skip))
    assert valid(wrong,pin(wrong)) and not chain(p,wrong,pin(p),pin(wrong))
    assert chain(n,skip,pin(n),pin(skip)) and not chain(n,skip,pin(p),pin(skip))
    return dict(evidence_class="ACTUAL_HOST_EVENT_REVISION_CONTINUITY_SCOPE",event_count=2,individually_valid_skipped_epoch_denied=True,individually_valid_wrong_revision_denied=True,caller_replaced_chain_pins_accept=True,independent_prior_pin_denies=True,protected_event_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
