## ADDED Requirements

### Requirement: Freshness is reported with the history index

`history_stats` SHALL include `latest_indexed` (ISO-8601 timestamp of the
newest indexed session summary, or null when the index is empty) and
`staleness_days` (whole days since `latest_indexed`, floored, 0 for a future
timestamp, null when the index is empty). All existing keys and values SHALL be
unchanged, and when both `latest` and `latest_indexed` exist
`latest == latest_indexed[:10]`.

`latest_indexed` is `max(valid_from)` over the non-archived `session_summary`
rows - the same rows and column `_aggregate_stats` already uses for `latest` -
returned as an aware UTC datetime (`Freshness.latest_indexed: datetime`);
`history_stats` emits its ISO-8601 form with an offset
(`2026-06-21T10:00:00+00:00`) while `latest` stays date-only, so
`latest == latest_indexed.date().isoformat()`. `staleness_days` compares it
with `now` (aware UTC): stored values are naive UTC and are attached to UTC, a
date-only value is midnight UTC.

The core helper is
`freshness(db_path: str = DEFAULT_HISTORY_DB, *, now: datetime | None = None)
-> Freshness` in `mintmory.core.history.query`, where
`Freshness` has `latest_indexed: datetime | None` and
`staleness_days: int | None`, and `now` defaults to `datetime.now(UTC)`.

#### Scenario: Staleness is exact on a fixed clock

- **WHEN** `freshness(now=2026-12-06T12:00:00Z)` reads an index whose newest session is 2026-06-21T10:00:00Z
- **THEN** `latest_indexed` is `2026-06-21T10:00:00+00:00` and `staleness_days` is 168

#### Scenario: A date-only stored value counts from midnight UTC

- **WHEN** the newest `valid_from` is the date `2026-06-21` and `now` is 2026-12-06T12:00:00Z
- **THEN** `staleness_days` is 168

#### Scenario: An empty index reports null

- **WHEN** `freshness()` reads a history DB with no session summaries
- **THEN** `latest_indexed` is null and `staleness_days` is null

#### Scenario: A missing database reports null without creating it

- **WHEN** `freshness()` is given a path that does not exist
- **THEN** it returns nulls and the file still does not exist

#### Scenario: A future timestamp is not negative

- **WHEN** the newest session is dated one day after `now`
- **THEN** `staleness_days` is 0

#### Scenario: Existing statistics keys are kept

- **WHEN** `history_stats` runs on a populated index
- **THEN** `total_sessions`, `total_segments`, `by_collection`, `by_kind`,
  `earliest` and `latest` have the same values as before this change, and the
  two new keys are added

#### Scenario: The integration docs describe freshness and auto-sync

- **WHEN** `docs/agent-history-mcp.md` is read
- **THEN** it names `latest_indexed`, `staleness_days`,
  `MINTMORY_HISTORY_AUTO_SYNC` and `MINTMORY_HISTORY_SYNC_BUDGET_S`, and
  contains the sentence `the budget bounds session processing, not scanning or hashing`

### Requirement: Sync can be skipped when the index is fresh

`mintmory history sync` SHALL accept `--if-stale <duration>`, where the
duration is `^\s*(\d+)\s*([hd])\s*$` case-insensitive (`24h`, `7d`). It SHALL
skip the scan only when all of these hold: the index has a `latest_indexed`,
its age is strictly less than the duration, no `--source` filter was given,
and the sync state exists, is not `running`, has `budget_exhausted` false,
`error_count` 0 and `sources` null (its last run covered every source). A
duration of zero (`0h` or `0d`) SHALL never skip, even when the age is
negative. Otherwise it
SHALL run the same sync as `history sync`.

On a skip it SHALL print to stdout
`index is fresh: latest indexed <ISO> (<n> days ago); nothing to sync` (n is
`staleness_days`), and before running it SHALL print
`index is stale: latest indexed <ISO> (<n> days ago); syncing` - or
`index is stale: no indexed sessions; syncing` when there is no
`latest_indexed` - then the sync report. An unparsable duration SHALL exit 2
with `invalid duration '<value>': use <n>h or <n>d (for example 24h or 7d)` on
stderr.

The CLI reads the clock through `_now() -> datetime` in `mintmory.cli.main`
(aware UTC) so a test can fix it.

#### Scenario: A fresh index is not scanned

- **WHEN** `history sync --if-stale 24h` runs against an index whose newest session is one hour old and whose last run was clean
- **THEN** it exits 0, prints the freshness, and the sync function is never called

#### Scenario: Exactly at the threshold syncs

- **WHEN** the index is exactly 24 hours old and `--if-stale 24h` is given
- **THEN** the sync runs

#### Scenario: A stale index syncs

- **WHEN** `--if-stale 24h` runs against an index 168 days old
- **THEN** it runs the same sync as `history sync` and prints the report

#### Scenario: An incomplete last run syncs even when the index is fresh

- **WHEN** the newest session is one hour old but the sync state says `budget_exhausted: true`
- **THEN** the sync runs

#### Scenario: A missing sync state is not trusted

- **WHEN** the newest session is one hour old and no sync state file exists
- **THEN** the sync runs

#### Scenario: A recorded error means sync

- **WHEN** the newest session is one hour old and the sync state has `error_count: 1`
- **THEN** the sync runs

#### Scenario: A killed run means sync

- **WHEN** the state file was left with `running: true` (a process died mid-run)
- **THEN** `read_sync_state(...).running` is true and `--if-stale` runs the sync

#### Scenario: A source filter always syncs

- **WHEN** `--source codex --if-stale 24h` runs against a fresh index
- **THEN** the sync runs for Codex

#### Scenario: An empty index counts as stale

- **WHEN** `--if-stale 7d` runs against an empty history DB
- **THEN** the sync runs

#### Scenario: An invalid duration is refused

- **WHEN** `history sync --if-stale nope` runs
- **THEN** it exits 2 with `invalid duration 'nope': use <n>h or <n>d (for example 24h or 7d)`

#### Scenario: Uppercase and surrounding spaces are accepted

- **WHEN** `--if-stale ' 7D '` runs
- **THEN** the threshold is seven days

### Requirement: A sync can be bounded, locked and resumed

`sync(db_path: str = DEFAULT_HISTORY_DB, sources: list[str] | None = None, *,
seg_settings: Any = None, distiller: Any = None, budget: LLMBudget | None =
None, llm_only_since: datetime | None = None, max_concurrency: int = 1,
time_budget_s: float | None = None, clock: Callable[[], float] =
time.monotonic, lock_nonblocking: bool = False) -> IngestReport`.

- `time_budget_s` SHALL be `None` (unlimited) or a finite number greater than
  zero; `0`, a negative value, `nan` and `inf` SHALL raise `ValueError` before
  the lock is taken or any state is written.
- Sessions SHALL be dispatched in batches of at most `max_concurrency` (one at
  a time when it is 1). After each batch completes, the durations measured with
  `clock` around each prepared session are added to `work_elapsed`. The next
  batch is collected from the sessions that still need work; when it is
  non-empty and `work_elapsed >= time_budget_s` the run SHALL stop before
  preparing it, set `IngestReport.budget_exhausted = True` (new field, default
  `False`) and stop walking the sources. A run whose last session ends exactly
  at the budget, with nothing left to prepare, SHALL report
  `budget_exhausted: false`. Walking and manifest-skipping files do not count
  towards `work_elapsed`, so a large unchanged corpus cannot starve new
  sessions. A file already started SHALL finish. Source discovery and hashing
  of a started file are not bounded.
- The run SHALL hold an exclusive `fcntl.flock` on `<db>.sync.lock` for its
  duration. By default it waits for the lock (two syncs serialise, no duplicate
  sessions). With `lock_nonblocking=True` it SHALL return at once with
  `IngestReport.lock_skipped = True` (new field, default `False`) and write
  nothing when the lock is held.
- The run SHALL record its state in `<db>.sync-state.json`, readable by
  `read_sync_state(db_path: str) -> SyncState | None` with
  `SyncState(running: bool, last_run_finished_at: datetime | None,
  budget_exhausted: bool, error_count: int, sources: list[str] | None)`.
  `read_sync_state` returns `None` for an absent file, malformed JSON or a
  `schema` other than 1. A run that executes SHALL write
  `{"schema": 1, "running": true, "last_run_finished_at": null,
  "budget_exhausted": false, "error_count": 0, "sources": <sources or null>}`
  before processing and replace it at the end with `running: false`, the
  finish time, `budget_exhausted`, `error_count` and `sources` - also when it
  raises (then `budget_exhausted` is true and `error_count` is at least 1) and
  also for a run with a `sources` filter, whose `sources` is that list.
  `error_count` is `IngestReport.errors` at the end of the run (the
  distill-phase exception count), or `max(1, errors)` when the run raises. A
  process killed mid-run therefore leaves `running: true`. If the lock file
  cannot be opened or locked, the run SHALL log a warning and proceed
  unlocked. If the initial state write fails, the run SHALL raise that
  `OSError` before processing any session. If only the final state write
  fails, it SHALL be logged and SHALL not mask the run's own exception or
  outcome.
- A sync without a distiller stores `distiller_version` 1; a later sync with a
  distiller targets 2, so the existing `_should_redistill` re-visits those
  sessions instead of skipping them forever.

#### Scenario: The budget stops the run and the next run resumes

- **WHEN** run 1 uses a fake clock that advances one second per prepared session and `time_budget_s=5` over 12 changed fixture sessions, and run 2 uses `time_budget_s=None`
- **THEN** run 1 processes exactly 5 sessions with `budget_exhausted` true, run 2 skips exactly the sessions run 1 wrote and processes the rest, and each of the 12 sessions is indexed exactly once

#### Scenario: Concurrency stays within its cap at the budget stop

- **WHEN** `max_concurrency=3`, 9 changed sessions prepare, the fake clock reports exactly one second per prepared session and `time_budget_s=2`
- **THEN** the first batch of three is committed, no second batch starts, and `budget_exhausted` is true

#### Scenario: A budget reached at the last session is not exhaustion

- **WHEN** 5 changed sessions prepare with one second each and `time_budget_s=5`
- **THEN** all 5 are committed and `budget_exhausted` is false

#### Scenario: An unwritable lock proceeds unlocked

- **WHEN** the lock path is a directory, so `flock` raises `OSError`
- **THEN** the run logs a warning, processes the sessions and does not raise

#### Scenario: An unwritable initial state stops the run

- **WHEN** the state path is a directory, so the initial write fails
- **THEN** the run raises `OSError` and no session is written

#### Scenario: The stale line is exact

- **WHEN** `--if-stale 24h` runs against an index 168 days old with a fixed `_now()`
- **THEN** stdout starts with `index is stale: latest indexed <ISO> (168 days ago); syncing`

#### Scenario: The empty index line is exact

- **WHEN** `--if-stale 24h` runs against an empty history DB
- **THEN** stdout starts with `index is stale: no indexed sessions; syncing` and the sync runs

#### Scenario: No budget means today's behaviour

- **WHEN** `time_budget_s=None` runs over the same fixtures
- **THEN** all 12 are processed and `budget_exhausted` is false

#### Scenario: Invalid budgets are refused

- **WHEN** `time_budget_s` is `0`, `-1`, `nan` or `inf`
- **THEN** `sync` raises `ValueError`

#### Scenario: A held lock is skipped, not waited for

- **WHEN** one sync holds the lock (it waits on an event) and a second runs with `lock_nonblocking=True`
- **THEN** the second returns immediately with `lock_skipped` true and writes nothing; after the first finishes, a blocking sync completes

#### Scenario: Nothing changed costs nothing

- **WHEN** a sync runs twice with no source changes
- **THEN** the second report has `skipped` equal to `scanned`, writes no session, and `budget_exhausted` is false

#### Scenario: The sync state records an incomplete run

- **WHEN** a budgeted run stops early
- **THEN** `read_sync_state(db_path)` has `running` false and `budget_exhausted` true, and after a clean run it has `budget_exhausted` false with `error_count` 0

#### Scenario: A raising run still records an incomplete state

- **WHEN** a source adapter raises during a run
- **THEN** the exception propagates, and the state has `running` false, `budget_exhausted` true and `error_count` at least 1

#### Scenario: Distill errors are recorded

- **WHEN** a run completes with two sessions whose distill phase raised (`IngestReport.errors == 2`)
- **THEN** the state has `error_count` 2 and `--if-stale` syncs on the next call

#### Scenario: A filtered run marks the state partial

- **WHEN** a full run ends cleanly and then `--source codex` runs
- **THEN** the state has `sources: ["codex"]`, and the next `--if-stale 24h` runs the full sync

#### Scenario: Zero hours never skips

- **WHEN** the newest session is dated a day in the future and `--if-stale 0h` is given
- **THEN** the sync runs

#### Scenario: Skipped files do not consume the budget

- **WHEN** 100 unchanged files and then 6 changed files are walked with a fake clock advancing one second per file visited and one second per prepared session, and `time_budget_s=3`
- **THEN** exactly three changed sessions are processed and `budget_exhausted` is true

#### Scenario: A later distiller re-visits auto-synced sessions

- **WHEN** a session was indexed without a distiller and the next sync runs with a stub distiller
- **THEN** that session is processed again rather than skipped by the manifest

### Requirement: The history MCP server can sync at startup within a budget

The history MCP server SHALL run `sync(..., time_budget_s=<budget>,
lock_nonblocking=True)` before serving when `MINTMORY_HISTORY_AUTO_SYNC`,
stripped and lowercased, is `1` or `true`; any other value or an unset variable
means no sync. The budget comes from `MINTMORY_HISTORY_SYNC_BUDGET_S`: an
integer number of seconds, default 10, where `0` means `None` (unlimited) and a
negative or unparsable value logs a warning and uses 10. The report SHALL be
logged to stderr. Any exception from `sync` SHALL be logged and SHALL NOT stop
the server.

#### Scenario: Auto-sync is off by default

- **WHEN** the history server starts with `MINTMORY_HISTORY_AUTO_SYNC` unset
- **THEN** `sync` is never called

#### Scenario: Auto-sync runs once with the configured budget

- **WHEN** it starts with `MINTMORY_HISTORY_AUTO_SYNC=1` and `MINTMORY_HISTORY_SYNC_BUDGET_S=5`
- **THEN** `sync` is called once with the server's history DB path, `time_budget_s=5` and `lock_nonblocking=True`

#### Scenario: True in any case enables it

- **WHEN** `MINTMORY_HISTORY_AUTO_SYNC=TRUE`
- **THEN** the sync runs

#### Scenario: Zero means unlimited

- **WHEN** `MINTMORY_HISTORY_SYNC_BUDGET_S=0`
- **THEN** `sync` is called with `time_budget_s=None`

#### Scenario: A failing sync does not stop the server

- **WHEN** the startup sync raises
- **THEN** the server starts, stderr contains the error, and `history_stats` answers

#### Scenario: A bad budget falls back to the default

- **WHEN** `MINTMORY_HISTORY_SYNC_BUDGET_S=abc` and auto-sync is on
- **THEN** stderr has a warning and `sync` is called with `time_budget_s=10`
