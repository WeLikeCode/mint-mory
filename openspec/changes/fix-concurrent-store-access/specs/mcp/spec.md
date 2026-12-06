## ADDED Requirements

### Requirement: A tool failure stays inside its tool call

The MCP server SHALL answer every tool call. An exception raised by a tool
handler SHALL become an MCP error result (`is_error` true) carrying the text
`<exception class name>: <str(exception)>`, by raising
`fastmcp.exceptions.ToolError` from the guard - never a value of the tool's
declared type and never an unhandled exception. The exception SHALL be logged
with `logging.getLogger("mintmory.mcp.server").exception(...)`, which writes
the tool name and the traceback to stderr, and the next tool call SHALL be
served normally.

An error result is not validated against the tool's output schema (the
framework validates successful results only), so the same guard works for a
tool declared to return a list or a string. The store SHALL be constructed once
even when the first calls arrive concurrently: `_get_store()` keeps its lock
and its double-checked initialisation.

#### Scenario: A failing call is answered and the server keeps serving

- **WHEN** an in-process FastMCP client session calls `memory_search` while the
  store's `search` raises `sqlite3.InterfaceError`, and then calls
  `memory_stats` on an empty store
- **THEN** the first call raises `ToolError` whose message contains
  `InterfaceError`, the second returns the empty-store statistics, and a third
  call is answered

#### Scenario: Ten consecutive failures then a success

- **WHEN** `memory_search` is called ten times in a row with a store whose
  `search` always raises, and then `memory_stats` is called on a working store
- **THEN** the ten calls each raise `ToolError` and the eleventh returns
  statistics

#### Scenario: The failure is logged with its traceback

- **WHEN** `memory_search` raises and `caplog` records the
  `mintmory.mcp.server` logger at ERROR
- **THEN** the record contains `memory_search`, `InterfaceError`, and the
  traceback line of the original exception

#### Scenario: A non-object tool fails the same way

- **WHEN** `summary_list` (declared to return a list) runs while the store's
  method raises `RuntimeError("boom")`
- **THEN** the call raises `ToolError` with `RuntimeError: boom` and no
  output-schema validation error occurs

#### Scenario: Successful calls are unchanged

- **WHEN** `memory_stats` is called on an empty store
- **THEN** it returns exactly `{"total_memories": 0, "active": 0, "stale": 0,
  "archived": 0, "concept_links": 0, "memory_summaries": 0,
  "avg_usefulness_score": 0.0, "avg_staleness_score": 0.0, "top_concepts": []}`

#### Scenario: A store that cannot be built is retried

- **WHEN** `memory_stats` runs while `build_storage()` raises
  `RuntimeError("boom")` and then runs again after it works
- **THEN** the first call raises `ToolError` with `RuntimeError: boom` and the
  second returns the empty-store statistics

#### Scenario: The store is built once under concurrency

- **WHEN** two threads call `_get_store()` at once on a cold server
- **THEN** both receive the same object and `build_storage` was called once

#### Scenario: Every registered tool is guarded

- **WHEN** a test reads the registered tool entries (the local provider's
  `tool:` entries) and inspects each registered callable
- **THEN** every one carries the marker `__mintmory_guarded__ = True` that
  `_guarded` sets on its wrapper; the guard is applied before registration
  (`@mcp.tool()` above `@_guarded`), so the registered callable is the wrapper
  and an unguarded tool fails the test even if it never touches the store
