# Change: One command registers the MintMory MCP servers in each agent harness

**ID:** `add-mcp-install`
**Status:** proposed
**Capabilities:** `mcp-integration` (new)

## Why

MintMory is an MCP server, so adopting it means editing each harness's own
config format by hand. On this machine that is at least three files (Claude
Code `~/.claude.json`, OpenCode `~/.config/opencode/opencode.jsonc`, Hermes
`~/.hermes/config.yaml`), each with a different shape, plus a restart. The
docs give copy-paste snippets per client - correct, but manual.

There is a second, observed failure after registration: in another repository a
session reported *"Both operations failed because the necessary permissions for
the `mcp__mintmory__*` tools had not been granted."* The fix was to add
`mcp__mintmory__*` to `permissions.allow` in `~/.claude/settings.json` by hand.

## What Changes

- New command `mintmory mcp install --client <claude-code|opencode|hermes>` that
  writes the `mintmory` and `agent-history` MCP entries into that client's
  config (idempotent, backed up, atomic, `--dry-run`, `--json`).
- `--allow-tools` also adds the `mcp__mintmory__*` (and, unless
  `--no-history`, `mcp__agent-history__*`) permission entries for Claude Code.
- OpenCode's JSONC file keeps its comments (trailing commas are rejected);
  Hermes YAML keeps its meaning with a backup.

## Impact

- Affected specs: `mcp-integration` (new capability)
- Affected code: `packages/cli/src/mintmory/cli/main.py`,
  `packages/cli/src/mintmory/cli/mcp_install.py` (new)
- No change to the MCP servers themselves.

## Assumptions

1. Config locations and keys are as observed locally: Claude Code
   `~/.claude.json` under `mcpServers`; OpenCode
   `~/.config/opencode/opencode.jsonc` under `mcp`; Hermes
   `~/.hermes/config.yaml` under `mcp_servers`.
2. Harnesses read their config at startup, so a restart is required after
   install (the command prints that hint).
3. A timestamped backup beside the config is an acceptable safety net.
4. JSONC comments must survive; YAML comments may not (PyYAML), which is why a
   backup is taken before any write.
5. Defaults: user scope, working DB `~/.mintmory/memories.db`, history DB
   `~/.mintmory/agent-history.db`, home `Path.home()`, checkout discovered from
   the current directory, project root the current directory.

## Quality attributes (measurable)

The five config states per client are: missing file, empty file, other servers
only, a stale `mintmory` entry, and identical entries (3 clients x 5 = 15
fixture cases), plus the failure fixtures below.

| Attribute | Metric | Today | Target |
|---|---|---|---|
| Onboarding effort | commands per harness | 2-3 manual edits + restart | 1 command |
| Coverage | matrix and failure fixtures passing | n/a | 15 matrix + 10 failure cases |
| Idempotency | second run | n/a | byte-identical file, 0 writes |
| Safety | unrelated settings changed | n/a | 0 in every fixture |
| JSONC preservation | comment texts kept outside the MintMory entries | n/a | 100% |
| Permission friction | allow entry for `mcp__mintmory__*` | manual | installed with `--allow-tools` |
