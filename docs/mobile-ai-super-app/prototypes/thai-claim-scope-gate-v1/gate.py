#!/usr/bin/env python3
"""Synthetic structured claim scope separate from topical retrieval."""
import json,sys
from pathlib import Path
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"thai-lexical-retrieval-v1"))
from retrieve import rank
# Manual fixture metadata, not inferred from text; no live merchant records.
CLAIMS={
"fresh-pickup":dict(subject="fresh-grass",field="pickup",value="synthetic storefront",status="known",source="fixture-A"),
"dry-delivery":dict(subject="dry-grass",field="delivery",value="synthetic field",status="known",source="fixture-B"),
"fee-unknown":dict(subject="transport",field="fee",value=None,status="unknown",source="fixture-C"),
"fee-known":dict(subject="transport",field="fee",value=None,status="claimed-known",source="fixture-D"),
}
def gate(query,subject,field,expected_scope,current_sources):
    ranked=rank(query,"char-bigram");admitted=[i for i,s in ranked if s>=F(1,10)]
    if not expected_scope:return admitted,None,"missing independently specified scope"
    matched=[CLAIMS[i] for i in admitted if CLAIMS[i]["subject"]==subject and CLAIMS[i]["field"]==field and CLAIMS[i]["source"] in current_sources]
    if not matched:return admitted,None,"no current scoped record"
    values={c["value"] for c in matched}
    if any(c["status"]!="known" for c in matched) or None in values or len(values)!=1:
        return admitted,None,"unknown/conflicting/non-concrete"
    return admitted,next(iter(values)),"synthetic scoped claim only"
def packet():
    cases=[
      ("pickup","มารับหญ้าสดเอง","fresh-grass","pickup",True,{"fixture-A"},"synthetic storefront"),
      ("parcel","ส่งพัสดุไปไร่","parcel","delivery",True,{"fixture-B"},None),
      ("price","รับหญ้าสดราคาเท่าไร","fresh-grass","price",True,{"fixture-A"},None),
      ("fee","ค่าขนส่งไม่แน่นอน","transport","fee",True,{"fixture-C","fixture-D"},None),
      ("scope-missing","มารับหญ้าสดเอง","fresh-grass","pickup",False,{"fixture-A"},None),
      ("stale-source","มารับหญ้าสดเอง","fresh-grass","pickup",True,set(),None),
      ("wrong-subject","ไม่รับหญ้าสด","dry-grass","pickup",True,{"fixture-A","fixture-B"},None),
    ]
    rows=[]
    for label,q,subject,field,scope,sources,expected in cases:
        retrieved,value,reason=gate(q,subject,field,scope,sources);assert value==expected
        rows.append(dict(case=label,query=q,retrieved=retrieved,subject=subject,field=field,value=value,reason=reason,real_answer_authorized=False))
    assert len([r for r in rows if r["value"] is not None])==1
    return dict(evidence_class="ACTUAL_HOST_THAI_CLAIM_SCOPE_GATE",rows=rows,scope_externally_supplied_fixture=True,source_currentness_fixture_only=True,actual_model_inference=0,native_devices=0,private_records=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2,ensure_ascii=False))
