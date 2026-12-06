# Tasks: add-history-freshness

> TDD per task: write the test, confirm it fails for the right reason, make it
> pass, then run the package gate (`uv run pytest packages/<pkg>/tests/`,
> `uv run mypy packages/<pkg>/`, `uv run ruff check packages/<pkg>/`).

- [ ] 1. Freshness query (`history/query.py`, `history_server.py`)
  - [ ] 1.1 Write the failing tests for `freshness()` (fixed clock, date-only value,
    empty index, missing file, future timestamp) and for the two new
    `history_stats` keys; confirm they fail.
  - [ ] 1.2 Add `Freshness` and `freshness()` to `history/query.py`; add the
    fields to `history_stats` in `history_server.py`; make 1.1 pass.

- [ ] 2. Budgeted sync (`history/ingest.py`)
  - [ ] 2.1 Write the failing tests with a fake clock: a budgeted run stops
    starting files and the unbudgeted next run resumes with `skipped` equal to
    the first run's writes; a mostly-unchanged corpus still processes changed
    files; `0`, `-1`, `nan` and `inf` raise `ValueError`; an unchanged corpus
    skips all and writes nothing.
  - [ ] 2.2 Add `time_budget_s`/`clock` to `sync()` and `budget_exhausted` to
    `IngestReport`; make 2.1 pass.

- [ ] 3. Sync state and lock (`history/ingest.py`)
  - [ ] 3.1 Write the failing tests with tmp DBs and events: the state is
    `running: true` before a run and final afterwards; a budgeted run records
    `budget_exhausted: true`; a budget reached at the last session records
    false; a raising adapter records an incomplete state; two distill errors
    record `error_count` 2; a clean run records false with 0; a filtered run
    records `sources: ["codex"]`; a held lock makes a non-blocking sync return
    `lock_skipped` without writes while a blocking one completes afterwards;
    an unwritable lock warns and proceeds; an unwritable initial state raises
    before any session; with `max_concurrency=3` exactly three sessions commit
    at the budget stop.
  - [ ] 3.2 Add `SyncState`, `read_sync_state`, the two state writes and the
    `flock` around a run; make 3.1 pass.
  - [ ] 3.3 Write the test for the distiller re-visit: a session indexed without
    a distiller is processed again by a sync with a stub distiller (the existing
    `_should_redistill` path); fix the manifest skip only if the test shows it
    does not.

- [ ] 4. `history sync --if-stale` (`cli/main.py`)
  - [ ] 4.1 Write the failing CLI tests with a monkeypatched sync and a fixed
    `_now()`: fresh and clean skips (sync never called, exact stdout text),
    exactly-at-threshold syncs, stale syncs, incomplete/missing/erroring/killed
    state syncs, a state with `sources` set syncs, `--source` always syncs,
    zero durations never skip a future-dated index, empty index syncs (exact
    line), `nope` exits 2 with the exact message on stderr, `' 7D '` is
    accepted.
  - [ ] 4.2 Parse the duration and gate the sync as in D3; make 4.1 pass.

- [ ] 5. Startup auto-sync (`history_server.py`)
  - [ ] 5.1 Write the failing tests: unset means no call; `1` calls `sync` once with
    the budget and `lock_nonblocking=True`; `TRUE` runs; budget `0` passes
    `None`; `abc` warns and passes 10; a raising sync still starts the server.
  - [ ] 5.2 Implement the opt-in bounded sync after the Hermes guard; make 5.1
    pass.

- [ ] 6. Documentation
  - [ ] 6.1 Extend `packages/mcp/tests/test_agent_history_mcp_docs.py` to assert
    `docs/agent-history-mcp.md` names `latest_indexed`, `staleness_days`,
    `MINTMORY_HISTORY_AUTO_SYNC` and `MINTMORY_HISTORY_SYNC_BUDGET_S` and
    contains `the budget bounds session processing, not scanning or hashing`,
    then update the doc until it passes.
