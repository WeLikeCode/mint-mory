# Tasks: add-mcp-tool-profiles

> TDD per task: write the test, confirm it fails for the right reason, make it
> pass, then run the package gate (`uv run pytest packages/mcp/tests/`,
> `uv run mypy packages/mcp/`, `uv run ruff check packages/mcp/`).

- [ ] 1. Profile selection and registry (`server.py`)
  - [ ] 1.1 Write `packages/mcp/tests/test_tool_profiles.py` (red) with the
    `reloaded_server` fixture that restores the module afterwards, covering
    every scenario of the `mcp` delta: default 21 names; core 8 names and
    subset; core instructions (all 8 named, no hidden name, at most 900
    chars); resources and prompts; `tool_profile` in capabilities; the
    serialized payload ratio at most 0.5; the empty-store `memory_stats`
    dict; normalisation of `CORE` and `' full '`; `main()` raising
    `SystemExit(1)` for `minimal` with `mcp.run` patched and no DB created.
  - [ ] 1.2 Add `CORE_TOOL_NAMES`, `_tool_profile()`, `_register()` and
    `_instructions()`, switch every tool to `@_register`, and validate the
    profile first in `main()`; make 1.1 pass.
  - [ ] 1.3 Keep the existing `test_all_tools_registered` assertion as the
    default-profile check (do not weaken it) and run
    `uv run pytest packages/mcp/tests/`.
