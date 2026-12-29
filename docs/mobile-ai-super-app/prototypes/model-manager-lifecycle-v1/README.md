# Model Manager lifecycle reference v1 — 2026-12-29

**Evidence:** host-side SQLite in-memory software prototype, not a mobile build or release. This bounded P1 contract spike addresses [ADR 0004](../../decisions/0004-model-manifest-and-storage.md#validation-required) while P0 physical offline-inference feasibility remains blocked. It does not change the proposed ADR or advance the separate quant stream.

## Executed result
Eight positive and seven negative controls passed with CPython 3.12.16 and SQLite 3.55.0. A synthetic byte artifact is SHA-256 checked before insert, model ID/revision is separate from physical content digest, duplicate imports are idempotent, two clients and revisions can share a blob, uninstall drops only client references, referenced artifacts cannot be deleted, and the last unreferenced deletion requires explicit confirmation. An absent license remains unknown; a declared license is not clearance. Negative controls verify that aggregate state is unchanged after rejection.

Run from checkout root:

```sh
python docs/mobile-ai-super-app/prototypes/model-manager-lifecycle-v1/model_manager.py
```

[Runner](model_manager.py) and [actual JSON execution](validation-result.json). Exact committed runner was executed in memory in a read-only host environment, not on Android/iOS. The data is synthetic, does not represent a usable model, and is not transmitted anywhere. Actual production storage must use streamed digest, app-private content-addressed files, compiled/cache separation, transactional metadata, safe staging and crash/concurrent reference tests; in-memory byte BLOBs are not a deployment recommendation. No signing, permission broker, OS sandbox, model distribution, actual consent interface, inference, developer store, physical device or quant trading test is claimed.

## Source and credits at use
- Owner Kanutsanan Pongpanna and KitvisetLabs contributors — [ADR 0004, 2026-12-23, pinned main 4118a062f12422c7f42538c2f0767663b006fb70](https://github.com/KitvisetLabs/Kitviset-AI-App/blob/4118a062f12422c7f42538c2f0767663b006fb70/docs/mobile-ai-super-app/decisions/0004-model-manifest-and-storage.md) for immutable revisions, artifact deduplication, dependency and cleanup acceptance; [project license](../../../../LICENSE) applies to original authorized material.
- Python Software Foundation/CPython contributors (sqlite3 module originally by Gerhard Häring), CPython 3.12.16 actual execution: [DB-API, transactions and in-memory connection](https://docs.python.org/3.12/library/sqlite3.html), [SHA-256 API](https://docs.python.org/3.12/library/hashlib.html), [PSF license](https://docs.python.org/3.12/license.html), accessed 2026-12-29. Used installed stdlib APIs; no copied third-party source.
- SQLite authors/D. Richard Hipp and contributors, SQLite 3.55.0 observed at runtime: [foreign key documentation](https://sqlite.org/foreignkeys.html) for explicit foreign-key enabling and reference enforcement; [public-domain dedication](https://sqlite.org/copyright.html), accessed 2026-12-29. No vendor code or binary redistribution.

## Next handoff
1. Keep physical mobile P0 first: use [MVP lifecycle v2](../../benchmarks/offline-mvp-lifecycle-v2/README.md) and approved real Android/iOS devices/model rights, no cloud fallback.
2. Port just this lifecycle interface to a mobile sandbox proof with streamed artifact verification and atomic install by digest. Simulate interruption between file staging and metadata commit, restart and assert consistency, test concurrent add/remove and actual user confirmation; preserve app/agent ID, immutable revision, provenance and permission boundary.
3. Quant Trading + AI Live Research remains independently clarification-blocked until owner-defined source/requirements arrive. No market, strategy, live trade or order invented.
