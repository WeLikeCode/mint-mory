# Tasks: fix-concurrent-store-access

> TDD per task: write the test, confirm it fails for the right reason, make it
> pass, then run the package gate (`uv run pytest packages/<pkg>/tests/`,
> `uv run mypy packages/<pkg>/`, `uv run ruff check packages/<pkg>/`).

- [x] 1. Serialise whole operations on the shared connection (`storage.py`)
  - [x] 1.1 Write `packages/core/tests/test_storage_concurrency.py` with the
    eight scenarios of the `storage` delta: the marker check over the port,
    the three stress mixes, the per-method forced interleaving, the read/wait
    and rollback interleavings, the failed statement, nested transactions and
    the single-threaded fixture. The interleaving test is the deterministic
    red one: today the search returns while the writer's transaction is open
    (or raises `sqlite3.InterfaceError`), so the `search_done.wait(0.5) is
    False` assertion fails. The stress mixes are supplementary - they may pass
    before the fix - and every wait has a timeout so a failure cannot hang the
    run.
  - [x] 1.2 Hold the transaction lock for whole port-method calls in
    `storage.py`; keep `transaction()` re-entrant with one commit or rollback at
    the outermost block; make 1.1 pass.
  - [x] 1.3 Confirm no regression: `uv run pytest packages/core/tests/`.

- [ ] 2. Tool failure isolation (`server.py`)
  - [ ] 2.1 Write `packages/mcp/tests/test_tool_failure_isolation.py` with the
    eight scenarios of the `mcp` delta (in-process FastMCP client, fake store
    via `_get_store`, `caplog`, and the structural marker check over the
    registered tool entries); confirm the failing-call scenario fails today.
  - [ ] 2.2 Add `_guarded(fn)` in `server.py`, apply it to every registered
    tool, and keep the double-checked `_get_store()`; make 2.1 pass.
  - [ ] 2.3 Confirm no regression: `uv run pytest packages/mcp/tests/`.
