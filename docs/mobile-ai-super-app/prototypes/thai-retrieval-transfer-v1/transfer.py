#!/usr/bin/env python3
"""Transfer previously frozen exploratory retrieval cutoff to new synthetic queries."""
import json,sys
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"thai-lexical-retrieval-v1"))
from retrieve import rank,DOCS
# New query texts and manual topical relevance, no retuning.
QUERIES=[
("มารับหญ้าสดเอง",{"fresh-pickup"},"paraphrase"),
("ส่งพัสดุไปไร่",set(),"unrelated-shared-terms"),
("ราคาเท่าไหร่",set(),"unknown-price"),
("รับหญ้าสดราคาเท่าไร",{"fresh-pickup"},"topic-not-price-proof"),
("ค่าขนส่งไม่แน่นอน",{"fee-known","fee-unknown"},"conflicting-topic"),
("ไม่รับหญ้าสด",{"fresh-pickup"},"negated-topic"),
]
THRESHOLD=F(1,10)
def packet():
    rows=[]
    for q,relevant,kind in QUERIES:
        ranked=rank(q,"char-bigram");admitted={i for i,s in ranked if s>=THRESHOLD}
        rows.append(dict(query=q,kind=kind,relevant=sorted(relevant),ranked=[dict(id=i,score=str(s)) for i,s in ranked],admitted=sorted(admitted),true_positive=len(admitted&relevant),false_positive=len(admitted-relevant),false_negative=len(relevant-admitted),answer_authorized=False))
    # No model used. Don't tune cutoff on this transfer set or erase counterexamples.
    assert any(row["false_positive"] for row in rows)
    assert all(not row["answer_authorized"] for row in rows)
    return dict(evidence_class="ACTUAL_HOST_THAI_RETRIEVAL_TRANSFER",rows=rows,threshold=str(THRESHOLD),threshold_changed=False,synthetic_query_holdout_only=True,corpus_unchanged=True,totals={k:sum(r[k] for r in rows) for k in ("true_positive","false_positive","false_negative")},actual_model_inference=0,native_devices=0,private_records=0)
if __name__=="__main__":print(json.dumps(packet(),indent=2,ensure_ascii=False))
