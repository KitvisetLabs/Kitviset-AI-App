# KIT-MOBILE-OFFLINE-001 — source review and offline benchmark contract

Date: 2026-12-29. Evidence: upstream documentation review + **actual software contract tests**. Physical mobile runs: **0**. Parent: [MVP](../../mvp-spec.md), [compatibility matrix](../../device-compatibility-matrix.md), source [main before this increment](https://github.com/KitvisetLabs/Kitviset-AI-App/commit/41f96dc35840a0d24e6b63e13435950d1f2d34df).

## Bounded decision from primary open-source sources

| Candidate | Observed in pinned upstream documentation (not project measurements) | Research decision |
|---|---|---|
| llama.cpp | The ggml authors and contributors: [Android guide](https://github.com/ggml-org/llama.cpp/blob/e7cf044795a45a80a7882f2399a462ab7135e521/docs/android.md) documents Android local loading/inference with GGUF, and [SwiftUI example](https://github.com/ggml-org/llama.cpp/blob/e7cf044795a45a80a7882f2399a462ab7135e521/examples/llama.swiftui/README.md) documents an iPhone local-inference sample with XCFramework. Commit `e7cf044795a45a80a7882f2399a462ab7135e521` dated 2026-12-29; [MIT](https://github.com/ggml-org/llama.cpp/blob/e7cf044795a45a80a7882f2399a462ab7135e521/LICENSE). | First paired Android/iOS feasibility spike because direct source evidence covers both mobile entrypoints; not a performance or compatibility winner. |
| LiteRT-LM | Google AI Edge/contributors: [README](https://github.com/google-ai-edge/LiteRT-LM/blob/fc17a81321127fa4c75e377980af1991c6f475a2/README.md) describes LLM-oriented cross-platform orchestration; [Kotlin guide](https://github.com/google-ai-edge/LiteRT-LM/blob/fc17a81321127fa4c75e377980af1991c6f475a2/docs/api/kotlin/getting_started.md) explicitly documents Android local engine and model path. Commit `fc17a81321127fa4c75e377980af1991c6f475a2` dated 2026-12-21; [Apache-2.0](https://github.com/google-ai-edge/LiteRT-LM/blob/fc17a81321127fa4c75e377980af1991c6f475a2/LICENSE). | Alternative candidate; obtain a pinned iOS-specific LLM integration/build artifact before paired comparison. Do not treat general cross-platform claims as proof for a chosen mobile model. |
| LiteRT lower-level API | Google AI Edge/contributors: [Swift API](https://github.com/google-ai-edge/LiteRT/blob/e9281ea8d2b42b95e1463f6ea8e24fed46563734/litert/swift/README.md) documents local model loading and hardware selection on Apple platforms. Commit `e9281ea8d2b42b95e1463f6ea8e24fed46563734` dated 2026-12-28; [Apache-2.0](https://github.com/google-ai-edge/LiteRT/blob/e9281ea8d2b42b95e1463f6ea8e24fed46563734/LICENSE). | Supporting platform evidence; lower-level API is not proof of a particular generative model running. |

All source statements inspected on 2026-12-29; [machine-readable provenance and rights](runtime-evidence-2026-12-29.json). No upstream source, model, image, binary or copyrighted excerpt is vendored or relicensed. Source licenses remain with respective owners; model artifact terms require separate review.

## Actual contract result

A [planned benchmark record](planned-record.json), [Draft 2020-12 schema](mobile-benchmark.schema.json), and [validator](validate.py) now implement an evidence gate. It distinguishes documentation/planning from a measured run and requires exact device/runtime/model identity, verified artifact SHA-256, pinned configuration and prompt hash, network mode/capture artifact, observed remote requests, local generation, cancellation, history delete and measured timing/memory before accepting a declared offline pass. Null means unknown/unmeasured, never zero. A record with a measured failure can be preserved; it must not claim pass.

Actual Python 3.12.16 / jsonschema 4.26.0 test: **3 valid in-memory contracts; 10 deliberate invalid contracts rejected**. Only the planned record is published. Two synthetic hypothetical measured records are internal test fixtures (one pass, one remote-request fail) and are not actual mobile measurements. Exact proposed code/JSON were run in memory in a read-only environment. [Recorded validation result](validation-result.json).

Reproduce from a Git checkout using existing Python with jsonschema==4.26.0:

```sh
python docs/mobile-ai-super-app/benchmarks/offline-mvp-v1/validate.py --self-test
```

Expected: planned record accepted with null gate, 3 positive + 10 negative tests, 0 device runs. Validation uses [python-jsonschema](https://github.com/python-jsonschema/jsonschema/tree/a7277432b0f7bcd0551f6e589d30457017125df4), Julian Berman/contributors, v4.26.0, tagged 2026-01-07, commit `a7277432b0f7bcd0551f6e589d30457017125df4`, [MIT](https://github.com/python-jsonschema/jsonschema/blob/a7277432b0f7bcd0551f6e589d30457017125df4/COPYING); standard Python 3.12 [json](https://docs.python.org/3.12/library/json.html), Python Software Foundation/CPython contributors, [PSF license](https://docs.python.org/3.12/license.html). No dependency code bundled.

## Measurement boundary and handoff

Use a pinned local model revision/hash, documented license, verified artifact, fixed public/synthetic prompts/settings, named device and OS, authorization, consent-safe raw logs, and controlled device-network isolation. Record end-to-end user-visible load/inference, TTFT, throughput, memory, cancellation and network evidence; report cold/warm separately. The upstream [llama-bench docs](https://github.com/ggml-org/llama.cpp/blob/e7cf044795a45a80a7882f2399a462ab7135e521/tools/llama-bench/README.md) (ggml authors, same MIT commit/date) describe repetition-based measurements but exclude tokenization and sampling; those measurements are not the full mobile app latency contract. Use local end-to-end instrumentation and separate runtime-only results.

Next task: inventory actual authorized Android and iOS test devices; choose one small compatible model artifact with verified rights and pin its checksum; build/run the Android offline spike first using the upstream guide, and validate the iOS feasibility path from the pinned SwiftUI source. Compare only identical generation settings and suitable matched model formats; record unavailable metrics explicitly. A remote inference request, unverified model hash, cloud fallback, or failed local user operation falsifies the offline gate; a passing validation script does **not** certify actual evidence or all MVP criteria. No paid compute, purchases, app publication or device/network measurements performed here. The project remains concept/feasibility before implementation.

[Qwen3 P0 candidate plan](QWEN3_P0_CANDIDATE_2026-12-29.md): publisher metadata candidate only, no model bytes/device result.
