#!/usr/bin/env python3
"""Synchronous mid-call revocation and cleanup failure regressions."""
import hashlib
import importlib.util
import json
from pathlib import Path
def load_session():
    p=Path(__file__).resolve().with_name("session.py");s=importlib.util.spec_from_file_location("session",p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class Revoking:
    backend="fixture-local"
    def __init__(self,consent,exhaust=False):self.consent=consent;self.exhaust=exhaust
    def stream(self):
        if self.exhaust:
            yield "fixture before revoke"
            self.consent[0]=False;return
        self.consent[0]=False
        yield "fixture after revoke"
class CloseFault:
    backend="fixture-local"
    def stream(self):
        try:yield "fixture fragment"
        finally:raise RuntimeError("synthetic close fault")
def setup(m,adapter,permission):
    s=m.Session(adapter,permission);data=b"synthetic session regression"
    s.load(data,hashlib.sha256(data).hexdigest(),"fixture-local");return s
def packet(m):
    pos=[];neg=[]
    def reject(label,fn):
        try:fn()
        except (ValueError,RuntimeError):neg.append(label);return
        raise AssertionError(label)
    def clear(s,expected):
        assert s.state==expected and not s.history and not s.partial and s.iterator is None and s.prompt is None
    consent=[True];s=setup(m,Revoking(consent),lambda:consent[0]);s.start("fixture",1)
    reject("revoked during adapter next before bounded commit",s.tick);clear(s,"ready")
    consent=[True];s=setup(m,Revoking(consent,True),lambda:consent[0]);s.start("fixture",3);s.tick()
    reject("revoked during exhaustion before completed commit",s.tick);clear(s,"ready")
    consent=[True];s=setup(m,CloseFault(),lambda:consent[0]);s.start("fixture",3);s.tick()
    reject("manual cancel cleanup fault clears and faults session",s.cancel);clear(s,"faulted")
    reject("faulted session cannot restart",lambda:s.start("fixture",1))
    s=setup(m,CloseFault(),lambda:True);s.start("fixture",1)
    reject("bounded completion close failure not committed",s.tick);clear(s,"faulted")
    flags=[True,False]
    def permission():
        if flags[1]:raise ValueError("fixture permission failure")
        return flags[0]
    s=setup(m,m.AdapterFixture(),permission);s.start("fixture",3);s.tick();flags[1]=True
    reject("permission callback failure cancels",s.tick);clear(s,"ready")
    flags[1]=False;s.start("fixture",4)
    for _ in range(4):status=s.tick()
    assert status=="completed" and len(s.history)==1 and s.state=="ready"
    pos.append("ordinary completed fixture after permission recovery")
    s.delete_history();s.unload();assert not s.history and s.state=="empty"
    pos.append("history clear and unload after completion")
    return {"evidence_class":"HOST_MID_CALL_CONSENT_AND_CLEANUP_REGRESSION",
        "positive":pos,"negative":neg,"physical_devices":0,"actual_generated_tokens":0,
        "async_thread_safety":False,"durable_history":False}
if __name__=="__main__":print(json.dumps(packet(load_session()),indent=2))
