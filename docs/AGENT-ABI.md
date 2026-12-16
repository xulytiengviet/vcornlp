# VCorNLP Agent SDK v0.5.0 — Wire ABI 1.0.0

Long Ngo · 2026-12-16 · MIT for original VCorNLP SDK code.
The agent wire interface is frozen in [agent_contract.json](../vcornlp/agent_contract.json)
and [LOCK.sha256](../abi/LOCK.sha256). Any incompatible wire change requires a
new major ABI and migration; do not silently replace v1. The database schema
v1 and CQN/CVNSS sidecars are unchanged.

**CDCABI is an external dependency, not declared frozen or LTS here.**
Revision: [443f33981627ffd95cd4675f78af923c38a363af](https://github.com/xulytiengviet/CDCABI/tree/443f33981627ffd95cd4675f78af923c38a363af).
Legacy 0x0100; interface 0x0200; capability mask 0x7f; 17 exports.
Verify the pinned header, contract and C source using the local verifier.
No CDCABI native source, binary, third-party converter, private database or
model is redistributed by this MIT SDK. Native artifacts or linguistic
data must be obtained separately under their own rights. The external
native binary is an operator-trusted path; its discovery is checked at
runtime, not cryptographically signed by VCorNLP.

## Installation (Python 3.11+; no runtime Python dependencies)

```sh
git clone https://github.com/xulytiengviet/vcornlp.git
cd vcornlp
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\python.exe -m pip install .
# Linux/macOS:
.venv/bin/python -m pip install .
```

Run `vcornlp-mcp` from the activated environment. It reads newline-delimited
JSON-RPC on stdin and returns JSON on stdout; stdout is not a user terminal.
Smoke from a shell with JSON lines (or any MCP client):
```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"vcornlp_crt_join","arguments":{"a":3,"b":26}}}
```
Expected data for the third request: 107. Direct Python SDK:
```python
from vcornlp.agent_sdk import AgentSDK
sdk = AgentSDK()
print(sdk.call("vcornlp_crt_join", {"a": 3, "b": 26}))
```

### Local backend and optional NLP data

Configure trusted paths **before** startup. If CDCABI_LIBRARY is unset,
pure Python reference math is used; if it is set but discovery fails,
startup fails closed, never silently falls back.

| Environment variable | Value |
|---|---|
| CDCABI_LIBRARY | Absolute authorized native CDCABI DLL/.so/.dylib built from pinned revision |
| VCORNLP_DB | Absolute path to authorized SQLite task bank, opened read-only |
| VCORNLP_CONVERTER | Absolute path to pinned audit-safe CVNSS4 converter, Node.js required |
| VCORNLP_MODEL | Absolute path to pinned v0.4 context model (gzip JSON) |

Model/convert tool checks pinned SHA-256; annotation and FAQ require
compatible database schema. No paths are accepted in tool arguments.
Obtaining the optional v0.4 data files requires the original authorized
local runtime package, not cloning this SDK. See [data rights](DATA-RIGHTS.md).
Configuration errors return bounded error envelopes; no fabricated output.

## Shared tool surface

| Profile | Tools |
|---|---|
| Common (9) | abi, corpus_status, b27_encode/decode, crt_split/join, t5_pack/unpack, dot_i8 |
| Local extensions (4) | convert, faq, restore, annotation |

All names use prefix `vcornlp_`. The hosted profile provides **exactly the
nine common tools**, reference JS math and measured v0.4 metadata, not
live corpus access. Local profile exposes 13 schemas; unconfigured extensions
return UNAVAILABLE rather than claiming success. The POS/Chunk/NER
annotation tool retrieves existing original labels, not a universal trained tagger.
For ambiguity use CQN sidecar; CVNSS is not guaranteed one-to-one on every form.

## Agent connections

**ChatGPT:** Private Site and plugin:
[terminal documentation](https://vcornlp-cdcabi-agent-sdk.kimphatngogia.chatgpt.site).
MCP endpoint: `https://vcornlp-cdcabi-agent-sdk.kimphatngogia.chatgpt.site/mcp`.
Owner-only access; the platform manages authentication. The plugin is provisioned
and account installation reported by the platform. Live invocation in this chat
has not been independently verified. It exposes no private NLP data.

**Claude Desktop:** configure the local stdio server in the client's MCP
configuration, replacing this example path with the actual executable:
```json
{"mcpServers":{"vcornlp":{"command":"C:\\path\\vcornlp\\.venv\\Scripts\\vcornlp-mcp.exe","args":[]}}}
```
On Linux/macOS use absolute `/path/vcornlp/.venv/bin/vcornlp-mcp`, and a
client that supports MCP stdio. Optional environment variables can be set
in the host configuration. Account-level Claude and Windows tests pending.

**DeepSeek:** use the same MCP server in an MCP-enabled host, or use the
[function-calling bridge](../examples/deepseek_tools.py) in a host calling its
API. `specs()` provides tool signatures; `execute(sdk, name, arguments)`
executes them locally. A bare model API is not an MCP client. API-account
end-to-end testing pending.

## Verification and release gates

```sh
python tools/verify_agent_abi.py
python -m unittest discover -s tests -p test_agent_abi.py -v
```

For native parity set CDCABI_LIBRARY after building the pinned C library.
Full optional-data tests require the local authorized files.
See [audit](../reports/agent-abi-v1-audit.json) and
[test log](../reports/test-v0.5.txt). The CI workflow builds the upstream
candidate on Linux from its exact revision without packaging it;
private-data tests must be run separately.

**Strengths:** deterministic interoperability, no Python dependencies,
compact wheel, read-only data access, backend parity, explicit provenance
and versioning, no data injection through file paths.

**Limits:** CDCABI independent LTS signoff and distribution rights remain
external gates; Windows/macOS/embedded native validation is pending.
The v0.4 full held-out Unigram 72.1949% and Context Viterbi 93.8124%
do not satisfy strict >98%; selective 98.9518% at coverage 88.2549%
is not full-test accuracy. No neural LLS training is implied.
