# Change: The history index reports its freshness, and can sync at startup within a bounded processing budget

**ID:** `add-history-freshness`
**Status:** proposed
**Capabilities:** `agent-history` (modified)

## Why

The agent-history index is the recall source agents query for "what did we do
before", but nothing tells an agent (or a person) how old it is, and keeping it
current is a manual command (`mintmory history sync`; the docs say "run it
manually, or wire a launchd/cron job").

Local evidence:

- The index on this machine stops at **2026-06-21** (newest segment; the
  newest row was written 2026-06-23) while today is **2026-12-06** - about 168
  days stale. The history MCP server answers `history_timeline` and
  `history_search` from it silently, as if it were current.
- The source corpus is large: ~5.5 GB of Claude sessions, ~0.6 GB Codex, ~0.5
  GB Hermes and ~97 MB Kiro. An unbounded sync on MCP startup is therefore not
  acceptable: session processing at startup must be bounded (scanning and
  hashing are not), and a resumed run must not re-index.

## What Changes

- `history_stats` (MCP) gains `latest_indexed` and `staleness_days`, so
  staleness is visible before trusting a recall.
- `mintmory history sync --if-stale <duration>` skips the whole scan when the
  index is fresh and the last run completed (`24h`, `7d`), and prints the
  freshness otherwise.
- `sync()` accepts an optional time budget, an injectable clock and a
  non-blocking lock, and `IngestReport` reports `budget_exhausted` and
  `lock_skipped`; a sync-state file records whether the last run completed.
- The history MCP server can run a bounded sync at startup when
  `MINTMORY_HISTORY_AUTO_SYNC` is enabled. Default startup behaviour is
  unchanged.

## Impact

- Affected specs: `agent-history`
- Affected code: `packages/core/src/mintmory/core/history/query.py`,
  `packages/core/src/mintmory/core/history/ingest.py`,
  `packages/mcp/src/mintmory/mcp/history_server.py`,
  `packages/cli/src/mintmory/cli/main.py`
- No schema change; existing query results are unchanged.

## Assumptions

1. The history DB is the recall source for agents; the working store is a
   separate file (the existing Hermes guard keeps them apart).
2. Session sources are append-only and the manifest dedup is reliable, so a
   resumed sync re-reads nothing already indexed.
3. A 10-second startup budget is an acceptable default; users can raise it or
   set 0 for unlimited.
4. Auto-sync is opt-in, because startup latency must not change for users who
   did not ask for it.
5. `flock` is available on the supported platforms (macOS, Linux).

## Quality attributes (measurable)

| Attribute | Metric | Today | Target |
|---|---|---|---|
| Freshness visibility | freshness fields in `history_stats` | absent | `latest_indexed` + `staleness_days`, exact on a fixed clock |
| Bounded work | session preparations started after the budget | n/a (unbounded) | none (fake-clock test); scanning and hashing are not bounded |
| No-op cost | source files parsed when the index is fresh | every file | 0 |
| Resume | fixture sessions indexed exactly once over a budgeted + unbudgeted run | n/a | 12/12 |
| Concurrency | two syncs on one DB | undefined | the second skips (non-blocking) or waits (blocking); no duplicate sessions |
| Backlog safety | `--if-stale` after an incomplete run | would skip | syncs |
