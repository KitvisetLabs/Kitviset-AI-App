# Mobile AI Super App — MVP Specification

- **Status:** Draft for feasibility prototype
- **Date:** 2026-12-23
- **Parent specification:** [Project requirements](./README.md)
- **Development roadmap:** [Development plan](./development-plan.md)

## 1. MVP objective

Prove the product's most important promise: a user can install a mobile app and a compatible model, disconnect from the internet, and conduct a text conversation with inference performed entirely on the phone.

This is a technical proof of concept, not the complete Super App, Mini App Store or multi-agent product.

## 2. In scope

- One Android build and one iOS feasibility build.
- One basic chat screen.
- One locally stored text model selected after device and license evaluation.
- One inference runtime adapter for the first experiment.
- Model import or user-authorized download.
- Model load/unload and generation cancellation.
- Local conversation storage with a delete-history action.
- Clear offline/network status.
- A network-isolation test proving inference does not call a remote AI endpoint.
- Basic benchmark and known-limitations report.

## 3. Out of scope

- Third-party Mini App Store and package execution.
- Public model marketplace or repository federation.
- Multi-agent orchestration.
- Image/video generation.
- Voice conversation.
- Cloud synchronization, cloud inference or remote AI fallback.
- Payments, subscriptions and developer monetization.
- Background inference guarantees.

These capabilities remain in the long-term product requirements and later roadmap phases.

## 4. User acceptance criteria

1. The app can be installed on a named, supported mobile device.
2. The user can import or download the selected model into app-controlled storage.
3. The app verifies the artifact before loading it.
4. The user can send a prompt and receive generated text without a network connection.
5. Network inspection during inference shows no remote AI inference traffic.
6. The user can cancel generation and unload the model without corrupting local data.
7. The user can delete local conversation history.
8. The app reports unsupported model/device combinations clearly rather than crashing or falling back to cloud inference.
9. The benchmark report records the exact device, OS, model revision, quantization, runtime and backend.

## 5. Measurement plan

Record at minimum:

- Device manufacturer/model, SoC, RAM and OS version.
- Available storage before and after installation.
- Model artifact size and estimated runtime memory.
- Model load time and cold-start behavior.
- Time to first token and steady-state tokens/second.
- Peak memory, battery change and thermal behavior during a fixed test.
- Generation cancellation latency and stability.
- Network requests during download and during offline inference.

Do not compare performance across devices unless model revision, prompt, generation settings and measurement method are controlled.

## 6. Proposed implementation sequence

1. Inventory actual Android and iOS test devices.
2. Choose a small text model with a verified license and a format supported by the candidate runtime.
3. Build a minimal runtime spike on Android.
4. Build the corresponding iOS feasibility spike early.
5. Add the same narrow inference interface to both shells.
6. Add offline/network isolation tests.
7. Publish benchmark results and architecture decisions before expanding scope.

## 7. Exit gate

The MVP is complete only when the offline text conversation is reproducible on at least one named device, the iOS path has been tested and documented, and no-cloud-inference behavior is verified by network inspection.

A successful prototype does not establish that all models, modalities or mobile devices are supported.


## Benchmark record contract (2026-12-29)
Use the [offline MVP benchmark contract](benchmarks/offline-mvp-v1/README.md) for reproducible device/runtime/model/network evidence; software contract tests pass, but no physical mobile device run or MVP acceptance is claimed.


## Lifecycle evidence extension (2026-12-29)
[Lifecycle v2](benchmarks/offline-mvp-lifecycle-v2/README.md) augments v1 benchmark with install, import, unload and unsupported-combination evidence; paired Android/iOS readiness is a review contract, not device or release certification. Actual project device tests remain pending.

[Local-only route fixture](prototypes/local-route-integration-v1/README.md) verifies host consent/dependency/no fallback at decision level; physical MVP gates remain untested.
