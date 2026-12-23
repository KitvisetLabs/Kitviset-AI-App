# Mobile AI Super App — Device and Platform Compatibility Matrix

- **Status:** Initial research matrix — not a certification list
- **Date:** 2026-12-23

This matrix separates platform capabilities documented by vendors from capabilities that this project has actually tested. No device/runtime combination is project-certified yet.

| Area | Android | iOS | Project status |
|---|---|---|---|
| Local model inference | Native runtimes and vendor acceleration paths are available; LiteRT provides Android ML inference and supported GPU delegates | Core ML provides on-device execution and can use CPU, GPU and Neural Engine | Research evidence exists; project prototype pending |
| LLM runtime candidate | llama.cpp documents Android build/integration paths | llama.cpp publishes iOS XCFramework artifacts | Candidate only; benchmark required |
| Model download | App can download user-selected artifacts into app-controlled storage | Apple documents downloading and compiling Core ML models at runtime | Feasibility depends on artifact/runtime and OS policy |
| Private model storage | App-private storage is the default design target | App sandbox storage is the default design target | Must verify lifecycle, quota and backup behavior |
| Hardware acceleration | Depends on SoC, driver, delegate and runtime | Depends on Core ML support and device generation | Must test per device/backend |
| Background inference | OS lifecycle and background restrictions apply | OS lifecycle and background restrictions apply | No guarantee; best-effort |
| Downloaded Mini App logic | Must obey Android package and security rules | Apple executable-code and interpreted-code rules constrain design | Major design/policy risk; unresolved |
| Mini App storefront | Product and distribution model require policy review | App Store agreement restricts an app creating a storefront for other apps | Platform-specific design required |
| Offline inference | Technically feasible for compatible local models | Technically feasible for compatible local models | Must verify with network inspection |

## Research observations

- Android LiteRT documentation describes GPU delegates and hardware acceleration options. Availability is not universal across all hardware.
- Apple Core ML supports on-device prediction using CPU, GPU and Neural Engine, and Apple documents downloading and compiling model files on-device.
- llama.cpp currently documents Android integration/build guidance and publishes iOS XCFramework artifacts. This supports evaluation on both platforms but does not prove equal feature or accelerator coverage.
- Apple's Developer Program Agreement restricts downloaded executable code and places conditions on interpreted code. It also restricts App Store apps from creating a storefront for other apps. This must shape the iOS Mini App product design.

## Required device test record

For every tested combination, record:

- Manufacturer, exact device model and SoC.
- RAM, free storage and OS version.
- Runtime name/version/build flags.
- Model ID, immutable revision, format, quantization and license.
- Backend (CPU/GPU/NPU) and delegate/provider version.
- Model load time, time to first token, throughput, peak memory, battery and thermal behavior.
- Offline/network inspection result.
- Known crashes, unsupported operators and limitations.

## Sources

- Android LiteRT: https://developer.android.com/ai/custom
- Apple Core ML: https://developer.apple.com/documentation/coreml
- Apple download and compile models on-device: https://developer.apple.com/documentation/coreml/downloading-and-compiling-a-model-on-the-user-s-device
- llama.cpp Android guide: https://github.com/ggml-org/llama.cpp/blob/master/docs/android.md
- llama.cpp releases: https://github.com/ggml-org/llama.cpp/releases
- Apple Developer Program License Agreement: https://developer.apple.com/support/terms/apple-developer-program-license-agreement/
