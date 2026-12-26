# Kitviset-AI-App
Python Qaunt Trading + AI(LLM) Live Research 

## Additional project: Mobile AI Super App

**Development roadmap:** [Phased development plan](docs/mobile-ai-super-app/development-plan.md)


This repository also tracks the design and future development of a **mobile-only, local-first AI Super App**. The product concept is to let users install multiple AI Mini Apps, local AI models and collaborating AI agents on a smartphone, with inference performed on the device using available CPU/GPU/NPU resources.

### Core requirements
- Mobile operating systems only; no desktop application.
- Cross-platform architecture for Android, iOS and other mobile platforms where feasible.
- No cloud AI inference and no remote AI API fallback.
- Internet access for downloading and updating apps, models and runtimes; supported inference must work offline after installation.
- Mini App Store, AI Model Store, shared Model Manager and local AI runtime.
- Local multi-agent orchestration for research, business, coding, personal assistance and creative workflows.
- On-device chat, image, video, voice and coding capabilities where compatible models and device resources permit.
- Permissioned Mini App sandbox, package/model integrity checks, license and provenance metadata, and resource-aware scheduling.

**Project specification:** [docs/mobile-ai-super-app/README.md](docs/mobile-ai-super-app/README.md)


### Feasibility and MVP documents
- [MVP specification](docs/mobile-ai-super-app/mvp-spec.md)
- [Device and platform compatibility matrix](docs/mobile-ai-super-app/device-compatibility-matrix.md)
- [Architecture Decision Records (ADRs)](docs/mobile-ai-super-app/decisions/)

**Current Phase 0 status:** Initial architecture decisions and feasibility documents have been drafted. Runtime, Mini App distribution and device support remain subject to prototype testing and platform-policy review.

**Status:** Requirements and architecture concept documented; implementation and platform feasibility work remain pending. This is a separate workstream from the existing Python Quant Trading / AI Live Research project.

## Open-source governance and protection

- [Open Source Principles & Community Statement](OPEN_SOURCE_PRINCIPLES.md)
- [Open Source Protection System — Technical Blueprint](docs/OPEN_SOURCE_PROTECTION_SYSTEM.md)
- [Third-Party Notices and License Inventory](THIRD_PARTY_NOTICES.md)
- [Provenance register](PROVENANCE.yml)
- Automated records check: `.github/workflows/open-source-records.yml`

The provenance and third-party registers are templates until maintainers complete a repository-wide audit. See the root LICENSE and license migration record for the exact legal terms.

## Open-source reciprocity and enforcement

See [LICENSE-ENFORCEMENT-AND-RECIPROCITY.md](LICENSE-ENFORCEMENT-AND-RECIPROCITY.md) for the project's reuse principles, evidence-based enforcement policy, and legal-review note concerning the requested USD 1 trillion damages position.
