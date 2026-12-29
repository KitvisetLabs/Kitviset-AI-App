#!/usr/bin/env python3
"""Synthetic explicit reset gate, never reset real user data."""
from dataclasses import dataclass
import json
@dataclass(frozen=True)
class Store:
    epoch:int
    head:str|None
    receipts:tuple
@dataclass(frozen=True)
class Intent:
    action:str
    epoch:int
    new_epoch:int
    confirmed:bool
def reset(store,intent,owner_authorized):
    if store.head is not None:return store,"not-uncertain"
    if type(owner_authorized) is not bool or not owner_authorized:return store,"owner-required"
    if type(intent) is not Intent or intent.action!="reset-all-local-history" or intent.confirmed is not True:return store,"confirmation-required"
    if type(intent.epoch) is not int or type(intent.new_epoch) is not int or intent.epoch!=store.epoch or intent.new_epoch!=store.epoch+1:return store,"epoch-mismatch"
    # Fresh empty fixture; no actual erasure, keys, platform or protected epoch.
    return Store(intent.new_epoch,"fresh-fixture-head",()),"reset-fixture"
def admit(store,epoch,receipt):
    return store.head is not None and type(epoch) is int and epoch==store.epoch and receipt in store.receipts
def packet():
    old=Store(4,None,("old-alpha","old-beta"));valid=Intent("reset-all-local-history",4,5,True)
    rows=[]
    def check(label,intent,owner,want,store=old):
        result,status=reset(store,intent,owner);assert status==want
        if want!="reset-fixture":assert result==store
        rows.append({"case":label,"status":status})
        return result
    check("knowledge of data not authority",valid,False,"owner-required")
    check("no explicit confirmation",Intent(valid.action,4,5,False),True,"confirmation-required")
    check("wrong scope",Intent("reset-alpha",4,5,True),True,"confirmation-required")
    check("stale epoch",Intent(valid.action,3,4,True),True,"epoch-mismatch")
    check("skipped epoch",Intent(valid.action,4,6,True),True,"epoch-mismatch")
    check("known head not uncertain",valid,True,"not-uncertain",Store(4,"known",old.receipts))
    assert not admit(old,4,"old-alpha")
    new=check("explicit full local reset",valid,True,"reset-fixture")
    assert new.epoch==5 and new.receipts==() and not admit(new,4,"old-alpha")
    replay=check("old reset intent replay",valid,True,"not-uncertain",new)
    assert replay==new
    after=Store(5,new.head,("new-alpha",));assert admit(after,5,"new-alpha") and not admit(after,4,"new-alpha")
    return {"evidence_class":"ACTUAL_HOST_EXPLICIT_RESET_EPOCH_STATE_CONTROL","rows":rows,"old_receipt_blocked":True,
            "new_epoch_receipt_admitted":True,"secure_monotonic_epoch":False,"production_authorization":False,"actual_erasure":False,
            "physical_devices":0,"real_user_data":0}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
