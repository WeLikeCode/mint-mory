# Tasks: add-mcp-install

> TDD per task: write the test, confirm it fails for the right reason, make it
> pass, then run the package gate (`uv run pytest packages/cli/tests/`,
> `uv run mypy packages/cli/`, `uv run ruff check packages/cli/`).
> Every test passes `home=tmp_path` and a tmp project root; none touches the
> real `~`.

- [ ] 1. Registry, path resolution and the Claude Code JSON writer
  - [ ] 1.1 Write the failing tests: the 5 config states for `claude-code`;
    `--no-history`; unmanaged entry keys and env preserved; `--checkout`
    discovery and exit 2 when absent or invalid (missing path, a file, a
    directory without `[tool.uv.workspace]`); `--project` default and missing
    path exit 2; `--dry-run`; non-object document exit 1; zero-byte file
    created; backup naming and collision; mode and symlink kept; missing parent
    directories created; a file changed between read and write exits 1; a
    partial install names both files; a settings read error aborts before the
    config write.
  - [ ] 1.2 Add `ClientSpec`, `InstallReport`, the exceptions and
    `install_client` with the Claude Code spec (`json`, `mcpServers`), atomic
    writes, race detection and backups; make 1.1 pass.

- [ ] 2. OpenCode JSONC writer
  - [ ] 2.1 Write the failing tests: the 5 states; comments survive with a
    stale entry; comments survive when the section is absent, empty and beside
    another server (comma placement); the local entry shape; invalid JSONC
    exits 1; a trailing comma exits 1.
  - [ ] 2.2 Implement the tolerant validation and the span locator; make 2.1
    pass.

- [ ] 3. Hermes YAML writer
  - [ ] 3.1 Write the failing tests: the 5 states; entry shape; unrelated keys
    preserved; invalid YAML exits 1; `--scope project` exits 2.
  - [ ] 3.2 Implement the YAML spec; make 3.1 pass.

- [ ] 4. Claude Code permission entries
  - [ ] 4.1 Write the failing tests: appended after existing entries; no
    duplicate and the second entry appended; `--no-history` grants one;
    missing settings created; missing `permissions`/`allow` created; non-list
    `allow` exits 1; invalid JSON exits 1 with neither file written; another
    client exits 2.
  - [ ] 4.2 Implement `--allow-tools`; make 4.1 pass.

- [ ] 5. CLI wiring, output and docs
  - [ ] 5.1 Write the failing `CliRunner` tests: `--json` keys and statuses;
    dry-run JSON has `planned`; human output has the path and the restart
    hint; unknown client exits 2 listing the three names.
  - [ ] 5.2 Add the `mcp install` command to the CLI; make 5.1 pass.
  - [ ] 5.3 Add the install command to `docs/agent-history-mcp.md` and write
    `packages/cli/tests/test_mcp_install_docs.py` asserting
    `mintmory mcp install` and the three client names.
