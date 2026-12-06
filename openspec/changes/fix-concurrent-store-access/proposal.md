# Change: Concurrent store access is safe, and a failing tool call never stops the MCP server

**ID:** `fix-concurrent-store-access`
**Status:** proposed
**Capabilities:** `storage` (modified), `mcp` (modified)

## Why

Agent harnesses call MCP tools in parallel; that is the default in OpenCode,
Claude Code and Hermes. The MCP server builds **one** `SqliteBackend` for the
whole process (`_get_store()`), and FastMCP runs synchronous tool handlers in
worker threads, so several threads share one SQLite connection.

Observed on this machine while preparing this change:

- Two parallel `memory_search` calls in one session: the first failed with
  `sqlite3.OperationalError: cannot start a transaction within a transaction`;
  the next call ended the server process (`MCP server process exited with code
  1`, `AssertionError: Request already responded to` in the MCP SDK's
  low-level server). The exit followed the failed call and the traceback shows
  the SDK responding twice. This change removes the two causes we control -
  the store error and the unguarded raise - and does not claim to reproduce or
  fix the SDK's double response.
- A thread-pool repro against `SqliteBackend` (40 mixed searches and writes, 8
  workers): **4 of 40 calls raised `sqlite3.InterfaceError: bad parameter or
  other API misuse`**, the traceback ending in `_load_memories` reading the
  shared connection while a writer held an open transaction.

The cause is structural: `transaction()` serialises writers with a re-entrant
lock, but read paths execute on the shared connection outside that lock.

## What Changes

- Access to the shared SQLite connection is serialised per logical operation,
  so a reader never runs inside another thread's transaction. The public
  `StorageBackend` port and `transaction()` semantics do not change.
- Every MCP tool handler answers a raised exception with an MCP error result
  (`ToolError`, `is_error` true), logged to stderr with the tool name and
  traceback; the server keeps serving.
- A deterministic concurrency test, a stress test and a fault-injection test
  guard both behaviours.

## Impact

- Affected specs: `storage`, `mcp`
- Affected code: `packages/core/src/mintmory/core/storage.py`,
  `packages/mcp/src/mintmory/mcp/server.py`
- No tool names, schemas or data formats change. No migration.

## Assumptions

1. Agent harnesses issue parallel tool calls against one MCP server process
   (observed; FastMCP dispatches sync handlers to worker threads).
2. SQLite stays the local default backend; the Postgres backend keeps its own
   pooling and is out of scope.
3. A tool handler that raises is the only trigger this change removes; the
   SDK's double-response assertion is treated as an SDK defect we do not rely
   on either way.

## Quality attributes (measurable)

| Attribute | Metric | Today | Target |
|---|---|---|---|
| Reliability | concurrent mixed ops that succeed | 36/40 | 40/40 in each of three fixed mixes |
| Integrity | concurrent writes present exactly once | not asserted | 40/40 in the write mix |
| Determinism | forced read/write interleaving | the read returns while the transaction is open (or raises `InterfaceError`) | the read waits, then sees the row after commit (never after rollback) |
| Fault isolation | consecutive failing tool calls before a success (in-process client) | raises out of the handler | 10 failures, then a successful call |
| Compatibility | existing test suite | green | green |
