"""Failure-isolation tests for the MintMory MCP tool boundary.

These pin the ``mcp`` delta of ``fix-concurrent-store-access``: a raising tool
handler must become an MCP error result carrying the original exception's class
name and message (``<class name>: <str(exception)>``), be logged with its
traceback on ``mintmory.mcp.server``, and leave the server able to serve the
next call.  Every call goes through an in-process FastMCP client so the real
registration, worker-thread dispatch and error-result path are exercised.
"""

from __future__ import annotations

import logging
import sqlite3
import threading
from collections.abc import AsyncIterator, Iterator
from typing import Any

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError
from mintmory.core.storage import SqliteBackend
from mintmory.mcp import server

_EMPTY_STATS = {
    "total_memories": 0,
    "active": 0,
    "stale": 0,
    "archived": 0,
    "concept_links": 0,
    "memory_summaries": 0,
    "avg_usefulness_score": 0.0,
    "avg_staleness_score": 0.0,
    "top_concepts": [],
}


def _raising_store(method_name: str, error: BaseException) -> Any:
    """A store stand-in whose ``method_name`` raises ``error``."""

    class _RaisingStore:
        def __getattr__(self, name: str) -> Any:
            if name != method_name:
                raise AttributeError(name)

            def _raise(*args: Any, **kwargs: Any) -> Any:
                raise error

            return _raise

    return _RaisingStore()


def _empty_backend() -> SqliteBackend:
    backend = SqliteBackend(":memory:")
    backend.initialise()
    return backend


@pytest.fixture(autouse=True)
def _cold_store() -> Iterator[None]:
    """Give every test a cold server and close whatever store it leaves behind."""
    server._store = None
    server._scope_tenant = "global"
    try:
        yield
    finally:
        store = server._store
        if store is not None:
            close = getattr(store, "close", None)
            if close is not None:
                close()
        server._store = None
        server._scope_tenant = "global"


@pytest.fixture
async def client(tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Client[Any]]:
    monkeypatch.setenv("MINTMORY_DB", str(tmp_path / "tool-failure.db"))
    async with Client(server.mcp) as mcp_client:
        yield mcp_client


# ---------------------------------------------------------------------------
# C-be2bd7a6 — a failing call is answered and the server keeps serving
# C-c7c39460 — successful calls are unchanged
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-be2bd7a6", "C-c7c39460")
async def test_failing_search_is_answered_and_server_keeps_serving(
    client: Client[Any],
) -> None:
    server._store = _raising_store(
        "search", sqlite3.InterfaceError("bad parameter or other API misuse")
    )

    with pytest.raises(ToolError) as first:
        await client.call_tool("memory_search", {"query": "parking"})
    # The guard's own shape: the exception class name, not FastMCP's wrapper text.
    assert str(first.value) == "InterfaceError: bad parameter or other API misuse"

    backend = _empty_backend()
    server._store = backend

    second = await client.call_tool("memory_stats", {})
    assert second.data == _EMPTY_STATS

    # A third call is served by the same process; make its answer a real one.
    backend.add_memory(content="parking is available after recovery", category="fact")
    third = await client.call_tool("memory_stats", {})
    assert third.is_error is False
    assert third.data["total_memories"] == 1
    assert third.data["active"] == 1


# ---------------------------------------------------------------------------
# C-23c9feba — ten consecutive failures then a success
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-23c9feba")
async def test_ten_consecutive_failures_then_success(client: Client[Any]) -> None:
    server._store = _raising_store("search", sqlite3.InterfaceError("persistent failure"))

    for _ in range(10):
        with pytest.raises(ToolError) as caught:
            await client.call_tool("memory_search", {"query": "anything"})
        assert str(caught.value) == "InterfaceError: persistent failure"

    backend = _empty_backend()
    server._store = backend
    backend.add_memory(content="a working memory", category="fact")

    result = await client.call_tool("memory_stats", {})
    assert result.is_error is False
    assert result.data["total_memories"] == 1
    assert result.data["active"] == 1


# ---------------------------------------------------------------------------
# C-d033be56 — the failure is logged with the tool name and traceback
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-d033be56")
async def test_failure_is_logged_with_traceback(
    client: Client[Any], caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.ERROR, logger="mintmory.mcp.server")

    class _SearchRaisesInterfaceError:
        def search(self, *args: Any, **kwargs: Any) -> Any:
            raise sqlite3.InterfaceError("logged search failure")

    store: Any = _SearchRaisesInterfaceError()
    server._store = store

    with pytest.raises(ToolError):
        await client.call_tool("memory_search", {"query": "parking"})

    records = [
        record
        for record in caplog.records
        if record.name == "mintmory.mcp.server" and record.levelno == logging.ERROR
    ]
    assert records, "the guard must log on the mintmory.mcp.server logger at ERROR"
    record = records[0]
    assert "memory_search" in record.getMessage()
    assert record.exc_info is not None
    assert isinstance(record.exc_info[1], sqlite3.InterfaceError)

    text = caplog.text
    assert "InterfaceError" in text
    assert "Traceback (most recent call last)" in text
    assert 'raise sqlite3.InterfaceError("logged search failure")' in text


# ---------------------------------------------------------------------------
# C-f34425eb — a list-typed tool fails through the same guard
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-f34425eb")
async def test_non_object_tool_failure_uses_same_error_shape(client: Client[Any]) -> None:
    server._store = _raising_store("list_summaries", RuntimeError("boom"))

    with pytest.raises(ToolError) as caught:
        await client.call_tool("summary_list", {})

    message = str(caught.value)
    assert message == "RuntimeError: boom"
    lowered = message.lower()
    assert "structured content" not in lowered
    assert "output schema" not in lowered


# ---------------------------------------------------------------------------
# C-8fc5ea03 — a store that cannot be built is retried
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-8fc5ea03")
async def test_store_that_cannot_be_built_is_retried(
    client: Client[Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    def _failing_build() -> Any:
        raise RuntimeError("boom")

    monkeypatch.setattr(server, "build_storage", _failing_build)

    with pytest.raises(ToolError) as caught:
        await client.call_tool("memory_stats", {})
    assert str(caught.value) == "RuntimeError: boom"
    assert server._store is None

    backend = _empty_backend()
    monkeypatch.setattr(server, "build_storage", lambda: backend)

    result = await client.call_tool("memory_stats", {})
    assert result.data == _EMPTY_STATS

    # The retried store is real and writable, not a zero value.
    server._get_store().add_memory(content="recovered write", category="fact")
    after_add = await client.call_tool("memory_stats", {})
    assert after_add.data["total_memories"] == 1
    assert after_add.data["active"] == 1


# ---------------------------------------------------------------------------
# C-83eb5c2a — the store is built once under concurrency
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-83eb5c2a")
def test_store_is_built_once_under_concurrency(monkeypatch: pytest.MonkeyPatch) -> None:
    built: list[Any] = []
    build_lock = threading.Lock()

    def _build() -> SqliteBackend:
        store = _empty_backend()
        with build_lock:
            built.append(store)
        return store

    monkeypatch.setattr(server, "build_storage", _build)

    barrier = threading.Barrier(2)
    results: list[Any] = []
    errors: list[Exception] = []

    def worker() -> None:
        try:
            barrier.wait(timeout=5)
            results.append(server._get_store())
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=5)

    assert [thread for thread in threads if thread.is_alive()] == []
    assert errors == []
    assert len(results) == 2
    assert results[0] is not None
    assert results[0] is results[1]
    assert len(built) == 1
    assert built[0] is results[0]

    # The shared object is a working store, not a zero value: prove it with a
    # real write/read round trip on the very object both threads received.
    record = results[0].add_memory(content="built-once parking note", category="fact")
    assert record is not None
    assert record.content == "built-once parking note"
    assert results[0].get_memory(record.id) is not None


# ---------------------------------------------------------------------------
# C-9449fc50 — every registered tool is guarded before registration
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-9449fc50")
async def test_every_registered_tool_is_guarded() -> None:
    provider: Any = server.mcp.local_provider
    entries = [
        component for key, component in provider._components.items() if key.startswith("tool:")
    ]
    assert entries

    unguarded = [
        component
        for component in entries
        if getattr(getattr(component, "fn", None), "__mintmory_guarded__", False) is not True
    ]
    assert unguarded == []
