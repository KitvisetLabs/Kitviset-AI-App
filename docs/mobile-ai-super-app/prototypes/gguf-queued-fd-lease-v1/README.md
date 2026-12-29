# Queued anonymous descriptor lease — 2026-12-29

Research owner: Kanutsanan Pongpanna. Actual Unix socket SCM_RIGHTS queued descriptor after sender closes sole known anonymous file handle, receiver later verifies bytes and zero link count. Unsafe close-based release admits another while kernel queue retains reference; conservative known-transfer holds until received handle closed. No proof unknown references absent, native capacity or production authentication. [Prior descendant](../gguf-descendant-fd-lifetime-v1/README.md), CPython/PSF3.12.16 [socket](https://docs.python.org/3.12/library/socket.html) [license](https://docs.python.org/3.12/license.html), Apache-2.0 original. [Bridge](../../../ABHIDHAMMA_RESEARCH_BRIDGE.md): PT queued kernel reference, YA all known file handles closed adverse, DS no blind release. [Runner](queued.py). 

## Observed actual host run

[Run52562516698](https://github.com/KitvisetLabs/Kitviset-AI-App/actions/runs/52562516698), job 162633175692, exact source dac11a423533cddd543051a883242d77f0bf58db, SUCCESS; [raw](validation-result.json). Observed actual52562516698 two modes all102 host scripts: all known file handles closed but SCM_RIGHTS queue retains9216B readable after receive; unsafe release while queued admits another; known transfer holds until received handle closed. Unknown reference absence unproven.
