"""Concurrency acceptance tests for the single-connection SQLite backend.

These pin the storage delta of ``fix-concurrent-store-access``: one
``SqliteBackend`` is shared by every MCP worker thread, so every logical port
method must serialise its statements against another thread's open transaction.

The deterministic red tests are the forced interleavings: on the unfixed
backend an unlocked read (``get_memory``, ``search_around``, ``get_stats``,
``list_memories``, ``list_notes``) completes while a writer's ``transaction()``
is still open, and a search that sees an uncommitted row fails once that
transaction rolls back.  The stress mixes are supplementary.
"""

from __future__ import annotations

import inspect
import threading
from collections.abc import Callable, Iterator

import pytest
from mintmory.core.ports import StorageBackend
from mintmory.core.storage import SqliteBackend
from mintmory.core.types import MemoryRecord, SearchAroundSpec, SearchRequest, SearchResponse


def _fresh_backend() -> SqliteBackend:
    backend = SqliteBackend(":memory:")
    backend.initialise()
    return backend


def _seed(backend: SqliteBackend, count: int = 20) -> list[str]:
    return [
        backend.add_memory(content=f"s{i:02d} parking", category="fact").id for i in range(count)
    ]


def _invoke_unlocked_read(backend: SqliteBackend, method: str, memory_id: str) -> object:
    if method == "get_memory":
        return backend.get_memory(memory_id)
    if method == "search_around":
        return backend.search_around([memory_id], SearchAroundSpec())
    if method == "get_stats":
        return backend.get_stats()
    if method == "list_memories":
        return backend.list_memories()
    if method == "list_notes":
        return backend.list_notes()
    raise AssertionError(f"unknown read method {method!r}")


@pytest.fixture()
def backend() -> Iterator[SqliteBackend]:
    store = _fresh_backend()
    try:
        yield store
    finally:
        store.close()


# ---------------------------------------------------------------------------
# Marker check over the port
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-9725d336")
def test_every_port_method_is_marked_serialised() -> None:
    """Every port method except connect/transaction carries the marker."""
    exempt = {"connect", "transaction"}
    port_methods = [
        name
        for name, member in inspect.getmembers(StorageBackend, predicate=inspect.isfunction)
        if not name.startswith("_") and name not in exempt
    ]
    assert port_methods  # sanity: the protocol really declares methods

    unmarked = [
        name
        for name in port_methods
        if getattr(getattr(SqliteBackend, name), "__mintmory_serialized__", False) is not True
    ]
    assert unmarked == []


# ---------------------------------------------------------------------------
# Per-method forced interleaving (the unlocked read paths)
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-838a9a3f")
@pytest.mark.parametrize(
    "method",
    ["get_memory", "search_around", "get_stats", "list_memories", "list_notes"],
)
def test_unlocked_read_holds_the_serialisation(backend: SqliteBackend, method: str) -> None:
    """An unlocked read may not complete while another thread's transaction is open."""
    seeded = backend.add_memory(content="parking main", category="fact")
    entered = threading.Event()
    release = threading.Event()
    done = threading.Event()
    outcome: dict[str, BaseException] = {}

    def writer() -> None:
        with backend.transaction():
            entered.set()
            release.wait(5)

    def reader() -> None:
        try:
            _invoke_unlocked_read(backend, method, seeded.id)
        except BaseException as exc:
            outcome["error"] = exc
        finally:
            done.set()

    writer_thread = threading.Thread(target=writer, daemon=True)
    reader_thread = threading.Thread(target=reader, daemon=True)
    writer_thread.start()
    try:
        assert entered.wait(5)
        reader_thread.start()
        assert done.wait(0.5) is False, f"{method} ran inside another thread's transaction"
        release.set()
        assert done.wait(5) is True, f"{method} never completed after the transaction ended"
        writer_thread.join(5)
        reader_thread.join(5)
    finally:
        release.set()
        writer_thread.join(5)
        reader_thread.join(5)
    assert outcome.get("error") is None


# ---------------------------------------------------------------------------
# A committed read waits, a rolled-back read never appears
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-199cb39f")
def test_search_waits_for_another_threads_open_transaction(
    backend: SqliteBackend, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A search must not run its row loads inside another thread's open transaction."""
    entered = threading.Event()
    release = threading.Event()
    search_done = threading.Event()
    load_depths: list[int] = []
    responses: list[SearchResponse] = []
    errors: list[BaseException] = []

    original_load = backend._load_memories

    def recording_load(ids: list[str], tenant_id: str | None = None) -> list[MemoryRecord]:
        load_depths.append(backend._tx_depth)
        return original_load(ids, tenant_id)

    monkeypatch.setattr(backend, "_load_memories", recording_load)

    def writer() -> None:
        with backend.transaction():
            backend.add_memory(content="needle parking content", category="fact")
            entered.set()
            release.wait(5)

    def reader() -> None:
        try:
            responses.append(backend.search(SearchRequest(query="needle parking", limit=5)))
        except BaseException as exc:
            errors.append(exc)
        finally:
            search_done.set()

    writer_thread = threading.Thread(target=writer, daemon=True)
    reader_thread = threading.Thread(target=reader, daemon=True)
    writer_thread.start()
    try:
        assert entered.wait(5)
        reader_thread.start()
        assert search_done.wait(0.5) is False, "search ran while the transaction was open"
        release.set()
        assert search_done.wait(5) is True, "search never returned after the commit"
        writer_thread.join(5)
        reader_thread.join(5)
    finally:
        release.set()
        writer_thread.join(5)
        reader_thread.join(5)

    assert errors == []
    assert load_depths, "search never loaded its memories"
    assert all(depth == 0 for depth in load_depths), load_depths
    assert len(responses) == 1
    assert "needle parking content" in [memory.content for memory in responses[0].memories]


@pytest.mark.l4("C-fd40c5fb")
def test_rolled_back_write_is_never_visible(backend: SqliteBackend) -> None:
    """A search never observes a row whose transaction rolls back."""
    entered = threading.Event()
    release = threading.Event()
    search_done = threading.Event()
    responses: list[SearchResponse] = []
    errors: list[BaseException] = []

    def writer() -> None:
        try:
            with backend.transaction():
                backend.add_memory(content="needle parking content", category="fact")
                entered.set()
                release.wait(5)
                raise RuntimeError("rollback")
        except RuntimeError:
            pass

    def reader() -> None:
        try:
            responses.append(backend.search(SearchRequest(query="needle parking", limit=5)))
        except BaseException as exc:
            errors.append(exc)
        finally:
            search_done.set()

    writer_thread = threading.Thread(target=writer, daemon=True)
    reader_thread = threading.Thread(target=reader, daemon=True)
    writer_thread.start()
    try:
        assert entered.wait(5)
        reader_thread.start()
        assert search_done.wait(0.5) is False, "search ran while the transaction was open"
        release.set()
        assert search_done.wait(5) is True, "search never returned after the rollback"
        writer_thread.join(5)
        reader_thread.join(5)
    finally:
        release.set()
        writer_thread.join(5)
        reader_thread.join(5)

    assert errors == []
    assert len(responses) == 1
    assert "needle parking content" not in [memory.content for memory in responses[0].memories]


# ---------------------------------------------------------------------------
# Stress mixes (supplementary: may pass before the fix)
# ---------------------------------------------------------------------------


def _run_burst(operations: list[Callable[[], object]]) -> list[BaseException]:
    """Release 8 workers together and run their 5-operation batches."""
    assert len(operations) == 40
    batches = [operations[index * 5 : (index + 1) * 5] for index in range(8)]
    barrier = threading.Barrier(len(batches))
    errors: list[BaseException] = []

    def worker(batch: list[Callable[[], object]]) -> None:
        try:
            barrier.wait(10)
            for operation in batch:
                operation()
        except BaseException as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(batch,), daemon=True) for batch in batches]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(60)
    assert not any(thread.is_alive() for thread in threads), "a stress worker hung"
    return errors


def _content_counts(backend: SqliteBackend) -> dict[str, int]:
    rows = (
        backend.connect()
        .execute("SELECT content, COUNT(*) AS count FROM memories GROUP BY content")
        .fetchall()
    )
    return {str(row["content"]): int(row["count"]) for row in rows}


def _read_operations(backend: SqliteBackend, memory_id: str) -> list[Callable[[], object]]:
    operations: list[Callable[[], object]] = []
    for _ in range(8):
        operations.extend(
            [
                lambda: backend.search(SearchRequest(query="parking", limit=5)),
                lambda: backend.get_memory(memory_id),
                lambda: backend.get_stats(),
                lambda: backend.list_memories(),
                lambda: backend.list_notes(),
            ]
        )
    return operations


def _add_operation(backend: SqliteBackend, content: str) -> Callable[[], object]:
    def operation() -> object:
        return backend.add_memory(content=content, category="fact")

    return operation


def _update_operation(backend: SqliteBackend, memory_id: str) -> Callable[[], object]:
    def operation() -> object:
        return backend.update_memory(memory_id, metadata={"touched": "1"})

    return operation


def _search_operation(backend: SqliteBackend) -> Callable[[], object]:
    def operation() -> object:
        return backend.search(SearchRequest(query="parking", limit=5))

    return operation


def _stats_operation(backend: SqliteBackend) -> Callable[[], object]:
    def operation() -> object:
        return backend.get_stats()

    return operation


def _write_operations(backend: SqliteBackend) -> list[Callable[[], object]]:
    return [_add_operation(backend, f"w{index:02d}") for index in range(40)]


def _mixed_operations(backend: SqliteBackend, ids: list[str]) -> list[Callable[[], object]]:
    operations: list[Callable[[], object]] = [
        _add_operation(backend, f"m{index:02d}") for index in range(10)
    ]
    operations.extend(_update_operation(backend, ids[index]) for index in range(10))
    operations.extend(_search_operation(backend) for _ in range(10))
    operations.extend(_stats_operation(backend) for _ in range(10))
    return operations


@pytest.mark.l4("C-49f45ecd")
def test_concurrent_port_method_mix_does_not_fail() -> None:
    """Three mixes, repeated three times on fresh seeded databases, all succeed."""
    for _repetition in range(3):
        # (a) reads only: the row count must stay at the 20 seeded rows.
        backend = _fresh_backend()
        try:
            ids = _seed(backend)
            errors = _run_burst(_read_operations(backend, ids[0]))
            assert errors == [], errors
            counts = _content_counts(backend)
            assert counts == {f"s{i:02d} parking": 1 for i in range(20)}
        finally:
            backend.close()

        # (b) 40 distinct writes: the 20 seeded rows plus w00..w39, once each.
        backend = _fresh_backend()
        try:
            _seed(backend)
            errors = _run_burst(_write_operations(backend))
            assert errors == [], errors
            counts = _content_counts(backend)
            expected = {f"s{i:02d} parking": 1 for i in range(20)}
            expected.update({f"w{i:02d}": 1 for i in range(40)})
            assert counts == expected
        finally:
            backend.close()

        # (c) mixed: 10 adds, 10 metadata updates, 10 searches and 10 stats.
        backend = _fresh_backend()
        try:
            ids = _seed(backend)
            errors = _run_burst(_mixed_operations(backend, ids))
            assert errors == [], errors
            counts = _content_counts(backend)
            expected = {f"s{i:02d} parking": 1 for i in range(20)}
            expected.update({f"m{i:02d}": 1 for i in range(10)})
            assert counts == expected
        finally:
            backend.close()
