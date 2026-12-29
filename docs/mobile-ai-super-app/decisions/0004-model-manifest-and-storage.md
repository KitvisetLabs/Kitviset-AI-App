# ADR 0004: Model Manifest, Shared Storage and Dependency Lifecycle

- **Status:** Proposed — schema to be prototyped
- **Date:** 2026-12-23
- **Scope:** Model Manager and Mini App dependencies

## Context

Multiple Mini Apps and agents should reuse one installed model rather than downloading duplicate copies. Uninstalling one Mini App must not remove a model that another Mini App still uses. Users must be able to inspect provenance, license, version, integrity and compatibility before installation.

## Decision proposal

Separate model metadata, downloaded artifacts, runtime-specific compiled artifacts and app/agent dependency references.

### Model manifest fields

The versioned manifest should support:

- Stable model ID and immutable revision.
- Publisher, source repository and source revision.
- Artifact list with filename, format, byte size and SHA-256 digest.
- Architecture, modality, tokenizer/preprocessor and configuration references.
- Quantization and conversion metadata.
- License identifier and full license text/URL where available.
- Provenance and publisher signature/attestation where available.
- Supported runtimes, runtime version constraints and required operators.
- Minimum memory/storage estimates and tested device/backend combinations.
- Safety notes and known limitations.

Unknown or missing license information must be shown as unknown; never infer commercial rights from the phrase open weights.

### Storage and identity

- Store immutable artifacts by content digest where practical.
- Keep a logical model ID/revision separate from the physical artifact digest.
- Store downloaded originals separately from generated compiled/cache artifacts.
- Verify integrity before marking an artifact installed.
- Keep model metadata and dependency records in a transactional local database.
- Allow the user to pin a model revision to avoid unexpected updates.

### Dependency lifecycle

- Each Mini App and agent declares model dependencies with version constraints.
- The Model Manager resolves dependencies and records explicit references.
- Removing a Mini App removes its references, not shared model artifacts.
- A model with active references cannot be deleted.
- When a model becomes unused, mark it as eligible for cleanup and ask the user before deletion.
- Cache cleanup must never remove user-imported source models without explicit confirmation.

## Consequences

- Storage accounting must distinguish source artifacts, compiled artifacts and caches.
- Reference tracking must be crash-safe and recoverable.
- Model updates may coexist with pinned versions when storage allows.
- Identical model names do not imply identical artifacts; digest and revision are authoritative.

## Validation required

- Two test Mini Apps share one model artifact.
- Uninstalling either app preserves the model while another reference exists.
- Removing the final reference prompts before deletion.
- Tampered files fail digest verification.
- A license-unknown model displays an explicit warning and is not presented as commercially cleared.

## Revisit when

The first Model Manager prototype demonstrates whether content-addressed storage and reference tracking are practical within Android and iOS sandbox constraints.

## Reference prototype increment — 2026-12-29
[Host-side lifecycle semantics](../prototypes/model-manager-lifecycle-v1/README.md) exercise 8 positive and 7 rejected negative controls. Mobile filesystem, crash recovery, concurrency and consent UI remain untested; ADR status stays proposed.

[Stream integrity host fixture](../prototypes/model-stream-integrity-v1/README.md) 3 chunk controls and 7 rejection controls; actual file staging, restart, consent remain pending.

[Injected SQLite rollback fixture](../prototypes/model-manager-rollback-v1/README.md) three synthetic statement failures rolled back, three successful retries, no process restart or file atomicity proof.
