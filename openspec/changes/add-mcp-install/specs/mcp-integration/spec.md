## Purpose

Registering MintMory's MCP servers in the agent harnesses a person uses,
without hand-editing each client's config format, and without losing the
settings already there.

## ADDED Requirements

### Requirement: One command registers the MCP servers in a harness

`mintmory mcp install --client <claude-code|opencode|hermes> [--scope
user|project] [--home PATH] [--checkout PATH] [--project PATH] [--db PATH]
[--history-db PATH] [--no-history] [--allow-tools] [--dry-run] [--json]` SHALL
write a server entry named `mintmory` and, unless `--no-history`, one named
`agent-history` into the chosen client's config, using that client's shape:

| Client | File (user / project) | Section | Entry shape |
|---|---|---|---|
| `claude-code` | `<home>/.claude.json` / `<project>/.mcp.json` | `mcpServers` | `{"command": "uv", "args": ["run","--project",P,"mintmory-mcp"], "env": {"MINTMORY_DB": D}}` |
| `opencode` | `<home>/.config/opencode/opencode.jsonc` / `<project>/opencode.jsonc` | `mcp` | `{"type": "local", "command": ["uv","run","--project",P,"mintmory-mcp"], "environment": {"MINTMORY_DB": D}, "enabled": true}` |
| `hermes` | `<home>/.hermes/config.yaml` (no project scope) | `mcp_servers` | `{"command": "uv", "args": ["run","--project",P,"mintmory-mcp"], "env": {"MINTMORY_DB": D}, "enabled": true}` |

`P` is the absolute resolved `--checkout`, which must exist, be a directory
and contain a `pyproject.toml` with `[tool.uv.workspace]` (otherwise exit 2
naming the path); `D` and `H` are the absolute expanded `--db` (default
`~/.mintmory/memories.db`) and `--history-db` (default
`~/.mintmory/agent-history.db`); a literal `~` is never written.
`~` expands against the process home, never against `--home` - `--home` only
locates client config files - and a relative option value is resolved against
the current directory. `agent-history` uses `mintmory-history-mcp` and
`MINTMORY_HISTORY_DB: H`.

- `--home` defaults to `Path.home()` and is resolved at call time.
- `--project` defaults to the current directory and is only read with
  `--scope project`; it must exist and be a directory.
- `--checkout` defaults to the nearest ancestor of the current directory whose
  `pyproject.toml` contains `[tool.uv.workspace]`; when there is none the
  command exits 2.

Every other setting and server entry SHALL remain semantically identical. An
existing MintMory entry keeps every key the command does not manage: the
managed keys are `command`, `args`, `enabled`, OpenCode's `type: "local"` and
the DB key inside `env`/`environment` (`MINTMORY_DB` or
`MINTMORY_HISTORY_DB`); other entry-level keys (for example `timeout` or
`cwd`) and other environment keys (for example
`MINTMORY_MCP_TOOL_PROFILE`) are preserved. An entry or environment that is
not an object is a `ConfigError`.

A file is *empty* when it is zero bytes or whitespace only (JSON, JSONC) or when
it loads as `None` (YAML: empty, comment-only, `null` or `~`); an empty file is
treated as an empty document. A JSON/JSONC document whose text is `null` or any
other non-object is refused, and so is a comment-only JSONC file (there is no
object to insert into and its comments cannot be preserved).

Before rewriting an existing file the command SHALL write a backup
`<file>.bak-<UTC timestamp>` (with `-2`, `-3`, ... when the name exists). It
SHALL create missing parent directories, keep the mode of a replaced file (a new
file is `0600`, a backup copies the original's mode), resolve a symlink and
write through to its target, and refuse with exit 1 when the file changed
between reading and writing. Writes SHALL be atomic per file (temporary file in
the same directory, then rename), the config SHALL be written before the
settings file, and if the second write fails the command SHALL exit 1 with a
`ConfigError` naming the file that succeeded and the one that failed. Both
files SHALL be read and validated before either is written: a read, parse or
shape error of either file aborts with nothing written.

#### Scenario: A missing config is created with both servers

- **WHEN** `mintmory mcp install --client claude-code --home <tmp>` runs and `~/.claude.json` does not exist
- **THEN** the file contains exactly the two entries in the shape above (with `P`, `D` and `H` resolved), both reported `added`, and no backup exists

#### Scenario: Existing servers and settings are preserved

- **WHEN** the config already has three other servers and unrelated top-level keys
- **THEN** after install every other server and key is semantically identical, and only the two MintMory entries are new

#### Scenario: A second run changes nothing

- **WHEN** the same command runs twice
- **THEN** the second run exits 0, reports both servers `unchanged`, and the file bytes and mtime are identical

#### Scenario: A stale entry is updated in place

- **WHEN** the `mintmory` entry exists with a different command
- **THEN** it is replaced by the current shape, reported `updated`, and other entries are untouched

#### Scenario: Unmanaged environment keys survive an update

- **WHEN** the existing `mintmory` entry has `MINTMORY_MCP_TOOL_PROFILE: core` and a stale command
- **THEN** after install the entry has the current command and still has `MINTMORY_MCP_TOOL_PROFILE: core`

#### Scenario: --no-history writes only the working-memory server

- **WHEN** `--no-history` is passed and an `agent-history` entry already exists
- **THEN** only `mintmory` is written, and the existing `agent-history` entry is untouched

#### Scenario: OpenCode comments survive

- **WHEN** the OpenCode fixture contains `//` and `/* */` comments around existing settings and a stale `mintmory` entry
- **THEN** every comment outside the two MintMory entries is still present after install, and the file parses to the expected config (a comment inside a replaced entry may be lost)

#### Scenario: OpenCode comments survive when the section is created

- **WHEN** the OpenCode file has comments but no `mcp` key
- **THEN** the section is created with both entries, every comment is still present, and the file parses

#### Scenario: OpenCode comments survive in an empty section

- **WHEN** the file has `"mcp": {}` surrounded by comments
- **THEN** both entries are inserted with no trailing comma, the comments are still present, and the file parses

#### Scenario: OpenCode comments survive beside other servers

- **WHEN** the `mcp` section already holds another server and the file has comments
- **THEN** the two entries are inserted before it with correct comma placement (no trailing comma), the other server is unchanged, the comments are still present, and the file parses

#### Scenario: The OpenCode entry has its local shape

- **WHEN** OpenCode installs on a fresh config
- **THEN** the entry is `{"type": "local", "command": [...], "environment": {...}, "enabled": true}`

#### Scenario: Invalid JSONC is left alone

- **WHEN** the OpenCode file is not parseable after comments are stripped
- **THEN** it exits 1, names the file, and the file bytes are unchanged

#### Scenario: A trailing comma is rejected

- **WHEN** the OpenCode file has a trailing comma before a closing brace
- **THEN** it exits 1 and the file is unchanged (only comments are tolerated)

#### Scenario: The Hermes entry has its shape

- **WHEN** Hermes installs on a fresh config
- **THEN** `mcp_servers` holds both entries with `command`, `args`, `env` and `enabled: true`

#### Scenario: Hermes updates a stale entry

- **WHEN** the Hermes `mintmory` entry exists with an old command
- **THEN** it is replaced and unrelated YAML keys are unchanged

#### Scenario: Invalid YAML is left alone

- **WHEN** the Hermes file does not parse
- **THEN** it exits 1, names the file, and the file bytes are unchanged

#### Scenario: An absent section or empty file is created

- **WHEN** the config has no `mcpServers`/`mcp`/`mcp_servers` section, or the file is empty (an empty YAML document loads as null)
- **THEN** the section is created with the two entries and nothing else changes

#### Scenario: A non-object document is refused

- **WHEN** the parsed document or the target section is `null`, a list, or a string (including a JSON file whose text is `null`)
- **THEN** it exits 1 with a message naming the file, and nothing is written

#### Scenario: A file changed while installing is refused

- **WHEN** the config is modified between the read and the write
- **THEN** it exits 1, writes nothing, and the file keeps the other writer's content

#### Scenario: Mode and symlinks are kept

- **WHEN** the config is a symlink to a `0600` file
- **THEN** after install the symlink still points at the same target, the target is `0600`, and the backup has the same mode

#### Scenario: Missing parent directories are created

- **WHEN** `<home>/.config/opencode/` does not exist
- **THEN** the install creates it and writes the file

#### Scenario: A partial install is reported

- **WHEN** the settings file's directory is read-only (`0500`), so the settings write fails after the config was written
- **THEN** it exits 1 with a `ConfigError` naming both files, and the config contains the installed entries

#### Scenario: A settings read error aborts before the config write

- **WHEN** the settings path is a directory or its JSON is invalid
- **THEN** it exits 1 and the config file is unchanged

#### Scenario: Dry run writes nothing

- **WHEN** `--dry-run` is passed
- **THEN** no file is created or modified, no backup is written, the planned entry objects are printed, and with `--json` the object carries `"dry_run": true` and `"planned"` with both entries

#### Scenario: An unknown client lists the supported ones

- **WHEN** `--client cursor` is passed
- **THEN** it exits 2 with a message naming `claude-code`, `opencode` and `hermes`

#### Scenario: Project scope is refused for Hermes

- **WHEN** `--client hermes --scope project` is passed
- **THEN** it exits 2 with a message that Hermes has only user scope

#### Scenario: A missing project directory is refused

- **WHEN** `--scope project --project <missing>` is passed
- **THEN** it exits 2 naming the path

#### Scenario: Project scope defaults to the current directory

- **WHEN** `--scope project` is passed without `--project`
- **THEN** the target is the current directory

#### Scenario: No checkout is found

- **WHEN** neither `--checkout` nor a workspace root above the current directory exists
- **THEN** it exits 2 with a message naming `--checkout`

### Requirement: Tool permission entries can be installed for Claude Code

With `--client claude-code --allow-tools`, the command SHALL append the
permission entries of the servers being installed - `mcp__mintmory__*`, and
`mcp__agent-history__*` only unless `--no-history` - to `permissions.allow` in
the settings file for the chosen scope (`<home>/.claude/settings.json` for user,
`<project>/.claude/settings.json` for project), keeping existing entries in
their order and adding no duplicate. A missing settings file, `permissions`
key or `allow` list SHALL be created; an `allow` that is not a list SHALL exit
1. For any other client `--allow-tools` SHALL exit 2 naming `claude-code`.

#### Scenario: The allow entries are added after existing ones

- **WHEN** settings contain `{"permissions": {"allow": ["Bash(git:*)"]}}`
- **THEN** after install `allow` is `["Bash(git:*)", "mcp__mintmory__*", "mcp__agent-history__*"]`

#### Scenario: Existing allow entries are not duplicated

- **WHEN** `mcp__mintmory__*` is already allowed
- **THEN** it appears once, `mcp__agent-history__*` is appended, and nothing else changes

#### Scenario: --no-history grants only the working-memory permission

- **WHEN** `--allow-tools --no-history` is passed
- **THEN** only `mcp__mintmory__*` is added

#### Scenario: A missing settings file is created

- **WHEN** the settings file does not exist
- **THEN** it is created as `{"permissions": {"allow": [...]}}`

#### Scenario: An allow value that is not a list is refused

- **WHEN** `permissions.allow` is a string
- **THEN** it exits 1 and no file is written

#### Scenario: An invalid settings file is left alone

- **WHEN** the settings file is not valid JSON
- **THEN** it exits 1 and neither file is written

#### Scenario: Other clients refuse --allow-tools

- **WHEN** `--client opencode --allow-tools` is passed
- **THEN** it exits 2 with a message naming `claude-code`

### Requirement: The install result is machine-readable

With `--json`, the command SHALL print one object with `client`, `scope`,
`config_path`, `dry_run`, `servers` (an object mapping each server name to
`added|updated|unchanged`), `permissions_added` (a list; planned entries in a
dry run) and, in a dry run only, `planned` (the entry objects). Without
`--json` it SHALL print the config path, each server's status, the planned
entries in a dry run, and a restart hint.

#### Scenario: JSON reports each server's status

- **WHEN** the command runs with `--json` on a fresh config
- **THEN** the object has those keys, `servers` maps both names to `added`, and `permissions_added` is `[]`

#### Scenario: A second JSON run reports unchanged

- **WHEN** it runs twice with `--json`
- **THEN** the second object maps both servers to `unchanged`

#### Scenario: The integration docs show the install command

- **WHEN** `docs/agent-history-mcp.md` is read
- **THEN** it contains `mintmory mcp install` and the client names
  `claude-code`, `opencode` and `hermes`
