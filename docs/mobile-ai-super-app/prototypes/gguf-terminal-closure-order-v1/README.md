# Terminal and closure event ordering — 2026-12-30 ICT

Research owner: Kanutsanan Pongpanna. Actual anonymous mmap and duplicate fd, terminal before/between/after observed closes, generation-scoped terminal and unique ref closure, stale and duplicate deny, known-only readiness requires all conditions while unknown blocks. No actual release or protected/native freshness. [Prior closure](../gguf-generation-reference-closure-v1/README.md), CPython/PSF3.12.16 [sqlite3](https://docs.python.org/3.12/library/sqlite3.html) [license](https://docs.python.org/3.12/license.html), Apache-2.0 original. [Bridge](../../../ABHIDHAMMA_RESEARCH_BRIDGE.md): PT order and independent conditions, YA premature terminal, DS unknown hold. [Runner](order.py). 

## Observed actual host run

[Run52571790267](https://github.com/KitvisetLabs/Kitviset-AI-App/actions/runs/52571790267), job 162665517520, exact source cc7be5f00dfd1add2eac9bf6811b3b07a1c15959, SUCCESS; [raw](validation-result.json). Observed actual52571790267 six cases all109 host scripts: terminal before/between/after known map+dup closures, all read15360B, stale/duplicate deny. Known readiness true only after third condition, unknown all false; new generation unready.
