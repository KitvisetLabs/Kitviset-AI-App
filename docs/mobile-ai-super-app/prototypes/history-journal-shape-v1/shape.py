#!/usr/bin/env python3
"""Validate untrusted journal shape before authenticating; host fixture only."""
import copy,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"history-authenticated-anchor-v1"))
from journal import append,authenticate,admit,tag,GENESIS
def digest(s):return type(s) is str and re.fullmatch(r"[0-9a-f]{64}",s) is not None
def strict(chain,head):
    if type(chain) is not list:return "invalid-shape"
    for i,record in enumerate(chain,1):
        if type(record) is not dict or set(record)!={"body","tag"} or not digest(record["tag"]):return "invalid-shape"
        b=record["body"]
        if type(b) is not dict or set(b)!={"seq","prior","action","scope","opaque_id"}:return "invalid-shape"
        if type(b["seq"]) is not int or b["seq"]!=i or not digest(b["prior"]):return "invalid-shape"
        if b["action"]!="delete" or type(b["scope"]) is not str or not b["scope"] or type(b["opaque_id"]) is not str or not b["opaque_id"]:return "invalid-shape"
    if head is None:return "blocked-freshness-unknown"
    if type(head) not in (tuple,list) or len(head)!=2 or type(head[0]) is not int or head[0]<0 or not digest(head[1]):return "invalid-head"
    return admit(chain,head)
def packet():
    current=append([],"alpha","opaque");head=authenticate(current)
    rows=[]
    def check(label,chain,h,want):
        got=strict(chain,h);assert got==want,(label,got);rows.append({"case":label,"status":got})
    check("valid",current,head,"authenticated-current-head")
    check("missing head",current,None,"blocked-freshness-unknown")
    check("nonlist",{},head,"invalid-shape")
    check("record null",[None],head,"invalid-shape")
    check("body list",[{"body":[],"tag":GENESIS}],head,"invalid-shape")
    bad=copy.deepcopy(current);bad[0]["body"]["seq"]=True;bad[0]["tag"]=tag(bad[0]["body"])
    old=authenticate(bad);assert old is not None
    check("valid MAC but boolean sequence",bad,old,"invalid-shape")
    bad=copy.deepcopy(current);bad[0]["body"]["scope"]="";bad[0]["tag"]=tag(bad[0]["body"])
    check("valid MAC but empty scope",bad,authenticate(bad),"invalid-shape")
    check("boolean head sequence",current,(True,head[1]),"invalid-head")
    check("integer digest",current,(1,123),"invalid-head")
    check("short digest",current,(1,"abc"),"invalid-head")
    check("negative head sequence",current,(-1,head[1]),"invalid-head")
    wrong=append([],"alpha","wrong");check("valid alternate event",wrong,head,"rejected-stale-or-different-head")
    return {"evidence_class":"ACTUAL_HOST_UNTRUSTED_JOURNAL_SHAPE_CONTROLS","rows":rows,
            "prior_authentication_accepted_boolean_sequence":True,"native_secure_head":False,"physical_devices":0,"real_user_data":0}
if __name__=="__main__":print(json.dumps(packet(),indent=2))
