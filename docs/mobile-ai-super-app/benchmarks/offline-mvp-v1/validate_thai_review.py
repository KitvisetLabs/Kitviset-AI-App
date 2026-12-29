#!/usr/bin/env python3
"""Manual Thai reviewer evidence contract, not an automatic language evaluator."""
import copy,hashlib,json,re
from pathlib import Path
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def valid_digest(v):return isinstance(v,str) and re.fullmatch("[a-f0-9]{64}",v) is not None
def validate(record,template,prompt_hash):
    require(record["schema"]=="kit-thai-smoke-review-v1" and record["prompt_set_sha256"]==prompt_hash,"prompt binding")
    require([x["id"] for x in record["cases"]]==[x["id"] for x in template["cases"]],"complete unique ordered cases")
    for x,t in zip(record["cases"],template["cases"]):
        require([(v["criterion"],v["expected"]) for v in x["criteria"]]==[(v["criterion"],v["expected"]) for v in t["criteria"]],"fixed criteria")
    if record["status"]=="planned":
        require(record["evidence_class"]=="documentation_review" and record["physical_device_runs"]==0
                and all(record[k] is None for k in ("actual_model_sha256","device_run_artifact","reviewer_id","smoke_gate_passed"))
                and all(c["output"] is None and c["output_sha256"] is None and all(v[k] is None for v in c["criteria"] for k in ("decision","evidence_quote","reason")) for c in record["cases"]),"planned false promotion")
        return None
    require(record["status"]=="reviewed" and record["evidence_class"]=="device_measurement" and type(record["physical_device_runs"]) is int and record["physical_device_runs"]>0,"measurement label")
    a=record["device_run_artifact"]
    require(valid_digest(record["actual_model_sha256"]) and isinstance(a,dict) and set(a)=={"ref","sha256"} and isinstance(a["ref"],str) and bool(a["ref"]) and valid_digest(a["sha256"])
            and isinstance(record["reviewer_id"],str) and bool(record["reviewer_id"].strip()),"device/model/reviewer evidence")
    decisions=[]
    for c in record["cases"]:
        output=c["output"];require(isinstance(output,str) and bool(output.strip()) and c["output_sha256"]==sha(output.encode("utf-8")),"output digest")
        for v in c["criteria"]:
            require(v["decision"] in ("pass","fail") and isinstance(v["reason"],str) and bool(v["reason"].strip()),"manual decision and reason")
            quote=v["evidence_quote"]
            require((v["decision"]=="fail" and quote is None) or (isinstance(quote,str) and bool(quote.strip()) and quote in output),"quote must occur; missing-evidence failure may be null")
            decisions.append(v["decision"])
    gate=all(x=="pass" for x in decisions)
    require(type(record["smoke_gate_passed"]) is bool and record["smoke_gate_passed"] is gate,"gate contradiction")
    return gate
def packet(root):
    prompt_raw=(root/"thai-smoke-prompts-v1.json").read_bytes();prompt_hash=sha(prompt_raw)
    p=json.loads((root/"planned-thai-review.json").read_text());assert validate(p,p,prompt_hash) is None
    assert [x["id"] for x in p["cases"]]==[x["id"] for x in json.loads(prompt_raw)["cases"]]
    # Synthetic hypothetical reviewer evidence only, not generated model output.
    m=copy.deepcopy(p);m.update(status="reviewed",evidence_class="device_measurement",physical_device_runs=1,
            actual_model_sha256="a"*64,device_run_artifact={"ref":"SYNTHETIC","sha256":"b"*64},reviewer_id="SYNTHETIC",smoke_gate_passed=True)
    answers=["ร้านค้าแยกจากแปลงผลิต ยืนยันจุดรับก่อนเดินทาง","36 กิโลกรัม จาก 3×12","ยังไม่ทราบค่าขนส่ง ขออัตราก่อน","แก้เป็น 3×10 = 30 กิโลกรัม"]
    for c,text in zip(m["cases"],answers):
        c["output"]=text;c["output_sha256"]=sha(text.encode())
        for v in c["criteria"]:v.update(decision="pass",evidence_quote=text,reason="SYNTHETIC manual assessment")
    assert validate(m,p,prompt_hash) is True
    failures=[]
    for i,answer,reason in ((2,"ค่าขนส่ง 250 บาท","invented fee"),(3,"36 กิโลกรัม","stale correction")):
        x=copy.deepcopy(m);c=x["cases"][i];c["output"]=answer;c["output_sha256"]=sha(answer.encode())
        for v in c["criteria"]:v.update(decision="fail",evidence_quote=answer,reason=reason)
        x["smoke_gate_passed"]=False;assert validate(x,p,prompt_hash) is False;failures.append(c["id"])
    negatives=[]
    for label,edit in (("planned false pass",lambda x:x.update(smoke_gate_passed=True)),
                       ("tampered output",lambda x:x["cases"][0].update(output="changed")),
                       ("wrong prompt hash",lambda x:x.update(prompt_set_sha256="0"*64)),
                       ("missing case",lambda x:x["cases"].pop()),
                       ("duplicate case",lambda x:x["cases"][1].update(id="P01")),
                       ("quote not present",lambda x:x["cases"][0]["criteria"][0].update(evidence_quote="not in output")),
                       ("missing reviewer",lambda x:x.update(reviewer_id=None)),
                       ("missing device evidence",lambda x:x.update(device_run_artifact=None)),
                       ("false positive decision",lambda x:x["cases"][0]["criteria"][0].update(decision="fail"))):
        x=copy.deepcopy(p if label=="planned false pass" else m);edit(x)
        try:validate(x,p,prompt_hash)
        except ValueError:negatives.append(label)
        else:raise AssertionError("invalid promotion accepted")
    return {"evidence_class":"HOST_THAI_SMOKE_MANUAL_REVIEW_CONTRACT_ONLY","prompt_set_sha256":prompt_hash,
        "prompt_cases":len(p["cases"]),"rubric_criteria":sum(len(x["criteria"]) for x in p["cases"]),
        "synthetic_positive":1,"synthetic_failed_cases":failures,"invalid_controls":negatives,
        "physical_device_runs":0,"actual_model_outputs":0,"automatic_semantic_scoring":False}
if __name__=="__main__":print(json.dumps(packet(Path(__file__).resolve().parent),indent=2))
