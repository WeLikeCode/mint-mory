# Change: Tool profiles bound the MCP context a harness loads

**ID:** `add-mcp-tool-profiles`
**Status:** proposed
**Capabilities:** `mcp` (modified)

## Why

Every agent harness sends the MCP server's whole `tools/list` into the model
context at session start. The MintMory server now registers 21 tools:
measured from the running server, that is **15,106 characters of schema
(~3,776 tokens) plus 1,426 characters of instructions (~357 tokens)** per
session, in every client, on every session.

Most sessions use a handful of them. The largest tools are also the least
frequently needed (`memory_search` alone is 1,716 characters because of its
optional graph/filter parameters; `tenant_copy`, `vision_run` and
`image_jobs` are rarely used). A configurable profile lets a harness load the
memory loop only, without removing any capability from the server.

## What Changes

- `MINTMORY_MCP_TOOL_PROFILE=core|full` (default `full`, stripped and
  lowercased) selects which tools the server registers.
- `core` registers exactly: `memory_add`, `memory_get`, `memory_search`,
  `memory_stats`, `memory_archive`, `session_feedback`, `memory_note`,
  `notes_list`.
- The server instructions mention only tools of the active profile; the core
  text is fixed in the spec (at most 900 characters).
- `mintmory://capabilities` reports the active `tool_profile`.
- An unknown value stops the server at startup with the valid values named.

## Impact

- Affected specs: `mcp`
- Affected code: `packages/mcp/src/mintmory/mcp/server.py`
- Default behaviour is unchanged; no tool is removed from the code.

## Assumptions

1. Harnesses load the whole `tools/list` into context up front (measured above).
2. The profile is set per server registration, so different clients can run
   different profiles against the same binary.
3. The memory loop is the common case; summary, vision and tenancy tools are
   opt-in work that can run in the `full` profile.
4. No client caches tool lists across server restarts in a way that defeats an
   env change.

## Quality attributes (measurable)

| Attribute | Metric | Today | Target |
|---|---|---|---|
| Context cost | serialized `tools/list` characters in `core` vs `full` | 15,106 (full) | at most 50% of full (planned 6,505 = 43%) |
| Instructions | core text length / tools named | n/a | at most 900 characters, all 8 core tools named, no hidden tool named |
| No regression | tools in the default profile | 21 | 21, same names |
| Fail-fast | unknown profile | silently ignored | exit 1 naming `core` and `full`, before any store access |
| Availability | core tools callable under `core` | n/a | 8/8 |
