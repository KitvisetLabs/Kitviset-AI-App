# Mobile AI Super App — Development Plan
## Execution roadmap, work breakdown and release gates

**Repository:** KitvisetLabs/Kitviset-AI-App  
**Project specification:** [Mobile AI Super App requirements](./README.md)  
**Status:** Planning baseline — no application implementation is claimed  
**Planning principle:** Prove local inference and platform feasibility before building the full Super App ecosystem.

## 1. Product objective

Deliver a mobile application platform where users can install multiple AI Mini Apps, local AI models and local AI agents, then use supported AI features directly on their phones.

Defining constraints:
- Mobile operating systems only; no desktop app.
- Local AI inference on the device using CPU, GPU and/or NPU.
- No cloud AI inference, remote AI API fallback or hidden prompt/file upload.
- Internet is used for user-authorized downloads, updates and package discovery. Installed capabilities must work offline.
- Shared model storage so compatible Mini Apps can reuse the same model.
- A permissioned Mini App environment and local multi-agent orchestration.
- Cross-platform architecture, with actual support declared only after testing on each OS/device class.

## 2. Delivery strategy

Build the product in vertical slices. Each slice must deliver a working, testable capability rather than only screens or placeholder interfaces.

Investigate Android and iOS feasibility during the first phase. Use an Android device as an initial hands-on inference target if available, while keeping interfaces platform-neutral and running an iOS build/runtime spike early. Do not postpone iOS feasibility until the product is already coupled to Android-only APIs.

### Release sequence
1. Feasibility and architecture.
2. Local inference MVP: one mobile app, one supported text model, offline chat, measurable performance.
3. Model Manager: download, verify, store, load, share and safely remove models.
4. Mini App platform: package format, sandbox, SDK and install lifecycle.
5. Local Agent system: agent profiles, tools, task queue and multi-agent workflows.
6. Multimodal Mini Apps: voice, image, coding and then video according to device feasibility.
7. Developer ecosystem: registries, publishing, signing, documentation and compatibility reports.
8. Production hardening: privacy/security review, accessibility, localization, reliability and store distribution.

## 3. Phase 0 — Product and technical feasibility

**Goal:** eliminate architectural assumptions that could make the project impossible or force a costly rewrite.

### Work items
- Confirm Android and iOS minimum OS versions and target device tiers.
- Build a feature/platform capability matrix for file access, model storage, background work, hardware acceleration, app sandboxing and package distribution.
- Prototype shared UI technology options (for example Flutter) without assuming it solves inference portability.
- Compare local inference options: llama.cpp, ONNX Runtime, LiteRT, Core ML and MLC LLM.
- Select one small, permissively licensed text model for a proof of concept; record exact model license and source.
- Verify model conversion/quantization requirements and tokenizer handling.
- Define the threat model: malicious Mini Apps, compromised model repositories, unsafe tool calls, prompt injection and local data exposure.
- Define network policy: inference process must not make network requests.
- Define performance test methodology and a device inventory.
- Draft initial package/model/agent manifest schemas.

### Deliverables
- Architecture decision records (ADRs).
- Android/iOS capability matrix.
- Runtime comparison and selected MVP runtime recommendation.
- Model selection record with license, size, format and hardware requirements.
- Security threat model and test plan.
- Initial wireframes and navigation map.

### Exit gate
Do not begin full product implementation until the team can demonstrate a viable local text-inference path on at least one target device and has a credible iOS path documented. Record unresolved platform restrictions as explicit risks.

## 4. Phase 1 — Local inference proof of concept

**Goal:** prove the core promise before building the marketplace.

### Work items
- Create a minimal mobile shell with a chat screen and settings.
- Integrate one selected local runtime through a narrow inference interface.
- Import or download one approved model.
- Run prompt → token generation → response entirely on-device.
- Add model load/unload and cancellation.
- Persist chat locally with a clear delete-history action.
- Add a network-isolation test that confirms inference does not contact remote AI services.
- Measure cold start, time to first token, tokens/second, peak RAM, storage, battery impact and thermal behavior.
- Run the same interface-level tests on Android and iOS; document runtime-specific differences.

### Deliverables
- Installable internal proof-of-concept builds.
- Reproducible build instructions.
- One offline text-chat demonstration.
- Device benchmark report and known-limitations list.
- Automated smoke tests for model load, inference, cancellation and offline behavior.

### Exit gate
A tester can install the build and model, disconnect the phone from the internet, and complete a text conversation. Network inspection shows no cloud AI inference calls. Performance and limitations are documented on named devices.

## 5. Phase 2 — Model Manager and model source connectors

**Goal:** make models first-class, reusable local resources.

### Work items
- Define a versioned model manifest: publisher, source URI, artifact hashes, format, architecture, tokenizer, quantization, license, dependencies, runtime compatibility, hardware requirements and safety metadata.
- Implement source connectors incrementally: Hugging Face first, then GitHub releases, ModelScope, Ollama-compatible artifacts and custom registries as justified.
- Implement download resume, storage checks, integrity verification and safe extraction.
- Keep model metadata separate from model binary storage.
- Implement model install/import, update, pin-version, inspect, unload and remove.
- Track dependencies from Mini Apps and agents.
- Ensure shared model artifacts are stored once where possible.
- Prevent deletion while referenced; ask before deleting unused models.
- Show estimated storage and device compatibility before installation.

### Deliverables
- Model Manager UI and service layer.
- Versioned model manifest specification.
- First source connector and test fixtures.
- Model dependency/reference tracking.
- Integrity, license and compatibility display.
- Model lifecycle and recovery tests.

### Exit gate
Two separate test Mini Apps can use one installed model without duplicate downloads. Removing one Mini App preserves the model while another app still references it. Tampered artifacts are rejected.

## 6. Phase 3 — Mini App package, runtime and SDK

**Goal:** allow third-party developers to create independent AI applications that safely use platform services.

### Work items
- Specify the .aipack package structure and manifest schema.
- Define versioning, dependency resolution, signing and update policy.
- Prototype a constrained UI/logic runtime, such as WebView plus WebAssembly, with a capability-based SDK.
- Implement a permission broker for files, media, camera, microphone, network and inter-app communication.
- Implement install, update, disable, uninstall and rollback flows.
- Provide model access only through the Model Manager and inference API.
- Add resource quotas and lifecycle controls.
- Evaluate iOS App Store and alternative distribution constraints before enabling third-party executable content.
- Build sample Mini Apps: local chat, model inspector and image understanding (when supported).

### Deliverables
- .aipack specification and validator.
- Mini App SDK/API documentation.
- Sandboxed runtime prototype.
- Permission and package manager.
- At least two sample Mini Apps.
- Security tests for unauthorized file, network and model access.

### Exit gate
A sample Mini App can be installed, run, denied a permission, granted that permission, updated and removed. It cannot access undeclared device resources or silently invoke cloud AI.

## 7. Phase 4 — Local AI Agent system

**Goal:** enable multiple agents to cooperate while respecting local resource and permission limits.

### Work items
- Define agent manifest: identity, purpose, model preferences, tools, permissions, memory policy, limits and version.
- Implement Agent Manager for create/configure/pause/resume/delete.
- Implement local task queue, cancellation, timeout and recovery.
- Define structured task handoff and result formats.
- Add tool registry with explicit schemas and per-tool permissions.
- Add user approval for consequential actions (file changes, sending/sharing data, purchases or external network actions).
- Add local memory controls and inspect/delete capabilities.
- Add multi-agent trace/log view and resource budgeting.
- Prevent agents from elevating permissions or bypassing network policy.
- Test concurrent agent workloads on constrained devices.

### Deliverables
- Agent manifest and local orchestration API.
- Agent Manager UI.
- Research + Coding sample workflow using local models/tools.
- Permission, cancellation, recovery and resource-limit tests.

### Exit gate
At least two local agents can delegate a bounded task to one another, return a traceable result and operate with the phone offline. Tool access is permission-checked and resource use is bounded.

## 8. Phase 5 — Multimodal AI capabilities

**Goal:** expand beyond text only when a model/runtime/device combination has been validated.

Implement each modality as an independently installable Mini App with declared model dependencies.

### 5A Voice and audio
- Offline speech-to-text and text-to-speech.
- Voice activity detection and conversational turn handling.
- Microphone permission, audio lifecycle and privacy indicators.

### 5B Image
- Image understanding and captioning.
- Image editing and image generation where supported.
- Import/export through permissioned media APIs.
- Memory and thermal limits with resolution controls.

### 5C Coding
- Local code assistant and code explanation.
- Explicit project-folder access.
- Diff preview and user approval before file writes.
- Sandboxed execution only if a safe, supported execution environment is established.

### 5D Video
- Start with local editing and lightweight transformations.
- Evaluate image-to-video and text-to-video only for models that fit target device memory, battery and thermal budgets.
- Use short clips and low resolutions for early feasibility tests.
- Do not promise general-purpose video generation on all phones.

### Deliverables
- Separate voice, image, coding and video Mini Apps.
- Per-modality compatibility and performance reports.
- User-facing device suitability warnings.
- Offline and permission tests for every modality.

### Exit gate
Each released modality has a named supported-device matrix, verified offline behavior, measured resource use and a clear error path that never routes inference to the cloud.

## 9. Phase 6 — Open developer ecosystem

**Goal:** enable a sustainable ecosystem without weakening trust and safety.

### Work items
- Publish SDK, package and model standards.
- Create developer onboarding, examples and conformance tests.
- Define repository trust levels, publisher verification and signing.
- Build community registry discovery and optional curated catalog.
- Add vulnerability reporting and package/model takedown process.
- Define license display and commercial-use warnings.
- Add optional paid/free distribution mechanisms only after legal, tax, payment and platform-policy review.
- Provide reproducible build guidance and compatibility badges based on tests, not claims.

### Deliverables
- Developer documentation and examples.
- Example Mini App template and CI validation workflow.
- Registry protocol and signing guidance.
- Package review and security response process.

### Exit gate
An external developer can build, validate, sign and install a sample Mini App using public documentation without bypassing the platform security model.

## 10. Phase 7 — Production readiness

### Work items
- Threat-model review and independent security assessment.
- Privacy review of local storage, logs, telemetry and crash reports.
- Accessibility and Thai/English localization.
- Battery, thermal, storage pressure and low-memory testing.
- Upgrade, rollback, interrupted-download and corrupted-model recovery.
- OS-version and device compatibility regression suite.
- App Store / Play Store compliance review and distribution plan.
- Support policy, release notes and incident response.
- Performance optimization based on real-device benchmarks.

### Release gates
- No unresolved critical security issue.
- No inference network traffic in offline mode.
- Permission enforcement and package verification tests pass.
- Supported-device matrix is published.
- Data deletion and app/model uninstall behavior is verified.
- Known limitations and licenses are disclosed.
- Crash-free and performance targets are set from measured beta data, not guessed in advance.

## 11. Workstream ownership

One person may own multiple workstreams in an early project. Ownership is still explicit so parallel contributors do not make conflicting assumptions.

| Workstream | Primary responsibility | Key outputs |
|---|---|---|
| Product / architecture | Product owner + architect | Requirements, ADRs, roadmap, scope control |
| Mobile shell | Mobile engineer | Navigation, lifecycle, settings, UI |
| Inference runtime | ML systems engineer | Runtime adapters, local sessions, benchmarks |
| Model management | Mobile/platform engineer | Manifests, downloads, integrity, dependency graph |
| Mini App platform | Runtime engineer | Package format, sandbox, SDK |
| Agent orchestration | AI systems engineer | Agent manifests, tools, task scheduler |
| Security / privacy | Security engineer | Threat model, permission model, audits |
| QA / device lab | QA engineer | Compatibility matrix, automation, performance reports |
| Developer ecosystem | Platform/developer relations | Docs, examples, registry and publishing process |

No cloud inference service is required for these workstreams. Any optional remote service for package discovery or distribution must never receive prompts or perform inference, and the platform should support direct repository downloads where practical.

## 12. Priority backlog

### P0 — Must be proven first
- [ ] Android and iOS feasibility spikes.
- [ ] One fully local text model running on a real phone.
- [ ] Offline inference network-isolation test.
- [ ] Runtime and model license review.
- [ ] RAM/storage/thermal benchmark harness.
- [ ] Architecture decision records.

### P1 — Core platform
- [ ] Model manifest and Model Manager.
- [ ] Model source connector and integrity verification.
- [ ] Shared model dependency tracking.
- [ ] Mini App manifest and package validator.
- [ ] Sandboxed Mini App runtime and permission broker.
- [ ] Local inference SDK.

### P2 — Intelligence and modalities
- [ ] Agent manifest and Agent Manager.
- [ ] Local multi-agent task orchestration.
- [ ] Voice Mini App.
- [ ] Image Mini App.
- [ ] Coding Mini App.
- [ ] Video feasibility and prototype.

### P3 — Ecosystem and release
- [ ] Developer documentation and templates.
- [ ] Registry, signing and publishing workflow.
- [ ] Compatibility badges and device matrix.
- [ ] Security review and production release pipeline.

## 13. Engineering quality requirements

Every feature should include unit tests for business logic and manifest validation; integration tests for runtime/model/package boundaries; physical-device tests; offline/network tests; permission-denial and malicious-input tests; memory, battery and thermal measurements; license/provenance checks; and documentation of supported OS versions and limitations.

### Definition of Done

A feature is done only when:
1. Requirements and supported platforms are documented.
2. Implementation and automated tests exist.
3. It has been exercised on physical supported devices.
4. Offline/network behavior is verified where relevant.
5. Permissions and data handling are tested.
6. Resource use is measured for AI workloads.
7. Licenses, dependencies and provenance are recorded.
8. Documentation and project roadmap are updated.
9. No unsupported capability is presented as already available.

## 14. Initial 30-day execution proposal

This is a suggested sequence for the first month, not a promise of completion. Adjust it to developer availability and device access.

**Week 1 — Baseline**
- Review requirements and freeze MVP scope.
- Create architecture decision record template.
- Inventory Android/iOS test devices and available hardware.
- Compare candidate runtimes and shortlist a small text model with a clear license.

**Week 2 — Runtime spikes**
- Build minimal Android and iOS shells or runtime test harnesses.
- Run the same candidate model or equivalent supported model on each platform.
- Record build friction, supported operators, memory and performance.

**Week 3 — Offline proof**
- Implement a minimal chat interface on the viable first target.
- Demonstrate inference with network disabled.
- Capture resource measurements and failure cases.
- Decide whether the first public MVP can support both platforms or needs a staged platform release.

**Week 4 — Architecture freeze for MVP**
- Publish benchmark results and ADRs.
- Select the initial runtime adapter strategy.
- Create the first implementation issues with acceptance criteria.
- Start Model Manager design only after the inference path is proven.

**Month-one success condition:** a reproducible local text-inference proof of concept, an offline network test report, and a documented Android/iOS implementation strategy. The full Super App is not expected to be complete in this period.

## 15. Decisions requiring evidence before commitment

- Shared UI framework and minimum OS versions.
- First inference runtime per platform.
- First supported model family and quantization.
- Whether Mini App logic should use WebAssembly, JavaScript in a constrained WebView, or another sandbox.
- iOS-compliant third-party Mini App distribution model.
- Local database and encrypted storage design.
- Model signing/trust and repository policy.
- Exact benchmark targets for low-, mid- and high-tier phones.

All decisions should be recorded as ADRs with context, options, evidence, decision and consequences. Revisit decisions when new device/runtime evidence appears.

---

**Planning status:** Ready for feasibility work and MVP scoping. No implementation should be described as complete until the relevant release gate has passed.


## 16. Phase 0 working documents

The following documents are the current Phase 0 baseline. Their decisions are proposed until validated by prototypes and device measurements:

- [ADR 0001 — Mobile platform strategy](./decisions/0001-mobile-platform-strategy.md)
- [ADR 0002 — Local inference runtime strategy](./decisions/0002-local-inference-runtime.md)
- [ADR 0003 — Mini App packaging and sandbox](./decisions/0003-mini-app-sandbox.md)
- [ADR 0004 — Model manifest and shared storage](./decisions/0004-model-manifest-and-storage.md)
- [MVP specification](./mvp-spec.md)
- [Device and platform compatibility matrix](./device-compatibility-matrix.md)

**Important unresolved risk:** iOS distribution rules constrain downloaded executable/interpreted code and App Store storefront behavior. The Mini App catalog and execution model must be reviewed against current platform rules before implementation is committed.
