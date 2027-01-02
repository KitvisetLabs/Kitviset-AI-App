# Mobile AI Super App

> **บารมีจากความสำรวมและเสรีภาพของผู้ใช้** เมื่อผู้ใช้ไม่อนุญาตให้เข้าถึงข้อมูล แอปแจ้งผลต่อการใช้งานและให้เปลี่ยนใจได้อย่างไร [ดูเกณฑ์ทบทวนและตัวอย่างการส่งต่องาน](https://github.com/KitvisetLabs/Love-Money-AI-GPTs/blob/53f7a63ba3a7b065cfa9017e0c57cc48a56bb433/research/integration/PARAMI_ALL16_RESEARCH_PRACTICE_2027-01-02.md)

## Project vision and requirements

**Status:** Concept / architecture specification — not yet implemented  
**Product direction:** Mobile-only, local-first, offline-capable, open developer ecosystem  
**Repository:** https://github.com/KitvisetLabs/Kitviset-AI-App

> This document records the agreed product direction. It is a design baseline for contributors and AI coding/research agents, not a claim that the application or its components already exist.

## 1. Executive vision

Build a mobile-only AI Super App that turns one smartphone into a platform for installing and using many independent AI applications (Mini Apps), AI models, and collaborating AI agents.

The app should feel like a collection of capable AI products—chat assistants, image creators, video tools, voice assistants, coding tools, research agents and business assistants—while performing AI inference locally on the phone.

The platform must **not call cloud AI services or cloud AI inference APIs**. Internet access is used only when the user chooses to download or update the Super App, Mini Apps, models, runtimes, or other required packages. Once all required components are installed, supported tasks must run offline on the device.

## 2. Non-negotiable product principles

1. **Mobile only:** no desktop application is in scope.
2. **Cross-mobile-platform design:** target Android, iOS and other mobile operating systems where technically and legally feasible.
3. **Local inference:** AI computation runs on the phone using its available CPU, GPU and/or NPU.
4. **No cloud AI inference:** no remote AI API fallback, hidden cloud processing, or mandatory cloud account for inference.
5. **Offline after installation:** the user can disconnect from the internet and continue using installed features, subject to each feature's local resource requirements.
6. **User control:** users choose what to install, update, run, grant permissions to, and remove.
7. **Shared local models:** multiple Mini Apps can reuse one installed model rather than storing duplicate copies.
8. **Open ecosystem:** independent developers can build and distribute Mini Apps, model adapters and agent tools through documented standards.
9. **Security by default:** downloaded packages and models are verified, permission-scoped and isolated.
10. **Honest compatibility:** the platform must show device requirements and verified compatibility rather than promising every model will run on every phone.

## 3. User-facing capabilities

### 3.1 AI communication
- Text chat and conversational assistants.
- Local conversation history and user-controlled data storage.
- Optional local speech input and spoken responses.

### 3.2 Image
- Text-to-image generation where supported by the device.
- Image editing and image-to-image workflows.
- Local image understanding and visual assistance.

### 3.3 Video
- Video generation and image-to-video workflows using models that fit the device.
- Local video editing, transformation and enhancement tools.
- Clear limits for resolution, duration, memory and processing time.

### 3.4 Voice and audio
- Speech recognition, text-to-speech and voice conversation.
- Audio generation or transformation where suitable local models exist.
- Offline voice processing after required assets are installed.

### 3.5 Coding and development
- Local coding assistants.
- Code explanation, generation, refactoring and debugging.
- Project-aware tools with explicit file permissions and user approval for sensitive actions.

### 3.6 AI Agents
Users can create and run multiple local agents, including Personal Assistant, Research, Business, Coding, Image Creator, Video Creator and Voice agents.

Agents can delegate tasks to one another, call approved local tools, and use shared local models through an Agent Manager / Orchestrator. Agent collaboration must remain on-device unless the user explicitly uses a separate non-inference network feature; cloud AI inference is outside this project's scope.

## 4. Core platform architecture

The Super App is the mobile shell, launcher, local runtime host and discovery/installation experience. Mini Apps are independent feature packages that run inside controlled platform capabilities.

### 4.1 Mobile Super App Shell
- Home screen and Mini App launcher.
- Local account/profile and preferences where needed; core inference must not depend on a cloud identity service.
- Installation, update, removal and storage management interfaces.
- Offline status and device capability indicators.

### 4.2 Mini App Store / Package Manager
- Browse, search, install, update and uninstall Mini Apps.
- Support community, developer and curated repositories.
- Resolve dependencies and model requirements.
- Offer one-click installation of a Mini App together with its required runtime, model and assets.
- Show package version, publisher, permissions, license, integrity and compatibility before installation.

### 4.3 AI Model Store and Model Source Connectors
Support multiple model sources rather than depending on a single vendor:
- Hugging Face model repositories.
- GitHub releases and repositories.
- Ollama model library where compatible artifacts are available.
- ModelScope.
- Custom repositories and developer-hosted registries.

A source connector retrieves metadata and artifacts. The platform must inspect the model's actual format, architecture, license and runtime requirements; a repository listing alone does not establish that a model is mobile-compatible or commercially usable.

### 4.4 Model Manager
- Download, verify, import, index, update and remove models.
- Track model versions, hashes, provenance, licenses and compatibility.
- Store a single shared copy when multiple Mini Apps use the same model artifact.
- Track which Mini Apps and agents depend on each model.
- When uninstalling a Mini App, do not delete a shared model still used elsewhere. If a model becomes unused, ask the user before deleting it.
- Support model storage locations and user-controlled storage cleanup.

### 4.5 Local AI Runtime and adapters
Provide a common local inference interface with platform/runtime adapters. Candidate technologies to evaluate include:
- llama.cpp for supported LLM formats such as GGUF.
- ONNX Runtime for supported ONNX models.
- LiteRT for supported mobile ML workloads.
- Core ML for iOS acceleration and model execution.
- MLC LLM for supported devices and model configurations.

These are candidates, not a commitment that every runtime supports every device or model. Safetensors is primarily a weight-storage/interchange format; it does not by itself guarantee direct mobile execution. Conversion, quantization or compilation may be required.

### 4.6 Agent Manager / Orchestrator
- Create, configure, pause, resume and remove local agents.
- Define agent identity, purpose, tools, model preferences and permissions.
- Coordinate multi-agent workflows and task delegation.
- Maintain local task state and logs.
- Apply resource limits, cancellation and user approval gates.
- Ensure agents cannot bypass the Mini App permission system or operating-system sandbox.

### 4.7 Local Resource Manager
Inspect and manage available RAM and storage, CPU/GPU/NPU capabilities, device temperature and thermal throttling signals where available, battery and power state, model memory estimates, runtime requirements, concurrent inference jobs and task queues.

Load models on demand, reuse loaded models when practical, unload idle models safely, and warn users before memory- or storage-intensive operations. Background execution and task resumption are best-effort because mobile operating systems control app lifecycle and background limits.

### 4.8 Permission and sandbox system
Mini Apps must not receive unrestricted access to device resources. Use explicit, revocable permissions for:
- Files and folders.
- Camera and microphone.
- Photos and media.
- Location, contacts or other sensitive device capabilities, if a specific Mini App genuinely needs them.
- Network access (disabled by default for inference packages; download/update access is handled by the platform).
- Inter-Mini-App communication and agent tools.

Downloaded packages must not execute arbitrary native code with unrestricted privileges.

## 5. Mini App package and developer ecosystem

Proposed package extension: **.aipack**.

A package may include a manifest, user interface, application logic, static assets and localization, declared permissions, model and runtime dependencies, version constraints and compatibility declarations, publisher identity, integrity hashes/signatures and license information.

### 5.1 Runtime approach
Evaluate a constrained runtime such as WebView plus WebAssembly and a permissioned Mini App SDK/API. Native platform adapters may provide approved device and inference capabilities.

Do not assume that downloading and executing arbitrary APK/DEX or equivalent native code is acceptable on every platform. iOS distribution and code-execution rules require a platform-specific design and review.

### 5.2 Developer SDK
Publish stable APIs for Mini App lifecycle and navigation, model discovery and requests, local inference sessions, permissioned file and media access, agent creation and orchestration, resource estimates and task scheduling, local notifications and user approval prompts, localization and accessibility.

### 5.3 Distribution and business models
Allow developers to choose supported distribution and monetization approaches, such as open-source Mini Apps, freeware, freemium, paid Mini Apps, paid model downloads, subscriptions or commercial licenses where permitted by platform rules.

Do not label all open-weight models as open source or assume commercial use is permitted. Display the exact license and restrictions supplied by the model publisher and require users/developers to comply with them.

## 6. Offline operation and data boundaries

Offline capability means that, after installation, an enabled feature can complete its AI inference without sending prompts, files, audio, images, video or model inputs to a remote AI service.

The offline installation set may include the Mini App package and assets, model weights and tokenizer files, runtime libraries and platform adapters, dependencies and configuration, required local safety resources and metadata, and license notices and provenance records.

The app should provide a visible network policy and clear status. Download/update operations require internet access; core inference must not silently fall back to a cloud service. Optional non-AI network features, if ever introduced, must be separately declared, permissioned and outside the inference path.

## 7. Security, privacy and supply-chain requirements

- Verify checksums and signatures where available.
- Record source, publisher, version and provenance.
- Inspect manifests and dependency declarations.
- Display license terms before use.
- Use least-privilege permissions and sandbox isolation.
- Keep user data and inference artifacts local by default.
- Protect local model files and conversation data according to user-selected security settings.
- Provide safe update and rollback mechanisms.
- Treat model files, prompts, agent tools and Mini App content as untrusted input.
- Maintain a vulnerability reporting process and security documentation.

## 8. Device compatibility and engineering constraints

“Support all mobile operating systems” is a portability goal, not a guarantee that every feature runs identically everywhere. Implement platform adapters and maintain a tested device/runtime compatibility matrix.

Important constraints:
- Android and iOS have different sandbox, storage, background execution, hardware acceleration and distribution rules.
- Flutter may be evaluated for shared UI, but it does not make inference runtimes automatically cross-platform.
- Model file size is not equal to inference RAM usage. Weights, KV cache, activations and runtime buffers also consume memory.
- Image and especially video generation can exceed the practical memory, battery or thermal budget of many phones.
- Quantized or smaller models may be needed for constrained devices.
- Some model architectures or operators may not be supported by a given runtime or accelerator.
- Long-running background tasks cannot be guaranteed when the OS suspends or terminates an app.

The product should adapt model choice, context length, resolution, output duration and concurrency to actual device capability.

## 9. Suggested repository structure

This project can be developed within this repository as a clearly separated workstream:

- docs/mobile-ai-super-app/ — product and architecture specifications.
- apps/mobile-shell/ — mobile Super App shell.
- core/miniapp-runtime/ — sandboxed Mini App runtime.
- core/package-manager/ — package installation and lifecycle.
- core/model-manager/ — shared local model lifecycle.
- core/model-source-connectors/ — model source integrations.
- core/inference-runtime/ — local inference abstraction.
- core/agent-orchestrator/ — local multi-agent coordination.
- core/resource-manager/ — device-aware scheduling.
- core/permissions/ — permission enforcement.
- core/local-storage/ — local data and artifact storage.
- platform/android/ and platform/ios/ — native platform adapters.
- specs/ — package, model, agent and SDK standards.
- examples/ and tests/ — reference apps and validation.

This is a proposed target layout. Directories should be created as implementation begins, not represented as completed components prematurely.

## 10. Development roadmap

### Phase 0 — Specification and feasibility
- Freeze product principles and non-goals.
- Define Mini App, model and agent manifests.
- Research Android and iOS distribution/runtime constraints.
- Establish device capability tiers and benchmark methodology.
- Select an initial supported model family and runtime.

### Phase 1 — Local inference proof of concept
- Build a minimal mobile shell.
- Download/import one compatible model.
- Run text inference fully offline.
- Verify network isolation during inference.
- Measure RAM, storage, latency, battery and thermal behavior.

### Phase 2 — Model Manager
- Add model sources, integrity verification and license metadata.
- Add shared model storage and dependency tracking.
- Add safe model lifecycle and storage management.

### Phase 3 — Mini App platform
- Define and validate .aipack manifests.
- Implement a sandboxed Mini App runtime and SDK.
- Add install/update/uninstall and permission prompts.
- Publish a sample chat Mini App.

### Phase 4 — Agents and multimodal features
- Implement local Agent Manager and orchestration.
- Add voice, image and coding Mini Apps.
- Evaluate video workflows on supported device tiers.
- Add resource-aware task queues and recovery.

### Phase 5 — Open ecosystem
- Publish developer documentation and examples.
- Add community registries and signing/publishing workflows.
- Add compatibility reports, benchmarks and security review.
- Expand platform adapters as feasible.

## 11. Acceptance criteria

A milestone is not complete merely because its UI exists. Demonstrate and test:
1. A model can be installed and verified from a declared source.
2. An installed AI Mini App completes inference with the phone disconnected from the internet.
3. Network inspection confirms no remote AI inference request is made.
4. Multiple Mini Apps can share one model installation.
5. Removing one Mini App does not delete a model still used by another.
6. Permissions are explicit, revocable and enforced.
7. Unsupported model/device combinations fail with a clear explanation rather than silently using cloud inference.
8. Resource use, latency and thermal behavior are measured on named test devices.
9. Agent-to-agent workflows execute locally and respect permissions and resource limits.
10. Each release documents tested operating systems, devices, model formats and known limitations.

## 12. Non-goals and open research questions

Out of scope:
- Desktop application development.
- Cloud AI inference or remote AI API fallback.
- A claim that every open model can run on every smartphone.
- Unrestricted execution of arbitrary downloaded native applications.

Research questions for contributors:
- Which cross-platform UI and package-runtime combination best satisfies Android and iOS rules?
- Which runtime adapters should be implemented first?
- What manifest schema best describes models, licenses, hardware needs and dependencies?
- How should Mini App signing, repository trust and reproducible builds work?
- What device tiers and benchmark suite should define supported workloads?
- How should local agent memory, permissions and recovery be represented?

## 13. Contribution guidance for AI agents and human developers

Before implementing a feature:
1. Read this specification and the relevant architecture documents.
2. Preserve the mobile-only, local-inference and no-cloud-AI requirements.
3. Do not claim a feature is implemented until code and tests demonstrate it.
4. Document assumptions, platform limitations and license implications.
5. Prefer small, independently testable components and interoperable interfaces.
6. Update this project overview and roadmap when requirements or implementation status change.

---

**Current status:** Requirements captured; implementation, runtime selection and platform feasibility work remain to be done.


## Research increment — 2026-12-29
- [Offline MVP source review and benchmark contract](benchmarks/offline-mvp-v1/README.md) — pinned open-source candidate evidence and actual contract-validation tests. Mobile implementation/device testing still pending.


## Research scope correction — 2026-12-29
This is the separate mobile-platform workstream, not a replacement for the original Python Quant Trading + AI/LLM Live Research. See [repository scope and independent next tasks](../RESEARCH_SCOPE_AUDIT_2026-12-29.md). Current evidence remains Phase 0 documentation/contract tests, not implementation or actual device pass.


## Lifecycle evidence increment — 2026-12-29
- [MVP lifecycle v2 and candidate adapter sources](benchmarks/offline-mvp-lifecycle-v2/README.md) — actual 4 valid record + 2 valid pair / 11 negative software controls, explicit install/import/unload/unsupported-device gates; still zero physical runs. ONNX Runtime and MLC LLM documentation reviewed, no runtime ranking.

## Model Manager interface spike — 2026-12-29
[ADR 0004 lifecycle reference](prototypes/model-manager-lifecycle-v1/README.md): 8 positive, 7 rejected negative host-side SQLite checks, zero real model or devices. P0 physical feasibility remains prior.

[Mini App permission decision reference](prototypes/mini-app-policy-v1/README.md): 3 positive, 13 denied synthetic requests; no real sandbox/network/mobile execution.

[Abhidhamma-informed methods](../ABHIDHAMMA_RESEARCH_BRIDGE.md) applied to every mobile workstream with [executed snapshot dependency audit](prototypes/evidence-dependency-v1/README.md). Separate technical evidence and philosophical analogy; all 9 physical MVP tests remain open.

[Streamed model import integrity fixture](prototypes/model-stream-integrity-v1/README.md): 3 valid and 7 rejected synthetic input streams, no real model/device/persistent file.

[Local-only route integration fixture](prototypes/local-route-integration-v1/README.md) combines broker, shared model and digest integrity with sentinel adapter; 2 accepted and 7 denied, zero actual inference/network/device evidence.

[Model Manager rollback fixture](prototypes/model-manager-rollback-v1/README.md): 3 database failure injections and 3 retry checks, in-memory host only.

[Signed Mini App inspection reference](prototypes/signed-mini-app-inspection-v1/README.md): 2 accepted and 11 rejected local signature/manifest checks; no package execution or mobile test.

[Signed review trust fixture](prototypes/signed-review-trust-v1/README.md) 4 valid and 10 rejected controls; no actual trust service, package install or device.

[Signed revision fresh-consent local integration](prototypes/signed-revision-local-consent-v1/README.md): 4 fixture calls/9 denied; no inherited consent, no actual mobile or inference.

[Consent rollback regression](prototypes/signed-revision-local-consent-v1/APPROVAL_REGRESSION.md): actual prior denied dependency leak corrected; exact before/after four failure controls + two positive retries; no mobile evidence.

[Upgrade failure regression](prototypes/signed-revision-local-consent-v1/UPGRADE_REGRESSION.md): actual prior state-loss defect fixed for synchronous host fixture, 4 negative/2 positive controls; no durable or device proof.

[Fail-closed revocation cleanup](prototypes/signed-revision-local-consent-v1/REVOCATION_REGRESSION.md): 4 negative/2 cleanup retry controls; pending cleanup host fixture only.

[Serialized revocation journal restore fixture](prototypes/revocation-journal-restore-v1/README.md): 3 positive/4 negative controls, in-memory SQLite serialized restore only, no process/filesystem/mobile restart.

[Checkpoint replay and anchor fixture](prototypes/revocation-checkpoint-anchor-v1/README.md): actual stale restore counterexample, 2 latest restores/5 denied cases, no secure durable anchor or device.

[Anchor content monotonicity regression](prototypes/revocation-checkpoint-anchor-v1/CONTENT_REGRESSION.md) reproduced higher epoch stale authorization; corrected 3 negative/2 positive controls, not real secure storage.

[Anchor identity continuity regression](prototypes/revocation-checkpoint-anchor-v1/IDENTITY_REGRESSION.md) 3 denies/2 positives on actual rebind counterexample; fixture policy, not production auth.

[Local session lifecycle fixture](prototypes/local-session-lifecycle-v1/README.md): 4 positive/7 rejected, load, bounded fragments, cancel/revoke, unload/delete; no real inference or devices.

[Mid-call lifecycle regression](prototypes/local-session-lifecycle-v1/MIDCALL_REGRESSION.md) actual two prior defects corrected, 6 negatives/2 positives, no real model/device/thread safety.

[Signed route and local session composition](prototypes/signed-local-session-integration-v1/README.md) 2 accepted/6 denied, actual prior guard modules and mock session; no real app/model/device.

[Digest-only route guard](prototypes/signed-local-session-integration-v1/DIGEST_GUARD_REGRESSION.md) two accepted/two corruption denies, guard direct fixture measured duplicate hash removed; no actual mobile resource result.

[Cooperative worker cancellation fixture](prototypes/cooperative-worker-session-v1/README.md) reproduced concurrent old Session close fault; 2 positive/3 negative deterministic thread controls, no native stop/device proof.

[Worker cleanup boundary](prototypes/cooperative-worker-session-v1/CLEANUP_REGRESSION.md): cancellation/revocation during close, injected fault prevents history; 1 positive and 4 negatives.

[Owner-thread authorization rendezvous](prototypes/owner-thread-route-gate-v1/README.md): actual cross-thread SQLite rejection, 1 positive/3 negative bounded queue controls, host only.

[Owner reply epoch regression](prototypes/owner-thread-route-gate-v1/EPOCH_REGRESSION.md) reproduced stale reply after revoke, explicit epoch fence 2 negative/1 positive; actual atomic dispatch not proven.

[Owner mutation epoch coordinator](prototypes/owner-mutation-epoch-v1/README.md) actual delayed reply counterexample and 4 mutator invalidation negatives; fixture only, not enforced single production boundary.

[Owner history commit fixture](prototypes/owner-history-commit-v1/README.md): actual check-then-append stale race pattern, 1 accepted/3 denied owner commit, no durable storage.

[Worker-owner history composition](prototypes/owner-worker-history-v1/README.md): actual worker race reproduced; one accepted and three denied commits, 29 host tests passed.

[Owner SQLite history receipt transaction](prototypes/owner-history-transaction-v1/README.md): actual in-memory transaction 4 positives/5 negative, all 30 host scripts passed.

[Owner transaction queue acknowledgement](prototypes/owner-transaction-queue-v1/README.md): actual bounded owner queue, 11 cases; lost reply vs unserviced timeout distinguished, 31 host scripts passed.

[Worker + owner transaction composition](prototypes/worker-owner-transaction-v1/README.md) actual seven-case composed host fixture, all 32 host tests passed.

[Scoped owner receipt status](prototypes/scoped-history-receipt-v1/README.md) actual rebind misuse and 15 scoped receipt status scenarios; all33 host scripts passed.

[Scoped receipt owner rendezvous](prototypes/scoped-receipt-rendezvous-v1/README.md) actual nine scoped status controls; all 34 host scripts passed.

[Qwen3 P0 candidate](benchmarks/offline-mvp-v1/QWEN3_P0_CANDIDATE_2026-12-29.md): publisher metadata and four synthetic Thai prompts, no physical run.

[Separate offline and connected network challenge](benchmarks/offline-mvp-v1/NETWORK_CHALLENGE_2026-12-29.md): actual synthetic host contract: eight failed conditions/five invalid, all36 host scripts passed, no device/capture.

[Thai P0 smoke manual review](benchmarks/offline-mvp-v1/THAI_SMOKE_REVIEW_2026-12-29.md) actual ten-criterion host contract, 2 synthetic failed cases/9 invalid, all37 host scripts passed; no model outputs.

[Bounded host file import](prototypes/model-file-import-v1/README.md) actual synthetic 2,097,159-byte file, 64KiB source read requests and ten adverse controls; all38 host tests passed; no actual device/model memory.

[File-backed model catalog](prototypes/model-file-catalog-v1/README.md) actual host nine file catalog controls, orphan re-open/reconcile and corruption denies; all39 host scripts passed, no native/model.

[File descriptor/path mutation control](prototypes/model-file-descriptor-v1/README.md) actual seven host descriptor controls; transient mutation defeats pre/post hash, all40 host scripts passed; no native/device.

[Linux sealed snapshot](prototypes/model-sealed-snapshot-v1/README.md) actual Linux host seals, 11 controls and all41 host scripts; volatile RAM-backed not device choice.

[Volatile snapshot memory admission](prototypes/model-snapshot-budget-v1/README.md) actual nine host budget controls; Qwen candidate blocked unknown, all42 host scripts passed.

[Disk-backed fs-verity capability](prototypes/model-disk-verity-v1/README.md) actual Linux host ext4 enable ENOTSUP, disk candidate blocked; all43 host scripts pass, no native/mobile choice.

[Read-only file/mapping counterexample](prototypes/model-readonly-mapping-v1/README.md) actual shared/private mappings read tampered bytes after owner chmod, all44 host scripts passed; no native/device.

[Android backup/transfer policy fixture](prototypes/android-local-backup-policy-v1/README.md) actual static backup policy nine negative controls, all45 host scripts; no Android build/device proof.

[Scoped history DB/WAL deletion remanence](prototypes/history-wal-deletion-v1/README.md) actual SQLite named-file markers survive logical delete, ON+checkpoint clears scanned markers only; all46 host scripts passed.

[WAL live reader deletion control](prototypes/history-live-reader-v1/README.md) actual old-reader snapshot/busy checkpoint, all47 host scripts passed; no native erasure proof.

[Scoped deletion restore tombstone](prototypes/history-deletion-restore-v1/README.md) actual stale snapshot resurrected deletion, eleven volatile guard controls; all48 host scripts passed; no secure durable/native proof.

[Persistent deletion anchor](prototypes/history-persistent-anchor-v1/README.md) actual normal restart guards, simultaneous rollback resurrects receipt; all49 host scripts passed; no secure/native proof.

[Authenticated deletion journal freshness](prototypes/history-authenticated-anchor-v1/README.md) actual ten authentication/freshness controls, old head+old journal accepts despite MAC; all50 host scripts passed, no native proof.

[Journal/head ordering](prototypes/history-anchor-ordering-v1/README.md) actual six host states/three recovery controls all51 scripts; [strict journal shape](prototypes/history-journal-shape-v1/README.md) actual 12 host criteria including authenticated Boolean seq rejection, all52 scripts. No native secure freshness or physical device proof.

[Explicit uncertain-history reset](prototypes/history-reset-epoch-v1/README.md) actual eight synthetic owner/epoch controls all53 scripts; [local accepted-task resource gate](prototypes/local-accepted-task-budget-v1/README.md) actual eight controls all54 scripts, reciprocal UQPU output arithmetic, no cloud fallback or native proof.

[Task and probe binding](prototypes/local-task-evidence-binding-v1/README.md) actual ten cases all55 host scripts; [local streamed output](prototypes/local-output-stream-v1/README.md) actual nine cases, all56 scripts, reciprocal UQPU output evidence; no actual native/model/peak or production consent proof.

[Actual host local sink](prototypes/local-output-sink-v1/README.md) nine subprocess resource observations all57; [no-replace publication](prototypes/local-output-publication-v1/README.md) five controls all58 scripts. Post-link fsync uncertainty remains open; no crash/native permission or model proof.

[Post-link sync uncertainty](prototypes/local-output-sync-uncertainty-v1/README.md) actual three states all59 scripts, visible but unconfirmed; [scope-bound local reconciliation](prototypes/local-output-reconciliation-v1/README.md) actual eight cases all60 scripts. Research owner: Kanutsanan Pongpanna. No native owner or power-loss proof.

[Local path identity](prototypes/local-output-path-identity-v1/README.md) actual six interposition cases all61 scripts; [bounded consumer-private bytes](prototypes/local-consumed-bytes-v1/README.md) actual nine cases all62 scripts, no native capacity/permission proof. Research owner: Kanutsanan Pongpanna.

[Indexed chunk commitment](prototypes/local-indexed-chunks-v1/README.md) actual13 cases all63 scripts; [private indexed staging](prototypes/local-indexed-chunk-staging-v1/README.md) actual10 cases all64 scripts, late failures not accepted. Research owner: Kanutsanan Pongpanna. Native P0/permission/capacity still unknown.

[Independent manifest provenance](prototypes/local-manifest-provenance-v1/README.md) actual12 cases all65 scripts, co-rollback adverse; [scoped checkpoint resume](prototypes/local-scoped-checkpoint-resume-v1/README.md) actual13 host cases all66 scripts; preserved prefix, late revoke denies. Research owner: Kanutsanan Pongpanna. No native/actual authority or power-loss proof.

[Resumed publication sync](prototypes/local-resume-publication-sync-v1/README.md) actual four states and scoped reconcile all67 scripts; [checkpoint freshness](prototypes/local-checkpoint-freshness-v1/README.md) actual eight cases all68 scripts, co-rollback adverse. Research owner: Kanutsanan Pongpanna. No actual secure head/owner/device or crash proof.

[Separate SQLite checkpoint anchor](prototypes/local-checkpoint-anchor-v1/README.md) actual rollback adverse all69 scripts; [Fail-closed fresh attempt](prototypes/local-checkpoint-fresh-attempt-v1/README.md) actual10 cases all70 scripts, preserved old prefix. Research owner: Kanutsanan Pongpanna. No real deletion/owner/native secure head.

[One-use challenge](prototypes/local-one-use-challenge-v1/README.md) actual8 cases all71 scripts, ledger rollback replay adverse; [sealed anchor capability](prototypes/local-sealed-anchor-capability-v1/README.md) actual4 head cases and six kernel mutation denials, all72 scripts. Research owner: Kanutsanan Pongpanna. No actual protected selector/native proof.

[Local selector IPC](prototypes/local-selector-ipc-v1/README.md) actual8 controls all73 scripts; [corrected selector restart](prototypes/local-selector-restart-v1/README.md) actual6 controls all74 scripts, live revoke versus persisted state counterexample. Research owner: Kanutsanan Pongpanna. No native owner/secure current selector.

[Persistent selector ledger](prototypes/local-persistent-selector-v1/README.md) actual6 cases all75; [Independent final permit ledger](prototypes/local-independent-permit-ledger-v1/README.md) actual7 cases all76, selector-only rollback denied but full co-rollback adverse. Research owner: Kanutsanan Pongpanna. No native owner/protected state.

[Protected capability fail-closed](prototypes/local-protected-capability-gate-v1/README.md) actual11 cases all77; [Read-only receipt evidence](prototypes/local-readonly-receipt-v1/README.md) actual7 cases all78, stale+old pin review-only not authority. Research owner: Kanutsanan Pongpanna. No native secured current state or owner authorization.

[Bounded GGUF tensor preflight](prototypes/gguf-bounded-preflight-v1/README.md) actual13 controls all79 host scripts; [bounded GGUF metadata array scan](prototypes/gguf-metadata-array-scan-v1/README.md) actual10 controls all80 scripts. Research owner: Kanutsanan Pongpanna. Restricted synthetic parser, no actual weights, model/phone inference or independent quant scope evidence.

[File-backed GGUF corrected preflight](prototypes/gguf-file-backed-preflight-v1/README.md) actual3 cases all82; [extent identity](prototypes/gguf-file-extent-identity-v1/README.md) actual3 cases all83; [sparse copy budget](prototypes/gguf-sparse-copy-budget-v1/README.md) actual verified copy and quota all84. Research owner: Kanutsanan Pongpanna. Synthetic host only, no Qwen weights/native model or quant scope.

[Retained install quota](prototypes/gguf-install-retained-quota-v1/README.md) actual5 cases all85; [Install inode accounting](prototypes/gguf-install-inode-accounting-v1/README.md) actual alias/copy allocation all86 scripts. Research owner: Kanutsanan Pongpanna. Host storage accounting only, no native phone/model or quant evidence.

[Same-partition retained quota](prototypes/gguf-same-partition-quota-v1/README.md) actual5 cases all87; [Aggregate staging quota](prototypes/gguf-aggregate-staging-quota-v1/README.md) actual4 cases all88, two-stage aggregate accounting no publication. Research owner: Kanutsanan Pongpanna. No native/actual model or quant evidence.

## 22:10 TH
Research owner: Kanutsanan Pongpanna. [Partial staging cleanup](prototypes/gguf-staging-partial-failure-v1/README.md) actual52549367859; [Atomic staging reservation](prototypes/gguf-atomic-staging-reservation-v1/README.md) actual52549613415. Observed actual52549613415, all90 host scripts: two workers with retained100, per-item60, aggregate160 get exactly one60 reservation; aggregate220 permits both120; per-item50 or unknown aggregate deny both. Duplicate lease rejected, release then retry works; separate stale checks both pass despite total220 >160. Actual SQLite host serialization, not physical native capacity or protected freshness. Next exercise release only after real file cleanup and preserve unknown native budget, no model bytes or quant authorization.

- 22:20 TH Research owner: Kanutsanan Pongpanna. [Cleanup release](prototypes/gguf-staging-release-guard-v1/README.md), [Reconciliation](prototypes/gguf-cleanup-reconcile-v1/README.md); Observed actual52551574630 four controls all92 host scripts: recorded intent+absent path+directory sync releases and allows retry; present/replaced/no-intent absent remain blocked, replay rejected. Ordinary local ledger and isolated fixture, no secure claim or native capacity. Next test explicit cleanup ambiguity and concurrent pathname recreation; maintain independent physical device and quant scope gates.

- 22:30 TH Research owner: Kanutsanan Pongpanna. [Actual new control](prototypes/gguf-cleanup-recreation-v1/README.md). Observed actual52553642341 three cross-process controls all93 host scripts: cooperative subprocess blocked by advisory lock; outsider with parent lock and unguarded outsider both recreate stage after initial absence. Final recheck detects recreation and rejects release candidate. This isolated test does not atomically release lease or establish protected namespace; subsequent race and unauthorized writer remain blockers. Next use explicit cooperating ownership protocol and test post-recheck recreation without assuming protection. No native capacity/model/quant.

- 22:40 TH Research owner: Kanutsanan Pongpanna. [Post-check recreation](prototypes/gguf-post-check-recreation-v1/README.md), [Directory descriptor](prototypes/gguf-private-dirfd-cleanup-v1/README.md); Observed actual52555469054 two modes all95 host scripts: original dirfd cleans owned child in both, renamed directory path differs from original inode, unowned replacement preserved, release candidate denied. Normal control permits candidate only. Subsequent hostile mutation/authorization still unknown; next separate descriptor child identity from protected parent namespace, preserve uncertainty. No native/model/quant.

- 22:50 TH Research owner: Kanutsanan Pongpanna. [Child lease identity](prototypes/gguf-dirfd-child-lease-v1/README.md), [Check/unlink race](prototypes/gguf-child-check-unlink-race-v1/README.md); Observed actual52557135348 two controls all97 host scripts. Even valid initial child inode match fails when subprocess swaps before unlink. Unsafe comparator removes synthetic unowned replacement, original remains and actual SQLite lease released/next admitted; fail-closed keeps both and lease, next denied. Subsequent research must establish independently authorized private namespace or refuse destructive cleanup; no path race-free guarantee or native capacity/model/quant.

- 23:00 TH Research owner: Kanutsanan Pongpanna. [Private namespace](prototypes/gguf-private-namespace-capability-v1/README.md), [Anonymous descriptor lifetime](prototypes/gguf-anonymous-fd-lifetime-v1/README.md); Observed actual52559431198 two controls all99 host scripts: duplicate remains readable after first close; unsafe actual release admits next while duplicate still alive. Controlled known-descriptor branch blocks another until both known handles close, then releases/retries. Does not prove absence of unknown handles or native capacity. Next actual descriptor inheritance/pass-fd cross-process and conservative ownership accounting; no model/quant.

- 23:10 TH Research owner: Kanutsanan Pongpanna. [Inherited descriptor](prototypes/gguf-inherited-fd-lease-v1/README.md), [Descendant descriptor](prototypes/gguf-descendant-fd-lifetime-v1/README.md); Observed actual52560836954 two modes all101 host scripts: direct child exited yet descendant reads9216B. Unsafe direct-exit release admits another before descendant closes; cooperative known-descendant close marker controls release. Marker not authority or unknown reference proof; no native capacity. Next fail-closed unknown descendant/reference capability and actual independent OS evidence only if authorized, no model/quant.

- 23:20 TH Research owner: Kanutsanan Pongpanna. [Queued descriptor](prototypes/gguf-queued-fd-lease-v1/README.md), [Mapped descriptor](prototypes/gguf-mapped-fd-lease-v1/README.md); Observed actual52562733183 two modes all103 host scripts. Actual mmap read13312B after original descriptor closed; unsafe release while mapped admits next, conservative known map holds through close. Python mmap may itself retain internal reference, cannot infer kernel-only lifetime or unknown reference absence. Next conservative inventory and explicit fail-closed unknown references; no native capacity/model/quant.

- 23:30 TH Research owner: Kanutsanan Pongpanna. [Actual new control](prototypes/gguf-receiver-fd-lease-v1/README.md). Observed actual52564768775 two modes all104 host scripts: sender file and socket closed, separate receiver still reads18432B. Unsafe sender-close lease release admits next while receiver live; known receiver close comparator holds then releases. Unknown reference absence not proven, close marker cooperative. Next receiver onward transfer or explicit unknown conservative accounting; no native capacity/model/quant.

- 23:40 TH Research owner: Kanutsanan Pongpanna. [Actual new control](prototypes/gguf-terminal-reference-gate-v1/README.md). Observed actual52566260811 three modes all105 host scripts: same complete terminal digest while mmap readable and queued fd later reads18432B after map close. Unsafe terminal-only releases before refs close; tracked fixture holds through both observed closes; unknown-reference scope retains even after all known refs close. Cooperative marker not authority or native capacity. Next actual inventory/unknown release gate, no model/quant.

- 23:50 TH Research owner: Kanutsanan Pongpanna. [Terminal generation](prototypes/gguf-terminal-generation-gate-v1/README.md), [Reference idempotence](prototypes/gguf-reference-idempotence-v1/README.md); Observed actual52568458272 two modes all107 host scripts: repeated map close receipt drops unsafe scalar counter to0 although duplicate reads19456B; unique reference row accepts once, remaining1 until own close. This is release candidate only, not actual release/authority. Next combine epoch+unique reference identities with unknown scope and protected evidence, no native model or quant.

- 2026-12-30 00:00 ICT Research owner: Kanutsanan Pongpanna. [Actual new control](prototypes/gguf-generation-reference-closure-v1/README.md). Observed actual52569928408 four cases all108 host scripts: both map→dup and dup→map closure order read17408B, composite generation/reference stale/wrong/duplicate rejected, generation3 rows untouched. Known refs closed permits release candidate only unknown=false; unknown=true blocks both orders. No actual release or native capacity/model/quant. Next compare concurrent close and generation changes under explicit transaction.

- 2026-12-30 00:10 ICT Research owner: Kanutsanan Pongpanna. [Terminal order](prototypes/gguf-terminal-closure-order-v1/README.md), [Concurrent closure](prototypes/gguf-concurrent-terminal-closure-v1/README.md); Initial concurrent source run52571924892 failed before experiment because runner concurrent.py shadows standard concurrent.futures. Correction preserved three workers/gates using explicit threads+queue. Observed actual52572236087 two controls all110 host scripts, three synchronized terminal/map/dup workers independent SQLite, duplicate/stale deny, actual20480B read, known ready and unknown blocked; new generation unready. No actual release or unknown absence/native proof. Next atomic release transaction with exact generation+unique refs and final permission.

- 2026-12-30 00:20 ICT Research owner: Kanutsanan Pongpanna. [Atomic release register](prototypes/gguf-atomic-release-register-v1/README.md), [Release permission](prototypes/gguf-release-permission-transaction-v1/README.md); Observed actual52574041764 six scenarios all112 host scripts: only good current permission consumes token and marks released; revoked/wrong-token/unknown/live/stale deny with unconsumed token. Repeated same action denied, no production owner authorization or physical completeness. Next concurrent separate revoke/commit transaction with actual evidence and conservative unknown, no native/quant.

- 2026-12-30 00:30 ICT Research owner: Kanutsanan Pongpanna. [Actual release receipt recovery](prototypes/gguf-release-receipt-recovery-v1/README.md). Observed actual52575889219 two process-exit controls all113 host scripts: subprocess exits17 with no ack in both. Before commit reopened ledger release/token/receipt all absent (rolled back); after commit all visible despite lost ack. Actual isolated process exit not power loss or owner authorization. Next independently validate idempotent retry against committed receipt and stale generation, preserve no native/model/quant.

- 2026-12-30 00:40 ICT Research owner: Kanutsanan Pongpanna. [Retry reconciliation](prototypes/gguf-release-retry-reconcile-v1/README.md), [Retry after rollback](prototypes/gguf-release-retry-after-rollback-v1/README.md); Observed actual52577544096 four modes all115 host scripts: precommit exit17 rollback, current permission exact retry new then existing one receipt; revoked-after-exit/wrong/stale blocked twice zero receipts. No actual owner auth/power loss/native. Next test transaction reconciliation under concurrent retry or explicit latest permission state.

- 2026-12-30 00:50 ICT Research owner: Kanutsanan Pongpanna. [Concurrent retry](prototypes/gguf-concurrent-release-retry-v1/README.md), [Revoke retry order](prototypes/gguf-revoke-retry-order-v1/README.md); Observed actual52579413579 two controlled orders all117 host scripts: retry-first new, revoke already-consumed, subsequent existing; revoke-first revoked, retry blocked, subsequent blocked. Actual independent SQLite transactions, no retroactive claim or production permission. Next independent stale confirmation or generation transition without scope inference.

- 2026-12-30 01:00 ICT Research owner: Kanutsanan Pongpanna. [Receipt content binding](prototypes/gguf-release-receipt-content-binding-v1/README.md). Observed actual52581250490 five controls all118 host scripts: exact generation/nonce/request/body/pin recover existing; altered body, rebound request, wrong pin, stale all deny. No new release. Synthetic expected receipt digest9e3827f9d57ffac1d7790d9bfcbdd75b53a943f2187958f4d4f17faadf86e982 not external authority. Next pin from previous actual archive and verify independent request scope; no native/model/quant.

- 2026-12-30 01:10 ICT Research owner: Kanutsanan Pongpanna. [Receipt archive pin](prototypes/gguf-receipt-archive-pin-v1/README.md), [Historical receipt scope](prototypes/gguf-historical-receipt-scope-v1/README.md); Observed actual52582956150 two cases all120 host scripts: historical generation2 exact receipt remains reviewable when selector current2 or3; current candidate true only current2, current3 false and new receipt unconfirmed. No new release or protected selector. Next independent current selector evidence and conservative unknown eligibility, no native/quant.

- 2026-12-30 01:20 ICT Research owner: Kanutsanan Pongpanna. [Historical selector rollback](prototypes/gguf-historical-selector-rollback-v1/README.md), [Compressed transport quota](prototypes/gguf-compressed-transport-quota-v1/README.md); Observed actual52584832072 four synthetic GGUF controls all122 host scripts. Retained old524720B + compressed1199B + expanded1049008B =1574927B logical; exact creates expanded stage, short/unknown zero stage, extra trailing byte compressed1200B denied before creating stage. Full decoded Python bytes retained transiently; no actual Qwen/native capacity or publication. Next bounded expansion directly to isolated stage and verify old/source preserved; quant scope remains unknown.

- 2026-12-30 01:30 ICT Research owner: Kanutsanan Pongpanna. [Bounded transport stage](prototypes/gguf-bounded-transport-stage-v1/README.md). Observed actual52586688116 six controls all123 host scripts: retained old+compressed525919B, expanded1049008B, required1574927B. Exact stage writes1049008B, largest expanded chunk65536B. Short/unknown zero writes. Trailing temporary1006472B then cleanup; wrong digest full then cleanup; collision zero writes preserves unowned. Original source/old digests unchanged. No publication, actual Qwen or native capacity. Next verify staged close/durability and exact consumed-byte scope before any install.

- 2026-12-30 01:40 ICT Research owner: Kanutsanan Pongpanna. [Staged consumed digest](prototypes/gguf-staged-consumed-digest-v1/README.md), [Staged preflight identity](prototypes/gguf-staged-preflight-identity-v1/README.md); Observed actual52588347328 two controls all125 host scripts: restricted preflight header268B, two tensors160B, full1049008B digest matches on same descriptor in both; replaced path identity differs and candidate denied, normal candidate true only. No protected namespace, actual loader or publication. Next verify consumed descriptor/receipt and independent path authority, no actual model/quant.

- 2026-12-30 01:50 ICT Research owner: Kanutsanan Pongpanna. [Transient preflight](prototypes/gguf-transient-preflight-binding-v1/README.md), [Sealed preflight](prototypes/gguf-sealed-preflight-snapshot-v1/README.md); Observed actual52590184126 one supported host case all127 scripts: sealed mask15 exact464B synthetic, restricted preflight header268B/tensor payload160B, full digest matches; write/truncate reject. No protected selector or real model/native. Next capability and exact snapshot scope receipt; preserve unknown.
