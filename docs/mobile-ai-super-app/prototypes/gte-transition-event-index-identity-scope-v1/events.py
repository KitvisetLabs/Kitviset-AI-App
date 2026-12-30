#!/usr/bin/env python3
"""Toy independently expected per-event index and identity versus equal-size substitution."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gte-signed-key-expectation-scope-v1"))
from keyscope import raw
def pin(b):return hashlib.sha256(b).hexdigest()
def packet():
    expected=["toy-118","second"];changed=["toy-119","second"];reversed_events=list(reversed(expected))
    def event_pins(ev):return [pin(raw(dict(index=i,event=x))) for i,x in enumerate(ev)]
    expected_pins=event_pins(expected)
    assert len(raw(expected))==len(raw(changed))==len(raw(reversed_events))
    assert len(expected)==len(changed)==len(reversed_events)==2
    assert event_pins(changed)[1]==expected_pins[1] and event_pins(changed)[0]!=expected_pins[0]
    assert event_pins(reversed_events)!=expected_pins
    def admit(ev,pins):return len(ev)==2 and len(set(ev))==2 and event_pins(ev)==pins
    assert admit(expected,expected_pins) and not admit(changed,expected_pins) and not admit(reversed_events,expected_pins) and admit(changed,event_pins(changed))
    return dict(evidence_class="ACTUAL_HOST_EVENT_INDEX_IDENTITY_SCOPE",event_count=2,serialized_bytes=len(raw(expected)),equal_count_size_replacement=True,independent_index_identity_denies_replacement=True,independent_index_identity_denies_reorder=True,unchanged_second_event_pin_matches=True,caller_replaced_pins_accept=True,protected_event_source=None,actual_live_authority=False,native_devices=0,model_inference=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
