# ADR 0001: Mobile Platform Strategy

- **Status:** Proposed — validate with Android and iOS prototypes
- **Date:** 2026-12-23
- **Scope:** Mobile AI Super App only

## Context

The product is mobile-only and should target Android and iOS without assuming that one UI framework makes native inference, storage, background execution, security or distribution identical across operating systems.

## Decision proposal

1. Treat Android and iOS as first-class targets from the beginning. Do not build an Android-only architecture and defer iOS feasibility.
2. Keep the product architecture platform-neutral at the service/API boundary, while implementing OS-specific adapters for storage, lifecycle, permissions, hardware acceleration and distribution.
3. Evaluate Flutter as a shared UI candidate, not as the inference/runtime/security abstraction.
4. Keep inference engines behind a narrow native-facing interface. A platform may use different execution backends while exposing the same app-level operations.
5. Use native platform capabilities where required: Android-specific runtime/delegate integration on Android and Core ML/native frameworks on iOS.
6. Do not promise support for an operating system or device class until the relevant build, inference, offline and lifecycle tests pass.

## Consequences

- Shared UI may reduce duplicated presentation work, but native engineering remains necessary.
- Runtime and model compatibility must be reported per OS/device/backend.
- Background inference is best-effort and must be resumable/cancellable where the OS permits.
- iOS distribution rules may constrain how downloadable Mini App logic is delivered. The Mini App concept must not assume an unrestricted third-party executable-code marketplace.

## Validation required

- Build a minimal Android shell and a minimal iOS shell using the same service contract.
- Load and run the same small test model on each platform, even if different backends are used.
- Verify private model storage, import/download, cancellation, offline operation and lifecycle recovery.
- Record build tooling, minimum OS versions, package size and device-specific failures.
- Review current Apple distribution requirements before finalizing Mini App packaging.

## Revisit when

A prototype demonstrates that the proposed shared UI or native adapter approach causes unacceptable maintenance, performance, security or store-compliance costs.

## References

- Apple Core ML: https://developer.apple.com/documentation/coreml
- Apple Developer Program License Agreement, executable-code requirements: https://developer.apple.com/support/terms/apple-developer-program-license-agreement/
- Android LiteRT overview: https://developer.android.com/ai/custom
