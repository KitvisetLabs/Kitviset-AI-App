# Mapped anonymous descriptor lifetime — 2026-12-29

Research owner: Kanutsanan Pongpanna. Actual anonymous file mmap read-only survives closing original descriptor; unsafe actual lease release permits another while map readable, conservative holds through known map close. Does not establish absence of unknown mappings/refs, native capacity or secure storage. [Prior queued descriptor](../gguf-queued-fd-lease-v1/README.md), CPython/PSF3.12.16 [mmap](https://docs.python.org/3.12/library/mmap.html) [license](https://docs.python.org/3.12/license.html), Apache-2.0 original. [Bridge](../../../ABHIDHAMMA_RESEARCH_BRIDGE.md): PT map/reference lifetime, YA close descriptor adverse, DS no blind release. [Runner](mapped.py). 

## Observed actual host run

[Run52562733183](https://github.com/KitvisetLabs/Kitviset-AI-App/actions/runs/52562733183), job 162633935857, exact source f40d601afe11daaaf04ffa76daa2c30aa2061a38, SUCCESS; [raw](validation-result.json). Observed actual52562733183 two modes all103 host scripts. Actual mmap read13312B after original descriptor closed; unsafe release while mapped admits next, conservative known map holds through close. Python mmap may itself retain internal reference, cannot infer kernel-only lifetime or unknown reference absence. Next conservative inventory and explicit fail-closed unknown references; no native capacity/model/quant.
