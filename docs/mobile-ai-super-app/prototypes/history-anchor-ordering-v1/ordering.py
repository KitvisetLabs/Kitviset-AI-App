#!/usr/bin/env python3
"""Synthetic durable journal/head ordering faults; no secure monotonic storage."""
import json,sys,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"history-authenticated-anchor-v1"))
from journal import append,authenticate,admit
def gate(chain,head):
    return admit(chain,head)=="authenticated-current-head"
def packet():
    old=append([],"alpha","receipt-old");new=append(old,"alpha","receipt-new")
    prior=authenticate(old);current=authenticate(new)
    states=[("old before approved mutation",old,prior,True),
            ("journal first, crash before head",new,prior,False),
            ("head first, crash before journal",old,current,False),
            ("both writes completed",new,current,True),
            ("unknown independent head",new,None,False),
            ("co-rollback still accepted",old,prior,True)]
    rows=[]
    for label,chain,head,want in states:
        got=gate(chain,head);assert got is want
        rows.append({"case":label,"admitted":got,"status":admit(chain,head)})
    # Recover only from exact authenticated approved event with independently retained head.
    approved=copy.deepcopy(new)
    recovered=gate(approved,current);assert recovered
    wrong=append(old,"alpha","other-receipt");assert not gate(wrong,current)
    assert not gate(approved,None)
    return {"evidence_class":"ACTUAL_HOST_AUTHENTICATED_JOURNAL_WRITE_ORDER_CONTROLS",
            "ordering_controls":rows,"exact_approved_event_recovery":recovered,"wrong_event_recovery_rejected":True,
            "unknown_head_recovery_rejected":True,"actual_storage_crash_test":False,
            "native_secure_head":False,"physical_devices":0,"real_user_data":0}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
