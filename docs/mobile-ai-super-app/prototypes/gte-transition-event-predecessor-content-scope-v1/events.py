#!/usr/bin/env python3
"""Toy event membership revisions with independent predecessor and successor scope."""
import hashlib,json

def raw(epoch,revision,events,prior):
    return json.dumps(dict(epoch=epoch,revision=revision,source="toy-A",events=events,prior=prior),sort_keys=True,separators=(",",":")).encode()

def pin(b):return hashlib.sha256(b).hexdigest()

def admits(a,b,ap,bp):
    x,y=json.loads(a),json.loads(b)
    return pin(a)==ap and pin(b)==bp and y["prior"]==ap and x["source"]==y["source"] and y["epoch"]==x["epoch"]+1 and y["revision"]==x["revision"]+1

def packet():
    old=raw(1,7,["one","two"],None)
    good=raw(2,8,["one","new"],pin(old))
    wrong=raw(2,8,["one","new"],"0"*64)
    drift=raw(2,8,["uno","new"],pin(old))
    other_old=raw(1,7,["uno","two"],None)
    other_next=raw(2,8,["uno","new"],pin(other_old))
    assert admits(old,good,pin(old),pin(good))
    assert not admits(old,wrong,pin(old),pin(wrong))
    assert admits(old,drift,pin(old),pin(drift))
    assert not admits(old,drift,pin(old),pin(good))
    assert admits(other_old,other_next,pin(other_old),pin(other_next))
    assert not admits(other_old,other_next,pin(old),pin(other_next))
    return dict(evidence_class="ACTUAL_HOST_EVENT_PREDECESSOR_CONTENT_SCOPE",event_count=2,wrong_prior_self_rehashed_denied=True,content_drift_with_caller_successor_pin_accepts=True,independent_successor_pin_denies=True,co_replaced_chain_accepts=True,independent_prior_pin_denies=True,protected_event_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
