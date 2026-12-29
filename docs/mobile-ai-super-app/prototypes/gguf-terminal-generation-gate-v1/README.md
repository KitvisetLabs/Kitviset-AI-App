# Terminal generation and live reference gate — 2026-12-29

Research owner: Kanutsanan Pongpanna. Actual anonymous mmap and duplicate fd live concurrently, SQLite terminal status scoped to generation, stale completion/release/close denied, current terminal cannot release with refs, known closes allow only when unknown false, old replay denied against new generation. Synthetic ordinary ledger, not secure freshness or native authority. [Prior terminal](../gguf-terminal-reference-gate-v1/README.md), CPython/PSF3.12.16 [sqlite3](https://docs.python.org/3.12/library/sqlite3.html) [license](https://docs.python.org/3.12/license.html), Apache-2.0 original. [Bridge](../../../ABHIDHAMMA_RESEARCH_BRIDGE.md): PT generation and refs, YA stale receipt, DS unknown hold. [Runner](generation.py). 

## Observed actual host run

[Run52568241546](https://github.com/KitvisetLabs/Kitviset-AI-App/actions/runs/52568241546), job 162653140049, exact source fb8016669c230d9f05b09cb1cfe8bf6abeb85418, SUCCESS; [raw](validation-result.json). Observed actual52568241546 two modes all106 host scripts: mmap and duplicate actual20480B read; stale gen1 denied; terminal gen2 with refs denied; known closes release only unknown=false; old gen2 replay against new gen3 denied. Unknown=true retains after known close; ordinary fixture, not protected freshness.
