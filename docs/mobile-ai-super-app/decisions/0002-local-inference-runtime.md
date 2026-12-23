# ADR 0002: Local Inference Runtime Strategy

- **Status:** Proposed — runtime selection is not final
- **Date:** 2026-12-23
- **Scope:** On-device model execution

## Context

The Super App must execute inference on the phone and must not silently call a cloud AI API. The product spans text, image, audio and video workloads, multiple model formats and different mobile hardware.

No single runtime should be assumed to support every model, modality, accelerator and mobile OS.

## Decision proposal

Adopt a **runtime adapter architecture**, not a single-runtime architecture.

### Initial text-model proof of concept

Evaluate **llama.cpp with GGUF** as the first LLM path because the project publishes Android build guidance and iOS XCFramework artifacts. This makes it a credible candidate for a cross-mobile text-inference experiment, not a guarantee of equal performance or full feature parity.

### Additional runtime adapters

- **Core ML:** evaluate for iOS-native model execution and Apple hardware acceleration.
- **LiteRT:** evaluate for Android mobile ML workloads and supported GPU/NPU delegates.
- **ONNX Runtime:** evaluate for models already available in compatible ONNX form and supported execution providers.
- **MLC LLM:** retain as an alternative LLM backend for supported model/device combinations.

The Model Manager must distinguish model artifact formats from executable runtime formats. Safetensors is not, by itself, a universal mobile inference runtime format.

## Runtime interface requirements

The platform-facing interface should cover:

- Capability discovery and compatibility checks.
- Model validation and load/unload.
- Token or task streaming where supported.
- Cancellation and bounded execution.
- Resource estimates and runtime telemetry.
- Structured errors for unsupported operators, memory pressure and accelerator failure.
- Explicit backend identity and version.
- No network access from the inference execution path.

The interface must not pretend that every backend has identical features. Capabilities are negotiated and exposed explicitly.

## MVP experiment

Compare at least one CPU path and one available accelerator path where practical. Record:

- Device model, SoC, OS version and RAM.
- Model name, exact revision, format, quantization and license.
- Runtime version, build flags and backend.
- Model load time, time to first token, tokens/second.
- Peak memory, battery/thermal observations and failure behavior.
- Offline network inspection results.

Do not select a model solely by compressed file size. Account for weights, KV cache, activations, temporary buffers and runtime overhead.

## Consequences

- Multiple adapters increase engineering and test complexity.
- A model can be available in a source repository yet remain incompatible with a given phone.
- Some models may require conversion, quantization or compilation before use.
- Hardware acceleration is device/backend-specific and must be measured rather than inferred from the presence of a GPU or NPU.

## References

- llama.cpp Android build guide: https://github.com/ggml-org/llama.cpp/blob/master/docs/android.md
- llama.cpp build documentation: https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md
- llama.cpp releases / platform artifacts: https://github.com/ggml-org/llama.cpp/releases
- Apple Core ML: https://developer.apple.com/documentation/coreml
- Android LiteRT: https://developer.android.com/ai/custom

## Revisit when

The first device benchmarks show a better-supported runtime for the selected MVP model, or a backend fails required offline, memory, stability or distribution tests.
