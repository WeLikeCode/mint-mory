# Design: add-history-freshness

## Context

`sync()` already skips unchanged files through `index_manifest`
(`_manifest_unchanged`) and reports counters in `IngestReport`
(`scanned`, `written`, `updated`, `skipped`, ...). The history MCP server
(`history_server.py`) aggregates session summaries from `valid_from`, and the
CLI (`mintmory history ...`) wraps the same core functions. Nothing computes an
index age, nothing limits how long a sync may take, and nothing records whether
the last sync finished.

## Decisions

### D1: Freshness comes from the indexed sessions, not file mtimes

`freshness()` aggregates `max(valid_from)` over the non-archived
`session_summary` rows - the same rows `_aggregate_stats` uses for `latest`.
File mtimes change on a touch or a restore and would report a freshness the
index does not have. Naive stored values are read as UTC, date-only values as
midnight UTC, and `now` is aware UTC.

```python
@dataclass(frozen=True)
class Freshness:
    latest_indexed: datetime | None
    staleness_days: int | None
```

`staleness_days` is `max(0, (now - latest_indexed).days)`; a missing file or a
missing `memories` table returns `Freshness(None, None)` without creating the
file.

### D2: The budget counts completed work, through an injectable clock

`sync(..., time_budget_s=None, clock=time.monotonic, lock_nonblocking=False)`:
`time_budget_s` is `None` or a finite positive number (anything else raises
`ValueError` before the lock is taken or any state is written). Sessions are
dispatched in batches of at most `max_concurrency`; after each batch the
durations measured around each prepared session are summed into
`work_elapsed`, and the next batch starts only if
`work_elapsed < time_budget_s`. Walking and manifest-skipping files do not
count, so a mostly unchanged multi-GB corpus cannot starve new sessions. A
file already preparing finishes (its LLM calls have their own timeout); the
manifest records committed files, so the next run resumes. The clock is a
parameter so tests use a fake clock and never sleep.

### D3: `--if-stale` compares the precise age and the last run's completeness

The CLI parses `<n><h|d>` (case-insensitive, surrounding spaces allowed) and
skips only when all hold: `latest_indexed` exists, `now - latest_indexed` is
strictly less than the duration, no `--source` filter is given, and the sync
state exists, is not `running`, has `budget_exhausted` false,
`error_count` 0 and `sources` null (its last run covered every source). An
absent or unreadable state therefore syncs, and `0h` never skips even when the
age is negative. It deliberately does not use the floored `staleness_days`:
with a 24 h threshold an index 1.5 days old must sync. An empty index is stale
by definition.

### D4: One sync at a time, and a state file that says whether it finished

`sync()` holds an exclusive `fcntl.flock` on `<db>.sync.lock`. The default waits
(serialising two syncs); `lock_nonblocking=True` returns at once with
`IngestReport.lock_skipped = True` when held. A run that executes writes
`<db>.sync-state.json` twice: `{"schema": 1, "running": true, ...}` before
processing, then the final state:

```json
{"schema": 1, "running": false, "last_run_finished_at": "2026-12-06T12:00:00+00:00", "budget_exhausted": false, "error_count": 0, "sources": null}
```

`read_sync_state(db_path) -> SyncState | None` reads it (absent, malformed or
unknown schema → `None`). A killed process leaves `running: true`, a raising
run leaves `budget_exhausted: true` with `error_count >= 1`, and a filtered run
sets `sources` to its filter - so `--if-stale` never skips over a
half-finished or partial-source run.

### D5: Startup sync is opt-in, locked and never fatal

The history server performs the sync after the Hermes guard and before
serving, only when `MINTMORY_HISTORY_AUTO_SYNC` (stripped, lowercased) is `1`
or `true`. The budget comes from `MINTMORY_HISTORY_SYNC_BUDGET_S` (default 10,
`0` → `None`, invalid → warning + 10). It calls
`sync(time_budget_s=..., lock_nonblocking=True)`, logs the report to stderr,
and swallows any exception. No LLM distiller is configured on this path, so it
stores `distiller_version` 1; the manifest skip already consults
`_should_redistill`, so a later sync with a distiller (target version 2)
re-visits those sessions with no change to the skip logic - the task is a test
that proves it.

## Failure cases

| Case | Behaviour |
|---|---|
| Empty or missing history DB | `latest_indexed`/`staleness_days` null; `--if-stale` syncs |
| Newest session dated in the future (clock skew) | `staleness_days` 0; `--if-stale` skips only when the state is clean and no `--source` filter is given |
| `--if-stale` unparsable | exit 2 with the exact message |
| `time_budget_s` 0, negative, nan, inf | `ValueError` |
| Budget env unparsable or negative | warning, default 10 s |
| Lock held at startup | `lock_skipped` true, logged, server serves |
| Source adapter raises | propagates out of `sync()` (unchanged); the final state records `budget_exhausted: true` and an error count; the server logs it and serves |
| Process killed mid-run | the state stays `running: true`; `--if-stale` syncs |
| Filtered (`--source`) run | writes the state with `sources` set; `--if-stale` then runs the full sync |
| Distill phase raises | `IngestReport.errors` counts it; the run continues (unchanged) |
| Budget reached mid-run | committed sessions kept, `budget_exhausted` true, next run resumes |

## Interfaces

- `freshness(db_path: str = DEFAULT_HISTORY_DB, *, now: datetime | None = None) -> Freshness`
- `Freshness(latest_indexed: datetime | None, staleness_days: int | None)`
- `sync(..., time_budget_s: float | None = None, clock: Callable[[], float] = time.monotonic, lock_nonblocking: bool = False) -> IngestReport`
- `IngestReport.budget_exhausted: bool = False`, `IngestReport.lock_skipped: bool = False`
- `read_sync_state(db_path: str) -> SyncState | None`
- `SyncState(running: bool, last_run_finished_at: datetime | None, budget_exhausted: bool, error_count: int, sources: list[str] | None)`
- `mintmory.cli.main._now() -> datetime` (aware UTC; the CLI's clock seam)
- `history_stats()` adds `latest_indexed: str | None` (ISO-8601 with offset)
  and `staleness_days: int | None`.
