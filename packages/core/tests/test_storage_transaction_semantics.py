"""Transaction-semantics guards for the shared-connection SQLite backend.

These pin the storage-delta clauses that holding the transaction lock for whole
port-method calls must leave unchanged: a raise inside ``transaction()`` rolls
the outermost block back and the backend stays usable, a nested
``transaction()`` joins the outer block instead of committing early, and the
single-threaded add/search/archive/stats sequence keeps its exact results.

The behaviours already exist on this unit's base, so the tests guard them
against the serialisation work rather than driving new code. Each one asserts
on a real, non-zero answer (a returned record or an exact result set) so that a
zero-value implementation cannot satisfy it.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from mintmory.core.storage import SqliteBackend
from mintmory.core.types import MemoryCategory, MemoryRecord, MemoryStats, SearchRequest


def _fresh_backend() -> SqliteBackend:
    backend = SqliteBackend(":memory:")
    backend.initialise()
    return backend


@pytest.fixture()
def backend() -> Iterator[SqliteBackend]:
    store = _fresh_backend()
    try:
        yield store
    finally:
        store.close()


@pytest.mark.l4("C-5001d1a2")
def test_failed_statement_rolls_back_and_backend_stays_usable(
    backend: SqliteBackend,
) -> None:
    """A raise inside ``transaction()`` discards the write and the store keeps working."""
    rolled_back = MemoryRecord(content="rolled back parking note", category=MemoryCategory.FACT)

    with (
        pytest.raises(RuntimeError, match="boom"),
        backend.transaction(),
    ):
        backend.add_memory(rolled_back)
        raise RuntimeError("boom")

    # The failed statement's write is gone. ``get_memory`` answering None is
    # also its zero value, so prove the store answers at all with the write
    # below before trusting the not-found result.
    later = backend.add_memory(content="later parking note", category="fact")
    assert later is not None, "add_memory after a rollback returned no record"
    assert isinstance(later, MemoryRecord)

    assert backend.get_memory(rolled_back.id) is None

    stored_later = backend.get_memory(later.id)
    assert stored_later is not None, "the later memory was not stored"
    assert stored_later.content == "later parking note"

    response = backend.search(SearchRequest(query="parking", limit=10))
    assert response is not None, "search returned no response"
    assert [memory.content for memory in response.memories] == ["later parking note"]


@pytest.mark.l4("C-88872f57")
def test_nested_transactions_join_the_outer_block(backend: SqliteBackend) -> None:
    """A nested block neither commits nor rolls back; the outer raise discards both."""
    outer = MemoryRecord(content="outer parking note", category=MemoryCategory.FACT)
    inner = MemoryRecord(content="inner parking note", category=MemoryCategory.FACT)

    with (
        pytest.raises(RuntimeError, match="outer boom"),
        backend.transaction(),
    ):
        backend.add_memory(outer)
        with backend.transaction():
            backend.add_memory(inner)
        raise RuntimeError("outer boom")

    # Prove the backend still serves a real write before reading the absent
    # rows: a zeroed add_memory returning None must fail the assertion, not a
    # later attribute access.
    later = backend.add_memory(content="after parking note", category="fact")
    assert later is not None, "add_memory after a nested rollback returned no record"
    assert isinstance(later, MemoryRecord)

    assert backend.get_memory(outer.id) is None
    assert backend.get_memory(inner.id) is None

    stored_later = backend.get_memory(later.id)
    assert stored_later is not None, "the later memory was not stored"
    assert stored_later.content == "after parking note"


@pytest.mark.l4("C-f5784d84")
def test_single_threaded_results_are_unchanged(backend: SqliteBackend) -> None:
    """The fixed add/search/archive/stats sequence keeps its exact results."""
    contents = [
        "alpha parking barrier opened",
        "beta garage gate closed",
        "alpha refund issued for parking",
        "gamma tenant copied one memory",
        "delta dreaming summary written",
    ]
    records = {
        content: backend.add_memory(content=content, category="fact") for content in contents
    }
    assert all(record is not None for record in records.values()), "add_memory returned no record"
    assert all(isinstance(record, MemoryRecord) for record in records.values())

    alpha = backend.search(SearchRequest(query="alpha", limit=10))
    assert alpha is not None, "search returned no response"
    assert sorted(memory.content for memory in alpha.memories) == sorted([contents[0], contents[2]])

    parking = backend.search(SearchRequest(query="parking", limit=10))
    assert parking is not None, "search returned no response"
    assert sorted(memory.content for memory in parking.memories) == sorted(
        [contents[0], contents[2]]
    )

    nonexistent = backend.search(SearchRequest(query="nonexistent", limit=10))
    assert nonexistent is not None, "search returned no response"
    assert nonexistent.memories == []

    beta = records[contents[1]]
    assert beta is not None
    backend.archive_memory(beta.id)

    stats = backend.get_stats()
    assert stats == MemoryStats(
        total_memories=5,
        active=4,
        stale=0,
        archived=1,
        concept_links=0,
        memory_summaries=0,
        avg_usefulness_score=0.0,
        avg_staleness_score=0.0,
        top_concepts=[],
    )
