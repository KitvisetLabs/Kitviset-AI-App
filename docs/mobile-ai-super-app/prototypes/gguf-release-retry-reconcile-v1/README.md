# Release retry reconciliation — 2026-12-30 ICT

Research owner: Kanutsanan Pongpanna. Actual isolated process commits release/token/receipt then exits17 without ack. Read-only semantic recovery matches exact generation/nonce and all committed records, repeats return existing result without new release. Wrong nonce/stale/missing receipt deny; corruption injection not real crash. No power-loss/native or owner authorization proof. [Prior recovery](../gguf-release-receipt-recovery-v1/README.md), CPython/PSF3.12.16 [sqlite3](https://docs.python.org/3.12/library/sqlite3.html) [license](https://docs.python.org/3.12/license.html), Apache-2.0 original. [Bridge](../../../ABHIDHAMMA_RESEARCH_BRIDGE.md): PT exact receipt, YA partial evidence, DS no repeated release. [Runner](retry.py). 

## Observed actual host run

[Run52577353650](https://github.com/KitvisetLabs/Kitviset-AI-App/actions/runs/52577353650), job 162684945236, exact source cb4089eabbfe65494c1d16e3850560086a8a9739, SUCCESS; [raw](validation-result.json). Observed actual52577353650 four modes all114 host scripts: committed subprocess exit17 lost acknowledgment, exact generation/nonce recovery twice existing committed without new release. Wrong nonce/stale/missing receipt deny twice. Partial receipt injection not power loss; ordinary host evidence only.
