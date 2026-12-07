# Design: add-mcp-tool-profiles

## Context

`server.py` registers every tool at import time, and builds the `FastMCP`
instance with one long `instructions` string. The measured `tools/list`
payload is 15,106 characters for 21 tools (+1,426 characters of instructions).
Profiles must change what is registered, per process, without removing any
tool from the code and without changing the default. This change is built on
`fix-concurrent-store-access`, which introduces `_guarded(fn)`.

## Decisions

### D1: Env-selected profile, validated at startup

`_tool_profile() -> str` returns
`os.environ.get("MINTMORY_MCP_TOOL_PROFILE", "full").strip().lower() or "full"`.
`main()` validates it against `{"core", "full"}` **before** the store or
tenant bootstrap and exits 1 with
`unknown MCP tool profile 'minimal': valid values are core, full`.
Importing the module never raises: with an invalid value `_register` behaves
as `core` (only core names register) and `_instructions` returns the core text;
`main()` is what refuses to serve.

### D2: One registration helper, one source of truth for the set

`CORE_TOOL_NAMES: Final[frozenset[str]]` lists the 8 core tools.
`_register(fn)` applies `_guarded(fn)` first, then calls
`mcp.tool()(guarded)` when `_tool_profile() == "full"` or
`fn.__name__ in CORE_TOOL_NAMES`, and returns the guarded callable. Every tool
uses `@_register` instead of `@mcp.tool()`, so a forgotten tool fails the set
test. The full set is not a second constant: the tests take it from the default
profile's listing and compare it to the 21 literal names, and assert
`CORE_TOOL_NAMES` is a subset.

### D3: Instructions are fixed per profile

`_instructions(profile: str) -> str` returns the current text for `full`
(byte-identical) and the fixed core text of the spec for `core`. The core text
names all 8 core tools, no hidden one, and is at most 900 characters.

### D4: Resources and prompts are never filtered

They are fetched on demand, not loaded into context, so they cost nothing at
startup and stay in both profiles with their current text - even where a prompt
mentions a tool the profile hides. `mintmory://capabilities` gains
`tool_profile` so a client can see which profile answered.

## Failure cases

| Case | Behaviour |
|---|---|
| Unknown profile value | exit 1 from `main()`, message lists `core` and `full`, no DB opened |
| Empty string or whitespace | treated as `full` |
| A core name missing from the full registry | the subset test fails (registry drift) |
| Core instructions missing a core name, naming a hidden one, or over 900 chars | the instructions test fails |
| Serialized core payload over half the full payload | the ratio test fails |

## Interfaces

```python
CORE_TOOL_NAMES: Final[frozenset[str]] = frozenset({...8 names...})

def _tool_profile() -> str: ...
def _instructions(profile: str) -> str: ...
def _register(fn: Callable[..., Any]) -> Callable[..., Any]: ...
```

## Testing

`packages/mcp/tests/test_tool_profiles.py` defines a `reloaded_server` fixture:
it sets the env with `monkeypatch.setenv`, reloads `mintmory.mcp.server` with
`importlib.reload`, yields the module, then reloads it again with the env
restored in `finally`, so no later test inherits `core`. The exit-1 scenario calls the reloaded module's `main()` directly with
`mcp.run` patched to a no-op - never through the CLI, which may hold a stale
module reference after a reload - and asserts `SystemExit(1)`, the message and
that `_get_store` was not called.
