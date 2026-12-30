#!/usr/bin/env python3
"""Toy event index identity alone aliases across epoch and source labels."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import raw
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    events=["toy-119","second"]
    def weak(ev):return [pin(raw(dict(index=i,event=x))) for i,x in enumerate(ev)]
    def scoped(ev,epoch,source):return [pin(raw(dict(index=i,event=x,epoch=epoch,source=source))) for i,x in enumerate(ev)]
    expected=scoped(events,2,"toy-A")
    def admit(ev,ep,src,pins):return len(ev)==2 and len(set(ev))==2 and scoped(ev,ep,src)==pins
    assert admit(events,2,"toy-A",expected)
    assert not admit(events,1,"toy-A",expected) and not admit(events,2,"toy-B",expected)
    assert admit(events,1,"toy-A",scoped(events,1,"toy-A")) and admit(events,2,"toy-B",scoped(events,2,"toy-B"))
    assert weak(events)==weak(list(events))
    return dict(evidence_class="ACTUAL_HOST_EVENT_EPOCH_SOURCE_SCOPE",event_count=2,unscoped_event_pins_alias=True,independent_epoch_source_pin_denies=True,caller_replaced_pins_accept=True,protected_event_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
