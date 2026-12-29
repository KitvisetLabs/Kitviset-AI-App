#!/usr/bin/env python3
"""Delayed true authorization must not outlive explicit owner invalidation."""
import importlib.util
import json
import threading
from pathlib import Path
def load_gate():
    p=Path(__file__).resolve().with_name("rendezvous.py")
    s=importlib.util.spec_from_file_location("gate",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def start(gate):
    answer=[];t=threading.Thread(target=lambda:answer.append(gate()),daemon=True);t.start()
    request=gate.requests.get(timeout=5);return t,answer,request
def finish(t,answer,wanted):
    t.join(5)
    if t.is_alive() or answer!=[wanted]:raise AssertionError("stale reply")
def packet(module,controller,mods):
    pos=[];negative=[]
    c,_,_,verify=module.setup(controller,mods);g=module.OwnerGate(verify,1)
    t,a,request=start(g);allowed=g.check()
    g.invalidate();c.revoke_key("one",True);g.publish(request,allowed);finish(t,a,False)
    negative.append("old check published after explicit invalidation")
    c,_,_,verify=module.setup(controller,mods);g=module.OwnerGate(verify,1)
    t,a,request=start(g);done,abandoned,box,stamp=request
    box.append((stamp,g.check()))
    g.invalidate();c.revoke_key("one",True);done.set();finish(t,a,False)
    negative.append("already assembled reply consumed after invalidation")
    c,_,_,verify=module.setup(controller,mods);g=module.OwnerGate(verify,1)
    t,a,request=start(g);g.publish(request,g.check());finish(t,a,True)
    pos.append("current epoch approved reply")
    return {"evidence_class":"HOST_EPOCH_FENCED_REPLY_FIXTURE","positive":pos,"negative":negative,
            "physical_devices":0,"actual_generated_tokens":0,"atomic_dispatch_guarantee":False}
if __name__=="__main__":
    g=load_gate();c,w=g.load_modules();print(json.dumps(packet(g,c,c.load_modules()),indent=2))
