# ADR 0003: Mini App Packaging and Sandbox

- **Status:** Proposed — platform policy review required
- **Date:** 2026-12-23
- **Scope:** Third-party Mini App execution

## Context

The product vision includes a Mini App Store and an open developer ecosystem. Downloaded Mini Apps must not receive unrestricted native privileges, execute arbitrary native binaries or bypass the operating-system sandbox.

Android and iOS have different executable-code and app-distribution rules. In particular, Apple's developer agreement restricts downloaded executable code and limits interpreted code; it also prohibits an App Store-distributed app from creating a storefront for other apps. This creates a material design constraint for the proposed Mini App Store on iOS.

## Decision proposal

1. Define .aipack as a declarative package format, not as a container for arbitrary native executables.
2. Start with a constrained UI and application-logic environment, such as WebView plus WebAssembly where supported, exposed through a capability-based Mini App SDK.
3. Keep privileged functions inside the signed Super App host and native adapters.
4. Mini Apps request named capabilities. The Permission Broker grants, denies, scopes and revokes access.
5. Model execution is requested through the Model Manager / inference service; Mini Apps do not load arbitrary native libraries.
6. Treat Mini App code, manifests, model metadata and tools as untrusted input.
7. Keep platform-specific distribution policy as a release gate. Do not promise an iOS third-party Mini App storefront until a compliant distribution and product design is confirmed.

## Initial permission categories

- Model discovery and inference requests.
- User-selected file access.
- User-selected photos/media.
- Camera and microphone.
- Local notifications.
- Agent-to-agent messaging through declared APIs.
- Network access for explicitly declared non-inference features only; disabled by default.
- Sensitive capabilities such as contacts or location only when justified and separately approved.

## Package validation

Each package should declare:

- Package ID, version, publisher and compatibility range.
- Entry point and constrained runtime requirements.
- Requested permissions and purpose descriptions.
- Model/runtime dependencies.
- Integrity digest and publisher signature.
- License, provenance and update channel.
- Resource limits and supported device capabilities.

Reject packages with unknown mandatory capabilities, invalid signatures, incompatible dependencies or prohibited executable payloads.

## Consequences and open questions

- A constrained runtime reduces native flexibility but improves portability and isolation.
- Some Mini App experiences may need to be implemented as host-provided features rather than downloadable logic, especially on iOS.
- The product concept of a Mini App Store may need different implementations by platform while preserving a common discovery/catalog experience.
- Legal and store-policy review is required before shipping third-party Mini App distribution.

## References

- Apple Developer Program License Agreement: https://developer.apple.com/support/terms/apple-developer-program-license-agreement/
- Apple App Review Guidelines: https://developer.apple.com/app-store/review/guidelines/

## Revisit when

A working package prototype exists on both platforms and a documented policy review confirms the intended distribution model.

## Host reference 2026-12-29
[Permission decision prototype](../prototypes/mini-app-policy-v1/README.md) verifies default deny, approved scoped grants, revocation and no remote inference under declared network capability; actual sandbox/host classification/signing/platform policy remain open.

[Signed declarative inspection fixture](../prototypes/signed-mini-app-inspection-v1/README.md) tests Ed25519, explicit trusted publisher key and payload integrity; 2 accepted and 11 rejected; no install/actual sandbox/production keys.

[Signed review trust lifecycle](../prototypes/signed-review-trust-v1/README.md) tests key approval/revocation, publisher continuity, version rollback and no grant from signature; persistence and actual consent open.
