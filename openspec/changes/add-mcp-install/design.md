# Design: add-mcp-install

## Context

Each harness has its own MCP config format and location, and three are in use
on this machine:

- Claude Code: JSON at `~/.claude.json` (user) or `<project>/.mcp.json`,
  section `mcpServers`, entry `{command, args, env}`; permissions in
  `~/.claude/settings.json` (or `<project>/.claude/settings.json`) as
  `permissions.allow` (the local file currently holds exactly
  `["mcp__mintmory__*"]`, added by hand).
- OpenCode: JSONC at `~/.config/opencode/opencode.jsonc` (user) or
  `<project>/opencode.jsonc`, section `mcp`, entry
  `{type: "local", command: [..], environment: {..}, enabled: true}`.
- Hermes: YAML at `~/.hermes/config.yaml`, section `mcp_servers`, entry
  `{command, args, env, enabled}`.

## Decisions

### D1: A client registry, one writer per format

`mintmory/cli/mcp_install.py` holds `CLIENTS: dict[str, ClientSpec]`.
`ClientSpec` names the config path per scope as a function of
`(home, project)` (built at call time, never at import), the section key, the
entry builder and the format (`json` | `jsonc` | `yaml`). Adding a client is one
registry entry plus fixtures.

### D2: Two different path concepts, never conflated

- `--checkout`: the MintMory source tree that `uv run --project P` points at.
  Default: the nearest ancestor of the current directory whose
  `pyproject.toml` contains `[tool.uv.workspace]`; none found is exit 2.
- `--project`: the target repository for project-scope config paths. Default:
  the current directory; must exist and be a directory.

`--home` defaults to `Path.home()` evaluated at call time. All four are
resolved to absolute paths; DB paths are expanded against the **process**
home (never `--home`) and written absolute in the entries (a harness does not
expand `~` in `env`). `--checkout` is validated - existing, a directory, with a
`pyproject.toml` containing `[tool.uv.workspace]` - and an invalid one is a
`UsageError` naming the path.

### D3: JSON files are edited as documents

Claude Code's JSON is loaded, only the `mintmory`/`agent-history` keys of the
target section are replaced, and the document is dumped with `indent=2` and a
trailing newline. Other keys are untouched by construction. A document or
section that is not an object is a `ConfigError`.

### D4: JSONC keeps its comments by editing spans

OpenCode's file has comments a JSON round-trip would destroy:

1. validate by stripping comments and parsing (trailing commas are rejected);
2. locate the value span of `"mintmory"` / `"agent-history"` inside the target
   object with a string-aware scanner (quotes and escapes are tracked, so `//`
   inside a string is not a comment);
3. replace that span, or insert a formatted entry after the section's opening
   brace when absent.

Insertion never rewrites existing text: an absent `mcp` section is added after
the last top-level entry (or as the only key), an empty section gets the
entries with no trailing comma, and a section holding other servers gets the
two entries first, each followed by a comma. Comments stay byte-identical.

### D5: YAML is rewritten with a backup

PyYAML (`yaml.safe_load` / `yaml.safe_dump(sort_keys=False)`) keeps the data but
not the comments. Accepted for Hermes because a backup is written first.

### D6: Backups, atomic writes and dry runs

Every write to an existing file is preceded by `<file>.bak-<YYYYMMDDTHHMMSSZ>`
(with `-2`, `-3`, ... on collision) and goes through a temporary file in the
same directory renamed over the target. Missing parent directories are created.
The mode of a replaced file is kept (a new file is `0600`, a backup copies the
original's mode) and a symlink is resolved so the target is written, not
replaced. The file's size and mtime are re-checked before the rename; a change
since the read is a `ConfigError` rather than a lost update (Claude Code
rewrites `~/.claude.json` while it runs). Both files are read and validated
before either is written; the config is written first, then the settings file,
and a failure of the second is a `ConfigError` naming both. A missing file gets
no backup. `--dry-run` opens nothing for writing.

### D7: Managed vs unmanaged entry keys

Install manages `command`, `args`, `enabled`, OpenCode's `type: "local"` and the
DB key in `env`/`environment`. Other entry-level keys and other env keys are
preserved, so a user's `MINTMORY_MCP_TOOL_PROFILE` or auto-sync settings survive
a re-install. A non-object entry or env is a `ConfigError`.

### D8: Permissions only for installed servers

`--allow-tools` grants the permission of each server being installed:
`mcp__mintmory__*`, and `mcp__agent-history__*` only when the history server is
installed (`--no-history` grants only the first). Missing settings, `permissions`
or `allow` are created; a non-list `allow` is a `ConfigError`.

## Failure cases

| Case | Behaviour |
|---|---|
| Target file invalid JSON/JSONC/YAML, or non-object document/section | `ConfigError` (exit 1), nothing written |
| Zero-byte file / YAML `None` | treated as an empty document and created |
| Comment-only JSONC file | `ConfigError` (exit 1) |
| Unknown client | `UsageError` (exit 2), lists the clients |
| `--scope project` for Hermes | `UsageError` (exit 2) |
| `--project` missing or not a directory | `UsageError` (exit 2) |
| No `--checkout` discoverable | `UsageError` (exit 2) |
| `--allow-tools` on a non-Claude client | `UsageError` (exit 2) |
| Existing entry with a stale command | replaced, reported `updated`, unmanaged keys kept |
| Second run | no write, no backup, `unchanged` |
| Dry run | no write, no backup |
| Backup name collision | `-2`, `-3`, ... suffix |
| File changed between read and write | `ConfigError`, nothing written |
| Second file fails after the first | `ConfigError` naming the written and the failed file |

## Interfaces

```python
class McpInstallError(Exception): ...
class UsageError(McpInstallError): ...   # CLI exit 2
class ConfigError(McpInstallError): ...  # CLI exit 1

@dataclass
class InstallReport:
    client: str
    scope: str
    config_path: Path
    settings_path: Path | None        # set with --allow-tools
    dry_run: bool
    servers: dict[str, str]            # name -> "added" | "updated" | "unchanged"
    permissions_added: list[str]
    planned: dict[str, dict]           # only in a dry run

def install_client(
    client: str,
    *,
    scope: str = "user",
    home: Path | None = None,          # None -> Path.home() at call time
    checkout: Path | None = None,
    project: Path | None = None,
    db: Path | None = None,
    history_db: Path | None = None,
    history: bool = True,
    allow_tools: bool = False,
    dry_run: bool = False,
) -> InstallReport: ...
```

CLI: `mintmory mcp install [OPTIONS]` (a new `mcp` Typer group; `mcp-serve`
stays).

## Testing

`packages/cli/tests/test_mcp_install.py` drives `install_client` against
`tmp_path` fixtures and the CLI through `CliRunner` for exit codes and
`--json`; `packages/cli/tests/test_mcp_install_docs.py` asserts the docs
mention. No test touches the real home: every call passes `home=tmp_path`.
