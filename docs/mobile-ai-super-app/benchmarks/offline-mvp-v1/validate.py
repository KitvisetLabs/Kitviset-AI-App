#!/usr/bin/env python3
"""Validate planned/actual mobile benchmark records; does not attest physical truth."""
from copy import deepcopy
from pathlib import Path
import argparse
import json

# python-jsonschema (Julian Berman/contributors, MIT), v4.26.0.
# https://github.com/python-jsonschema/jsonschema/tree/a7277432b0f7bcd0551f6e589d30457017125df4
from jsonschema import Draft202012Validator


def validate(schema, record):
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(record)
    if record["status"] != "measured":
        if record["evidence_class"] != "documentation_review" or record["offline_gate_passed"] is not None:
            raise ValueError("A non-measured record cannot claim a gate result or device evidence")
        if any(value is not None for value in record["metrics"].values()):
            raise ValueError("Do not assign measured metrics to planned/blocked records")
        for key in ("remote_inference_requests", "offline_generated_text", "cloud_fallback_observed", "cancellation_test_passed", "history_delete_passed"):
            if record["test"][key] is not None:
                raise ValueError("Non-measured record contains a claimed observed result")
        return
    if record["evidence_class"] != "device_measurement" or record["offline_gate_passed"] is None:
        raise ValueError("Measured record requires measurement evidence class and explicit gate result")
    for section in ("device", "runtime", "model", "test"):
        if any(value is None for value in record[section].values()):
            raise ValueError(f"Missing required measured identity/evidence: {section}")
    if record["device"]["ram_bytes"] < 1 or record["model"]["size_bytes"] < 1 or record["test"]["repetitions"] < 1 or not record["test"]["generation_settings"]:
        raise ValueError("Require positive RAM/model size/repetition count and fixed generation settings")
    for key in ("load_ms", "time_to_first_token_ms", "tokens_per_second", "peak_ram_bytes", "cancellation_latency_ms", "end_to_end_latency_ms"):
        if record["metrics"][key] is None:
            raise ValueError(f"Missing mandatory metric: {key}")
    t = record["test"]
    criteria = (
        record["model"]["verified_hash"] is True
        and t["network_mode"] == "offline_verified"
        and t["remote_inference_requests"] == 0
        and t["offline_generated_text"] is True
        and t["cloud_fallback_observed"] is False
        and t["cancellation_test_passed"] is True
        and t["history_delete_passed"] is True
    )
    if record["offline_gate_passed"] != criteria:
        raise ValueError("Offline gate result contradicts recorded observations")


def self_test(schema, planned):
    # Hypothetical measurements only for in-memory contract testing; never publish
    # this as a real measured record. Fixture SHA is deliberately synthetic.
    validate(schema, planned)
    synthetic = deepcopy(planned)
    synthetic.update(status="measured", evidence_class="device_measurement", offline_gate_passed=True)
    synthetic["device"] = dict(platform="Android", device_model="SYNTHETIC", soc="SYNTHETIC", os_version="SYNTHETIC", ram_bytes=1, available_storage_before_bytes=1, available_storage_after_bytes=1)
    synthetic["runtime"] = dict(name="SYNTHETIC", revision="SYNTHETIC", backend="SYNTHETIC", build_reference="SYNTHETIC", license_url="SYNTHETIC")
    synthetic["model"] = dict(artifact_id="SYNTHETIC", revision="SYNTHETIC", sha256="a"*64, format="SYNTHETIC", quantization="SYNTHETIC", license_url="SYNTHETIC", size_bytes=1, verified_hash=True)
    synthetic["test"] = dict(prompt_set_sha256="b"*64, generation_settings={"seed":1}, repetitions=1, network_mode="offline_verified", capture_method="SYNTHETIC", capture_artifact="SYNTHETIC", remote_inference_requests=0, offline_generated_text=True, cloud_fallback_observed=False, cancellation_test_passed=True, history_delete_passed=True)
    synthetic["metrics"] = dict(load_ms=1, time_to_first_token_ms=1, tokens_per_second=1, peak_ram_bytes=1, cancellation_latency_ms=1, battery_change_pct=None, peak_temperature_celsius=None, end_to_end_latency_ms=1)
    validate(schema, synthetic)
    failure = deepcopy(synthetic)
    failure["test"]["remote_inference_requests"] = 1
    failure["offline_gate_passed"] = False
    validate(schema, failure)
    cases = [
        (planned, (), "offline_gate_passed", True),
        (planned, ("metrics",), "load_ms", 1),
        (planned, ("test",), "cloud_fallback_observed", False),
        (synthetic, ("model",), "sha256", None),
        (synthetic, ("test",), "remote_inference_requests", 1),
        (synthetic, ("test",), "capture_artifact", None),
        (synthetic, ("metrics",), "load_ms", None),
        (synthetic, ("model",), "sha256", "invalid"),
        (synthetic, ("metrics",), "peak_ram_bytes", -1),
        (synthetic, ("device",), "device_model", None),
    ]
    for original, path, key, value in cases:
        changed = deepcopy(original)
        target = changed
        for segment in path:
            target = target[segment]
        target[key] = value
        try:
            validate(schema, changed)
        except Exception as error:
            from jsonschema import ValidationError
            if isinstance(error, (ValueError, ValidationError)):
                continue
            raise
        raise AssertionError(f"Invalid fixture accepted: {path}, {key}")
    return {"valid_records": 3, "invalid_records_rejected": len(cases), "physical_device_runs": 0}


def main():
    directory = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", type=Path, default=directory / "planned-record.json")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    schema = json.loads((directory / "mobile-benchmark.schema.json").read_text())
    record = json.loads(args.record.read_text())
    validate(schema, record)
    print(f"VALID: {record['record_id']} ({record['status']}; offline gate {record['offline_gate_passed']})")
    if args.self_test:
        planned = json.loads((directory / "planned-record.json").read_text())
        print(json.dumps(self_test(schema, planned), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
