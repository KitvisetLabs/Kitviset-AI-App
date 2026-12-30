#!/usr/bin/env python3
"""Synthetic Thai lexical retrieval; relevance does not establish factual truth."""
import json,unicodedata
from fractions import Fraction as F
DOCS={
"fresh-pickup":"รับหญ้าสดที่หน้าร้าน",
"dry-delivery":"ส่งหญ้าแห้งไปไร่",
"fee-unknown":"ค่าขนส่งยังไม่ทราบ",
"fee-known":"ค่าขนส่งทราบแล้ว",
}
QUERIES=[("รับหญ้าสด",{"fresh-pickup"}),("ส่งหญ้าแห้ง",{"dry-delivery"}),("ค่าขนส่ง",{"fee-unknown","fee-known"}),("ข้อมูลบัญชีส่วนตัว",set())]
def tokens(text,method):
    text=unicodedata.normalize("NFC",text)
    if method=="whitespace":return set(text.split())
    text="".join(text.split());return {text[i:i+2] for i in range(len(text)-1)}
def rank(query,method):
    q=tokens(query,method);out=[]
    for ident,txt in DOCS.items():
        d=tokens(txt,method);u=q|d
        score=F(len(q&d),len(u)) if u else F(0)
        if score:out.append((ident,score))
    return sorted(out,key=lambda x:(-x[1],x[0]))
def packet():
    rows=[]
    for query,relevant in QUERIES:
        for method in ("whitespace","char-bigram"):
            ranked=rank(query,method);top=[i for i,s in ranked[:2]]
            rows.append(dict(query=query,method=method,relevant=sorted(relevant),positive_ranked=[dict(id=i,score=str(s)) for i,s in ranked],top2_relevant=len(set(top)&relevant),no_positive_match=not ranked))
    assert all(r["no_positive_match"] for r in rows if r["method"]=="whitespace")
    assert all(r["top2_relevant"]==len(r["relevant"]) for r in rows if r["method"]=="char-bigram" and r["relevant"])
    unknown=rank(QUERIES[-1][0],"char-bigram");assert unknown # observed false matches; do not erase failure
    threshold=F(1,10) # exploratory threshold chosen after first failure, NOT held-out
    admitted=[(i,s) for i,s in unknown if s>=threshold];assert not admitted
    assert all(s>=threshold for q,relevant in QUERIES[:-1] for i,s in rank(q,"char-bigram") if i in relevant)
    conflict=rank("ค่าขนส่ง","char-bigram");assert {"fee-unknown","fee-known"}<=set(i for i,s in conflict[:2])
    return dict(evidence_class="ACTUAL_HOST_THAI_LEXICAL_RETRIEVAL",rows=rows,documents=DOCS,opposed_claims_retrieved=True,unknown_positive_false_matches=len(unknown),exploratory_threshold=str(threshold),unknown_admitted=len(admitted),threshold_heldout=False,answer_permission=False,actual_model_inference=0,native_devices=0,private_records=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2,ensure_ascii=False))
