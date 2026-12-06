# Design: fix-concurrent-store-access

## Context

`SqliteBackend` owns one `sqlite3.Connection` (`check_same_thread=False`) and a
re-entrant transaction lock. `transaction()` takes the lock for its whole
block, but statement execution outside `transaction()` - notably the row loads
in `_load_memories` that hybrid search calls - does not. Two MCP tool calls in
different worker threads therefore interleave statements on one connection:
one thread's implicit `BEGIN` lands inside another thread's open transaction
(`cannot start a transaction within a transaction`), or a statement is
re-prepared under another thread's cursor (`bad parameter or other API
misuse`).

## Decisions

### D1: Serialise whole logical operations on the shared connection

Keep the single connection (the backend port is built around it, and
sqlite-vec is loaded once) and hold the same re-entrant lock for a whole port
method call: every statement, every row fetch from a cursor it opens, and its
commit or rollback. A nested call in the same thread joins (the lock is
re-entrant, like `transaction()`). Reads therefore wait for another thread's
open transaction instead of interleaving with it; WAL still lets other
processes read during writes.

Rejected alternative: one connection per thread. It would keep read
parallelism, but multiplies extension loading and WAL bookkeeping, and makes
re-entrancy across nested calls harder to reason about. Read parallelism
inside one MCP process is not a measured bottleneck (search p50 is dominated by
ranking).

The serialisation is applied by a `_serialized` decorator that sets
`__mintmory_serialized__ = True` on each wrapper, so a test can derive the
method list from the port and catch a method left unprotected.

### D2: No public interface change

`StorageBackend.transaction()` keeps its signature and semantics: the
outermost block commits or rolls back once, nested blocks join it. Internal
helpers may gain a lock, but callers do not change. The Postgres backend is
untouched.

### D3: Guard at the MCP boundary, with one error shape

`_guarded(fn)` wraps every registered tool handler, and the guard is applied
**before** registration - `@mcp.tool()` sits above `@_guarded`, so what FastMCP
registers is the wrapper (see the marker in the code below).

```python
from fastmcp.exceptions import ToolError

logger = logging.getLogger("mintmory.mcp.server")

def _guarded(fn: Callable[..., Any]) -> Callable[..., Any]:
    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            logger.exception("%s failed", fn.__name__)
            raise ToolError(f"{type(exc).__name__}: {exc}") from exc
    wrapper.__mintmory_guarded__ = True
    return wrapper
```

`ToolError` is FastMCP's designed error path: the client receives an MCP error
result (`is_error` true) and the server keeps serving. A probe on fastmcp
3.4.2 showed that returning a dict from a list-typed tool is instead rejected
by output-schema validation (`RuntimeError: Invalid structured content`), while
`ToolError` is delivered intact - so the guard never returns a wrong-typed
value. Tool-specific handling (for example the tenant error mapping) stays
inside the handler and runs first. `functools.wraps` keeps the name and
signature, so registration and schemas are unchanged.

### D4: The store stays lazily built, once

`_get_store()` already double-checks under `_store_lock`; this change keeps
that and adds the failure path to the tests: a failed `build_storage()` leaves
`_store` as `None`, so the next call retries.

## Failure cases

| Case | Behaviour |
|---|---|
| A statement raises inside `transaction()` | Roll back the outermost block, re-raise (unchanged) |
| A tool handler raises | `_guarded` logs it and raises `ToolError`; the server answers with an MCP error result and continues |
| The store cannot be built on first use | `ToolError` for that call; the next call retries construction |
| Nested `transaction()` exits by exception caught by the caller | Inner block neither commits nor rolls back; outer block commits what succeeded (unchanged) |
| A cursor is iterated after its port method returns | Not possible: the lock is held until the method returns, and no cursor escapes a port method |

## Interfaces

- `StorageBackend.transaction() -> AbstractContextManager[object]` - unchanged.
- `_guarded(fn: Callable[..., Any]) -> Callable[..., Any]` - new, internal to
  `mintmory.mcp.server`; returns a callable with the same name and signature.
- `logging.getLogger("mintmory.mcp.server")` - the logger the guard reports on.

## Testing

- `packages/core/tests/test_storage_concurrency.py` - the eight scenarios of
  the `storage` delta. The per-method forced interleaving is parametrized over
  the ten named methods and is the deterministic coverage; the stress mixes fix
  their operation counts and are supplementary (they may pass before the fix).
- `packages/mcp/tests/test_tool_failure_isolation.py` - the eight scenarios of
  the `mcp` delta, through an in-process FastMCP client and `caplog`.
