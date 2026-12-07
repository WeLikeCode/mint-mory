## ADDED Requirements

### Requirement: Tool profiles bound the context a harness loads

The MCP server SHALL select the tools it registers from
`MINTMORY_MCP_TOOL_PROFILE`, stripped and lowercased (`CORE` and ` full `
are accepted):

- `full` (also the default for unset or empty) registers every tool:
  `memory_add`, `memory_get`, `memory_search`, `memory_dream`, `memory_stats`,
  `session_feedback`, `memory_archive`, `summary_list`, `summary_get`,
  `summary_jobs`, `summary_put`, `memory_note`, `notes_list`,
  `docs_changed_with`, `docs_timeline`, `image_jobs`, `image_caption_put`,
  `vision_run`, `tenant_create`, `tenant_list`, `tenant_copy`.
- `core` registers exactly: `memory_add`, `memory_get`, `memory_search`,
  `memory_stats`, `memory_archive`, `session_feedback`, `memory_note`,
  `notes_list`.

Resources and prompts SHALL be registered in both profiles with their current
text, even where that text names a tool the profile hides.
`mintmory://capabilities` SHALL include `tool_profile` with the active value.

The server instructions SHALL name only tools registered in the active profile,
SHALL name all 8 core tools in `core`, and the `core` text SHALL be at most 900
characters. The fixed core text is:

> MintMory core profile: the memory loop for LLM agents.
> SAVE: memory_add for durable facts, decisions and context (typed by category); memory_note for things the user asks you to remember.
> RECALL: memory_search (verbosity="concise" to scan, "full" for the body) and memory_get by id.
> MAINTAIN: session_feedback after a recall session keeps usefulness honest; memory_archive retires what is wrong or obsolete; memory_stats orients you; notes_list lists the user's notes.
> This profile hides summary, image, document and tenancy tools; set MINTMORY_MCP_TOOL_PROFILE=full when you need them.

The serialized `tools/list` payload - each tool's name, description and input
schema JSON-encoded, in registration order, concatenated - under `core` SHALL
be at most 50% of the payload under `full`.

The profile is read by `_tool_profile() -> str` in `mintmory.mcp.server`;
`CORE_TOOL_NAMES: Final[frozenset[str]]` holds the core set and SHALL be a
subset of the names registered under `full`. `_register(fn: Callable[..., Any])
-> Callable[..., Any]` SHALL register `_guarded(fn)` (the guard of the
concurrent-access change) when the profile includes `fn.__name__`, and SHALL
return the guarded callable. Any value other than `core` or `full` SHALL stop
the server: `main()` validates it before any store access and exits 1 with
`unknown MCP tool profile '<value>': valid values are core, full`.

#### Scenario: The default profile is unchanged

- **WHEN** the server starts with no `MINTMORY_MCP_TOOL_PROFILE`
- **THEN** the registered tool names are exactly the 21 listed for `full`, and
  the instructions are the current text

#### Scenario: The core profile is a strict subset

- **WHEN** it starts with `MINTMORY_MCP_TOOL_PROFILE=core`
- **THEN** exactly the 8 core tools are registered and every one of them is
  also in the full set

#### Scenario: Core instructions cover the profile

- **WHEN** the profile is `core`
- **THEN** all 8 core names appear in the instructions, no name outside the core
  set appears, and the text is at most 900 characters

#### Scenario: Resources and prompts survive in core

- **WHEN** the profile is `core` and resources and prompts are listed
- **THEN** `mintmory://schema`, `mintmory://capabilities` and the prompts
  `mintmory_onboard`, `mintmory_recall_before_task`, `mintmory_session_closeout`
  and `mintmory_what_cochanged_with` are present

#### Scenario: Capabilities reports the profile

- **WHEN** `mintmory://capabilities` is read under `core`
- **THEN** `tool_profile` is `core`

#### Scenario: The core payload is at most half

- **WHEN** the serialized `tools/list` payload is measured under `core` and
  under `full` (each measured after reloading the server module with the env
  set and restored afterwards)
- **THEN** the core length is at most half the full length

#### Scenario: A core tool still answers

- **WHEN** `memory_stats` is called under `core` on an empty store
- **THEN** it returns exactly `{"total_memories": 0, "active": 0, "stale": 0,
  "archived": 0, "concept_links": 0, "memory_summaries": 0,
  "avg_usefulness_score": 0.0, "avg_staleness_score": 0.0, "top_concepts": []}`

#### Scenario: Values are normalised

- **WHEN** `MINTMORY_MCP_TOOL_PROFILE` is `CORE` or ` full `
- **THEN** the profile is `core` or `full` respectively

#### Scenario: An unknown profile stops startup

- **WHEN** `MINTMORY_MCP_TOOL_PROFILE=minimal` and the reloaded module's
  `main()` runs with `mcp.run` patched to a no-op
- **THEN** it raises `SystemExit(1)`, stderr names `core` and `full`,
  `_get_store` was never called, and no database file is created - the test
  calls the reloaded module's `main()` directly (not through the CLI), so no
  CLI change is needed
