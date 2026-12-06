## ADDED Requirements

### Requirement: Concurrent access through one SQLite backend

`SqliteBackend` SHALL serve concurrent calls from several threads of one
process without raising `sqlite3` errors. Each logical operation (one call of a port
method, with every statement it issues, every row it iterates and its commit or
rollback) SHALL be serialised against every other thread's operation on the
shared connection: no statement of one thread runs while another thread holds
an uncommitted transaction on it. A write committed by one thread SHALL be
visible to a later read from any thread.

Every public method of `SqliteBackend` that implements a `StorageBackend` port
method SHALL hold that serialisation for its whole call and SHALL carry the
marker `__mintmory_serialized__ = True` set by a decorator. Only `connect` and
`transaction` are exempt (they acquire the connection and the lock); `ping`,
`close` and `initialise` hold the lock too, so `close` waits for an in-flight
operation and then closes. A test SHALL derive the method list from
`StorageBackend` and fail on any unmarked implementation.

#### Scenario: Concurrent port-method mix does not fail

- **WHEN** on a fresh `SqliteBackend` seeded with 20 memories (`s00`..`s19`, each
  containing `parking`), 8 workers released together by a `threading.Barrier`
  run 40 operations in each mix, repeated three times - (a) reads: 8 each of
  `search(SearchRequest(query="parking", limit=5))`, `get_memory(<s00 id>)`,
  `get_stats()`, `list_memories()`, `list_notes()`; (b) writes: 40
  `add_memory` of distinct contents `w00`..`w39`; (c) mixed: 10 `add_memory`
  (`m00`..`m09`), 10 `update_memory(<seeded id>, metadata={"touched": "1"})`,
  10 searches and 10 `get_stats()`
- **THEN** no call raises, and a direct SQL count over the `memories` table
  shows: (a) still 20 rows, each seeded content once; (b) 20 + 40 rows with
  `w00`..`w39` once each; (c) 20 + 10 rows with each seeded content unchanged
  and `m00`..`m09` once each

#### Scenario: Every port method is marked as serialised

- **WHEN** the test iterates the public callables defined by `StorageBackend`
  and looks up `SqliteBackend`'s implementation of each
- **THEN** every one carries `__mintmory_serialized__ = True`, except
  `connect` and `transaction`

#### Scenario: Every port method holds the serialisation

- **WHEN** for each method in this table a writer thread holds an open
  `transaction()` and a second thread calls the method with the given
  arguments: `add_memory(<new record>)`, `get_memory(<id>)`,
  `update_memory(<id>, metadata={"k": "v"})`, `archive_memory(<id>)`,
  `search(SearchRequest(query="parking"))`,
  `search_around([<id>], SearchAroundSpec())`, `get_stats()`,
  `list_memories()`, `list_notes()`, `apply_feedback(<id>, useful=True,
  stale=False)`
- **THEN** each second call does not complete within 0.5 s, and completes
  within 5 s after the writer's transaction ends

#### Scenario: A read waits for another thread's open transaction

- **WHEN** a writer thread opens `transaction()`, inserts a memory, signals
  `entered`, and waits on `release`; a reader thread searches for that content
  and signals `search_done` when it returns; the test asserts
  `search_done.wait(0.5)` is false, sets `release`, and waits
  `search_done.wait(5)`
- **THEN** the search did not run while the transaction was open, it returns
  after the commit and includes the memory, and it raised nothing

#### Scenario: A rolled-back write is never visible

- **WHEN** the same sequence runs but the writer rolls back instead of
  committing
- **THEN** the search returns after the rollback and does not include the
  memory

#### Scenario: A failed statement rolls back and the backend stays usable

- **WHEN** a `transaction()` block writes one memory and then raises
- **THEN** the exception propagates, the written memory is absent afterwards, a
  following `add_memory` succeeds, and a `search` sees only the later memory

#### Scenario: Nested transactions still join the outer block

- **WHEN** an outer `transaction()` block writes a memory, a nested
  `transaction()` block writes another and exits, and the outer block then
  raises
- **THEN** neither memory is committed, and the backend serves the next call

#### Scenario: Single-threaded results are unchanged

- **WHEN** a fresh database runs this exact sequence: add five memories with
  contents `alpha parking barrier opened`, `beta garage gate closed`,
  `alpha refund issued for parking`, `gamma tenant copied one memory`,
  `delta dreaming summary written` (all category `fact`); search `alpha`;
  search `parking`; search `nonexistent`; archive the `beta` memory;
  `get_stats()`
- **THEN** the `alpha` search returns exactly the two contents containing it,
  `parking` returns the same two, `nonexistent` returns `[]`, and the stats
  equal `MemoryStats(total_memories=5, active=4, stale=0, archived=1,
  concept_links=0, memory_summaries=0, avg_usefulness_score=0.0,
  avg_staleness_score=0.0, top_concepts=[])`
