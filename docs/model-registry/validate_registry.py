#!/usr/bin/env python3
"""Offline structural registry controls; not artifact or rights authorization."""
import copy,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def validate(record):
    if record.get("schema_version")!=1:raise ValueError("schema")
    seen=set();full=short=0
    for m in record["models"]:
        ident=m["model_id"];rev=m["revision"];status=m["revision_status"]
        if ident in seen or ident.split("/")[0]!=m["publisher"]:raise ValueError("model identity")
        seen.add(ident)
        if not isinstance(rev,str):raise ValueError("unresolved")
        if status=="full observed revision" and re.fullmatch(r"[0-9a-f]{40}",rev):full+=1
        elif status.startswith("abbreviated observed history") and re.fullmatch(r"[0-9a-f]{7,39}",rev):short+=1
        else:raise ValueError("revision/class")
        if m["source_card"] not in {f"https://huggingface.co/{ident}/{kind}/{rev}" for kind in ("tree","commit")}:
            raise ValueError("source scope")
        if m["metadata_api"]!=f"https://huggingface.co/api/models/{ident}" or m["history"]!=f"https://huggingface.co/{ident}/commits/main":raise ValueError("upstream scope")
        if not m["license_label"] or not m["license_note"]:raise ValueError("license metadata")
        if any(m[k] is not None for k in ("actual_weight_bytes_verified","device_benchmark")) or m["admission"]!="research-reference-only":raise ValueError("unsupported promotion")
    code_ids=set()
    for c in record["code_repositories"]:
        if c["id"] in code_ids or not re.fullmatch(r"[0-9a-f]{40}",c["sha"]) or c["source"]!=f'https://github.com/{c["id"]}/tree/{c["sha"]}':raise ValueError("code scope")
        code_ids.add(c["id"])
    return dict(models=len(seen),full=full,abbreviated=short,code=len(code_ids),code_license_unknown=sum(c.get("license") is None for c in record["code_repositories"]))
def packet():
    r=json.loads((ROOT/"open-model-registry-2026-12-30.json").read_text());observed=validate(r)
    assert observed==dict(models=75,full=65,abbreviated=10,code=12,code_license_unknown=2)
    cases={"duplicate_model":lambda x:x["models"].append(copy.deepcopy(x["models"][0])),
           "floating_main":lambda x:x["models"][0].update(source_card="https://huggingface.co/Qwen/Qwen3.5-9B/tree/main"),
           "wrong_precision_source":lambda x:x["models"][-1].update(source_card=x["models"][-2]["source_card"]),
           "abbreviated_as_full":lambda x:next(m for m in x["models"] if m["revision_status"].startswith("abbreviated")).update(revision_status="full observed revision"),
           "license_missing":lambda x:x["models"][0].update(license_label=""),
           "fake_weight_proof":lambda x:x["models"][0].update(actual_weight_bytes_verified=True),
           "fake_native_benchmark":lambda x:x["models"][0].update(device_benchmark={"passed":True}),
           "runtime_promotion":lambda x:x["models"][0].update(admission="install"),
           "code_revision_mismatch":lambda x:x["code_repositories"][0].update(sha="a"*40)}
    rejected=[]
    for name,mutate in cases.items():
        bad=copy.deepcopy(r);mutate(bad)
        try:validate(bad)
        except ValueError as e:rejected.append(dict(case=name,reason=str(e)))
        else:raise AssertionError(name)
    return dict(evidence_class="ACTUAL_HOST_MODEL_REGISTRY_STRUCTURE",observed=observed,negative_controls=rejected,network_requests=0,weights_downloaded=0,native_devices=0,authorization=False)
if __name__=="__main__":print(json.dumps(packet(),indent=2))
