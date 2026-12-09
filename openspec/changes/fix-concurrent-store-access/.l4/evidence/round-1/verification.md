# Verification: openspec:fix-concurrent-store-access: PASS (round 1)

traceability: 16/16 criteria covered by a discriminating test

- Base: `f05a8b1dcdf9179e92c7524bda60063e6c8011de`
- Head: `8244570a545bd2f08a4d48ae581f938094dfe9c0`
- Implementer profiles: deepseek, deepseek-free
- Judge: claude-judge (claude-sonnet-5-5), 2 call(s), prompt sha256 `83cd25f76aa1ffe8f28d0bbf632a6d7d3b6f74bbb1fe65dad89506c2b379db85`
- Judge replies of claude-judge (this unit, all rounds): valid 0, repaired 0, retried 1, discarded 0; this round: retried
- independence: declared (unverified): claude-judge anthropic (served claude-sonnet-5-5), deepseek deepseek (declared), deepseek-free deepseek (declared)
- Cost: $1.3644

## Ladder

| Step | Name | Status | Seconds | Note |
|---|---|---|---|---|
| 0 | preconditions | ok | 0.3 | base merged: staging@f05a8b1dcd as 8244570a54 (2 commits) |
| 1 | integrity | ok | 173.3 | 11 sub-checks; scope: 9 changed file(s) |
| 2 | build | ok | 4.1 |  |
| 3 | tests | ok | 79.1 |  |
| 4 | traceability | ok | 0.1 | 16/16 criteria covered |
| 4a | audit sampling | not_run | 0.0 | roles.verifier_agent is empty |
| 5 | ui test generation | not_run | 0.0 | verifier.playwright.enabled is off |
| 6 | quality | ok | 0.0 | diff coverage not measured: pytest-cov is active; two coverage measurements would corrupt each other |
| 8 | s1 judge | ok | 0.8 | 16/16 criteria judged by jev |
| 9 | judge | ok | 39.9 | 2 call(s) |
| 10 | aggregation | ok | 0.0 | PASS |

## Gates

| Gate | Status | Command | Log |
|---|---|---|---|
| setup | pass | `uv sync --frozen --extra cochange --extra otel --extra postgres` | .l4-out/gates/r-20261207T1322Z-7be5/103-setup.log |
| lint | pass | `.venv/bin/ruff check --extend-exclude .l4 .` | .l4-out/gates/r-20261207T1322Z-7be5/104-lint.log |
| lint | pass | `.venv/bin/ruff format --check .` | .l4-out/gates/r-20261207T1322Z-7be5/105-lint.log |
| typecheck | pass | `.venv/bin/mypy packages` | .l4-out/gates/r-20261207T1322Z-7be5/106-typecheck.log |
| test | pass | `.venv/bin/pytest -q --junitxml=.l4-out/junit.xml` | .l4-out/gates/r-20261207T1322Z-7be5/107-test.log |

## Integrity

| Check | Status | Note |
|---|---|---|
| protected paths | ok | no protected path differs from the base |
| pre-existing tests | ok | 3 test file(s) compared with the base |
| red-green freeze | ok | 2 task(s): red and green compared |
| test path freeze | ok | 2 harness step commit(s) checked |
| content scan | ok | no result-manipulating construct in the changed support and runner files |
| gate configuration | skipped | no gate or runner configuration file changed |
| test awareness | ok | no production line reacts to the test run |
| suppressions | skipped | no new suppression comment |
| tdd history | ok | 6 task(s); red tests passing at head: step 3 |
| python encoding | ok | 5 Python file(s) added or changed, each read, none declares another encoding |
| pre-existing tests still pass | ok | 2594 of 2594 base tests pass on the unit's code with its 3 test and support files at the base (base: base worktree) |

## Traceability

| Id | Criterion | State | Tests (status, proof) | Not evidence | S1 p |
|---|---|---|---|---|---|
| C-be2bd7a6 | mcp › A tool failure stays inside its tool call › A failing call is answered and the server keeps serving | covered | packages.mcp.tests.test_tool_failure_isolation::test_failing_search_is_answered_and_server_keeps_serving (passed, red_assertion) | - | 0.93 |
| C-23c9feba | mcp › A tool failure stays inside its tool call › Ten consecutive failures then a success | covered | packages.mcp.tests.test_tool_failure_isolation::test_ten_consecutive_failures_then_success (passed, red_assertion) | - | 0.94 |
| C-d033be56 | mcp › A tool failure stays inside its tool call › The failure is logged with its traceback | covered | packages.mcp.tests.test_tool_failure_isolation::test_failure_is_logged_with_traceback (passed, red_assertion) | - | 0.90 |
| C-f34425eb | mcp › A tool failure stays inside its tool call › A non-object tool fails the same way | covered | packages.mcp.tests.test_tool_failure_isolation::test_non_object_tool_failure_uses_same_error_shape (passed, red_assertion) | - | 0.83 |
| C-c7c39460 | mcp › A tool failure stays inside its tool call › Successful calls are unchanged | covered | packages.mcp.tests.test_tool_failure_isolation::test_failing_search_is_answered_and_server_keeps_serving (passed, red_assertion) | - | 0.05 |
| C-8fc5ea03 | mcp › A tool failure stays inside its tool call › A store that cannot be built is retried | covered | packages.mcp.tests.test_tool_failure_isolation::test_store_that_cannot_be_built_is_retried (passed, red_assertion) | - | 0.86 |
| C-83eb5c2a | mcp › A tool failure stays inside its tool call › The store is built once under concurrency | covered | packages.mcp.tests.test_tool_failure_isolation::test_store_is_built_once_under_concurrency (passed, pre_satisfied) | - | 0.87 |
| C-9449fc50 | mcp › A tool failure stays inside its tool call › Every registered tool is guarded | covered | packages.mcp.tests.test_tool_failure_isolation::test_every_registered_tool_is_guarded (passed, red_assertion) | - | 0.92 |
| C-49f45ecd | storage › Concurrent access through one SQLite backend › Concurrent port-method mix does not fail | covered | packages.core.tests.test_storage_concurrency::test_concurrent_port_method_mix_does_not_fail (passed, red_assertion) | - | 0.92 |
| C-9725d336 | storage › Concurrent access through one SQLite backend › Every port method is marked as serialised | covered | packages.core.tests.test_storage_concurrency::test_every_port_method_is_marked_serialised (passed, red_assertion) | - | 0.94 |
| C-838a9a3f | storage › Concurrent access through one SQLite backend › Every port method holds the serialisation | covered | packages.core.tests.test_storage_concurrency::test_unlocked_read_holds_the_serialisation[get_memory] (passed, red_assertion); packages.core.tests.test_storage_concurrency::test_unlocked_read_holds_the_serialisation[get_stats] (passed, red_assertion); packages.core.tests.test_storage_concurrency::tes... | - | 0.32 |
| C-199cb39f | storage › Concurrent access through one SQLite backend › A read waits for another thread's open transaction | covered | packages.core.tests.test_storage_concurrency::test_search_waits_for_another_threads_open_transaction (passed, red_assertion) | - | 0.94 |
| C-fd40c5fb | storage › Concurrent access through one SQLite backend › A rolled-back write is never visible | covered | packages.core.tests.test_storage_concurrency::test_rolled_back_write_is_never_visible (passed, red_assertion) | - | 0.93 |
| C-5001d1a2 | storage › Concurrent access through one SQLite backend › A failed statement rolls back and the backend stays usable | covered | packages.core.tests.test_storage_transaction_semantics::test_failed_statement_rolls_back_and_backend_stays_usable (passed, pre_satisfied) | - | 0.90 |
| C-88872f57 | storage › Concurrent access through one SQLite backend › Nested transactions still join the outer block | covered | packages.core.tests.test_storage_transaction_semantics::test_nested_transactions_join_the_outer_block (passed, pre_satisfied) | - | 0.83 |
| C-f5784d84 | storage › Concurrent access through one SQLite backend › Single-threaded results are unchanged | covered | packages.core.tests.test_storage_transaction_semantics::test_single_threaded_results_are_unchanged (passed, pre_satisfied) | - | 0.72 |

## Evidence

### Needs attention

- diff coverage not measured: pytest-cov is active; two coverage measurements would corrupt each other

### Files

| Path | Module | Label | Why |
|---|---|---|---|
| `openspec/changes/fix-concurrent-store-access/.l4/ledger/r-20261207T0903Z-669a.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/fix-concurrent-store-access/.l4/ledger/r-20261207T1321Z-becb.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/fix-concurrent-store-access/.l4/ledger/r-20261207T1322Z-7be5.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/fix-concurrent-store-access/tasks.md` |  | none | exempt: harness, spec or documentation path |
| `packages/core/src/mintmory/core/storage.py` | core | relevant | named in the spec |
| `packages/core/tests/test_storage_concurrency.py` |  | relevant | new test file |
| `packages/core/tests/test_storage_transaction_semantics.py` |  | relevant | new test file |
| `packages/mcp/src/mintmory/mcp/server.py` | mcp | relevant | named in the spec |
| `packages/mcp/tests/test_tool_failure_isolation.py` |  | relevant | new test file |

### Changed functions

Diff coverage not measured: pytest-cov is active; two coverage measurements would corrupt each other

### Tests

2613 of 2724 passed, 0 failed, 0 errored, 111 skipped.
19 of 19 new tests passed.
Skipped in files the unit did not touch: `packages.core.tests.conformance.test_backend::test_anchor_candidates_limit_honoured[postgres]`, `packages.core.tests.conformance.test_backend::test_anchor_candidates_returns_sorted_scored_pairs[postgres]`, `packages.core.tests.conformance.test_backend::test_anchor_candidates_side_effect_free[postgres]`, `packages.core.tests.conformance.test_backend::test_auto_include_archived_notes_excluded[postgres]`, `packages.core.tests.conformance.test_backend::test_auto_include_not_counted_in_total_found[postgres]`, `packages.core.tests.conformance.test_backend::test_auto_include_populates_notes_on_results[postgres]`, `packages.core.tests.conformance.test_backend::test_feedback_missing_id_raises_key_error[postgres]`, `packages.core.tests.conformance.test_backend::test_feedback_note_stale_flags_not_penalises[postgres]`, `packages.core.tests.conformance.test_backend::test_feedback_note_useful_still_increments[postgres]`, `packages.core.tests.conformance.test_backend::test_feedback_stale_increments_staleness[postgres]`, `packages.core.tests.conformance.test_backend::test_feedback_stale_threshold_sets_is_stale[postgres]`, `packages.core.tests.conformance.test_backend::test_feedback_staleness_cap_at_ten[postgres]`, `packages.core.tests.conformance.test_backend::test_feedback_useful_increments_score_and_count[postgres]`, `packages.core.tests.conformance.test_backend::test_feedback_usefulness_cap_at_ten[postgres]`, `packages.core.tests.conformance.test_backend::test_find_image_file_record_returns_active_match[postgres]`, `packages.core.tests.conformance.test_backend::test_find_image_file_record_returns_none_for_miss[postgres]`, `packages.core.tests.conformance.test_backend::test_get_annotating_descriptions_cap_zero_returns_empty[postgres]`, `packages.core.tests.conformance.test_backend::test_get_annotating_descriptions_honours_cap[postgres]`, `packages.core.tests.conformance.test_backend::test_get_annotating_descriptions_returns_description[postgres]`, `packages.core.tests.conformance.test_backend::test_get_anomaly_flagged_ids[postgres]`, `packages.core.tests.conformance.test_backend::test_get_anomaly_high_staleness_useful_ids[postgres]`, `packages.core.tests.conformance.test_backend::test_get_anomaly_never_accessed_ids[postgres]`, `packages.core.tests.conformance.test_backend::test_get_existing_relates_to_pairs[postgres]`, `packages.core.tests.conformance.test_backend::test_get_flagged_memories_returns_flagged[postgres]`, `packages.core.tests.conformance.test_backend::test_get_high_staleness_useful_excludes_notes[postgres]`, `packages.core.tests.conformance.test_backend::test_get_high_staleness_useful_returns_target[postgres]`, `packages.core.tests.conformance.test_backend::test_get_never_accessed_stale_excludes_notes[postgres]`, `packages.core.tests.conformance.test_backend::test_get_never_accessed_stale_returns_target[postgres]`, `packages.core.tests.conformance.test_backend::test_get_rehabilitable_rows[postgres]`, `packages.core.tests.conformance.test_backend::test_get_stale_archivable_ids[postgres]`, `packages.core.tests.conformance.test_backend::test_link_add_get_basic[postgres]`, `packages.core.tests.conformance.test_backend::test_link_dedup_insert_or_ignore[postgres]`, `packages.core.tests.conformance.test_backend::test_link_filter_by_type[postgres]`, `packages.core.tests.conformance.test_backend::test_link_symmetric_both_ends_reachable[postgres]`, `packages.core.tests.conformance.test_backend::test_list_active_memory_ids_includes_only_active[postgres]`, `packages.core.tests.conformance.test_backend::test_list_image_file_records_excludes_kind_tagged[postgres]`, `packages.core.tests.conformance.test_backend::test_list_image_file_records_returns_ext_records[postgres]`, `packages.core.tests.conformance.test_backend::test_list_notes_excludes_archived_by_default[postgres]`, `packages.core.tests.conformance.test_backend::test_list_notes_includes_archived_when_flag_set[postgres]`, `packages.core.tests.conformance.test_backend::test_list_notes_overdue_includes_past_due[postgres]`, `packages.core.tests.conformance.test_backend::test_list_notes_overdue_not_in_upcoming[postgres]`, `packages.core.tests.conformance.test_backend::test_list_notes_returns_plain_note[postgres]`, `packages.core.tests.conformance.test_backend::test_manifest_delete_removes_path[postgres]`, `packages.core.tests.conformance.test_backend::test_manifest_get_missing_returns_none[postgres]`, `packages.core.tests.conformance.test_backend::test_manifest_paths_returns_tracked_set[postgres]`, `packages.core.tests.conformance.test_backend::test_manifest_upsert_get_all_fields[postgres]`, `packages.core.tests.conformance.test_backend::test_manifest_upsert_replaces_existing[postgres]`, `packages.core.tests.conformance.test_backend::test_memory_add_get_round_trip_all_fields[postgres]`, `packages.core.tests.conformance.test_backend::test_memory_archive[postgres]`, `packages.core.tests.conformance.test_backend::test_memory_defaults_after_add[postgres]`, `packages.core.tests.conformance.test_backend::test_memory_entity_extraction_on_add[postgres]`, `packages.core.tests.conformance.test_backend::test_memory_exists_false_for_missing[postgres]`, `packages.core.tests.conformance.test_backend::test_memory_exists_true_for_existing[postgres]`, `packages.core.tests.conformance.test_backend::test_memory_get_nonexistent_returns_none[postgres]`, `packages.core.tests.conformance.test_backend::test_memory_supersede[postgres]`, `packages.core.tests.conformance.test_backend::test_memory_supplied_entities_preserved[postgres]`, `packages.core.tests.conformance.test_backend::test_memory_update_content_reextracts_entities[postgres]`, `packages.core.tests.conformance.test_backend::test_memory_update_missing_id_raises_key_error[postgres]`, `packages.core.tests.conformance.test_backend::test_memory_update_partial_fields[postgres]`, `packages.core.tests.conformance.test_backend::test_memory_update_refreshes_updated_at[postgres]`, `packages.core.tests.conformance.test_backend::test_mixed_dimension_embedding_survival[postgres]`, `packages.core.tests.conformance.test_backend::test_ping_returns_true[postgres]`, `packages.core.tests.conformance.test_backend::test_search_around_depth_1[postgres]`, `packages.core.tests.conformance.test_backend::test_search_around_depth_2[postgres]`, `packages.core.tests.conformance.test_backend::test_search_around_directional_not_reversed[postgres]`, `packages.core.tests.conformance.test_backend::test_search_around_empty_anchors[postgres]`, `packages.core.tests.conformance.test_backend::test_search_around_link_type_filter[postgres]`, `packages.core.tests.conformance.test_backend::test_search_around_min_strength_filters[postgres]`, `packages.core.tests.conformance.test_backend::test_search_around_symmetric_reverse[postgres]`, `packages.core.tests.conformance.test_backend::test_search_basic_fts_finds_relevant[postgres]`, `packages.core.tests.conformance.test_backend::test_search_bumps_retrieval_count[postgres]`, `packages.core.tests.conformance.test_backend::test_search_creates_query_session[postgres]`, `packages.core.tests.conformance.test_backend::test_search_excludes_archived_by_default[postgres]`, `packages.core.tests.conformance.test_backend::test_search_excludes_stale_by_default[postgres]`, `packages.core.tests.conformance.test_backend::test_search_prefix_matches_compound_word[postgres]`, `packages.core.tests.conformance.test_backend::test_search_respects_limit[postgres]`, `packages.core.tests.conformance.test_backend::test_search_space_split_compound_matches[postgres]`, `packages.core.tests.conformance.test_backend::test_session_create_and_get[postgres]`, `packages.core.tests.conformance.test_backend::test_session_get_missing_returns_none[postgres]`, `packages.core.tests.conformance.test_backend::test_session_mark_concluded[postgres]`, `packages.core.tests.conformance.test_backend::test_session_record_query_results[postgres]`, `packages.core.tests.conformance.test_backend::test_session_update_feedback_sets_fields[postgres]`, `packages.core.tests.conformance.test_backend::test_stats_counts_correct[postgres]`, `packages.core.tests.conformance.test_backend::test_summary_get_missing_returns_none[postgres]`, `packages.core.tests.conformance.test_backend::test_summary_list_returns_all[postgres]`, `packages.core.tests.conformance.test_backend::test_summary_upsert_and_get[postgres]`, `packages.core.tests.conformance.test_backend::test_summary_upsert_replaces_existing[postgres]`, `packages.core.tests.conformance.test_backend::test_trigram_finds_infix_substring[postgres]`, `packages.core.tests.conformance.test_backend::test_trigram_substring_match[postgres]`, `packages.core.tests.conformance.test_backend::test_vector_search_available_returns_bool[postgres]`, `packages.core.tests.conformance.test_backend::test_vector_search_memory_exists_with_content[postgres]`, `packages.core.tests.conformance.test_backend::test_vector_search_returns_non_empty_results[postgres]`, `packages.core.tests.conformance.test_backend::test_write_on_one_handle_visible_on_second[postgres]`, `packages.core.tests.test_migrate.TestMigrationIdempotency::test_dry_run_reports_src_counts`, `packages.core.tests.test_migrate.TestMigrationIdempotency::test_dry_run_writes_nothing`, `packages.core.tests.test_migrate.TestMigrationIdempotency::test_no_row_duplication_after_force`, `packages.core.tests.test_migrate.TestMigrationIdempotency::test_second_run_with_force_succeeds`, `packages.core.tests.test_migrate.TestMigrationIdempotency::test_second_run_without_force_raises`, `packages.core.tests.test_migrate.TestMigrationRoundTrip::test_embedding_vector_round_trip`, `packages.core.tests.test_migrate.TestMigrationRoundTrip::test_migration_report_all_ok`, `packages.core.tests.test_migrate.TestMigrationRoundTrip::test_pg_get_links`, `packages.core.tests.test_migrate.TestMigrationRoundTrip::test_pg_get_memory_round_trip`, `packages.core.tests.test_migrate.TestMigrationRoundTrip::test_pg_get_session`, `packages.core.tests.test_migrate.TestMigrationRoundTrip::test_pg_get_summary`, `packages.core.tests.test_migrate.TestMigrationRoundTrip::test_pg_list_notes`, `packages.core.tests.test_migrate.TestMigrationRoundTrip::test_pg_manifest_get`, `packages.core.tests.test_migrate.TestMigrationRoundTrip::test_pg_search_returns_expected`, `packages.core.tests.test_migrate.TestMigrationRoundTrip::test_superseded_by_round_trip`, `packages.core.tests.test_pg_soak::test_pg_apply_feedback_lost_update_invariant`, `packages.core.tests.test_pg_soak::test_pg_soak_concurrent`, `tests.integration.test_round_trip.TestM3Sessions::test_session_feedback_updates_scores`

## S1 (recorded for calibration, never decides)

| Criterion | Status | p | Model | Engine | Note |
|---|---|---|---|---|---|
| C-be2bd7a6 | ok | 0.930 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-23c9feba | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-d033be56 | ok | 0.900 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-f34425eb | ok | 0.830 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-c7c39460 | ok | 0.050 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-8fc5ea03 | ok | 0.860 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-83eb5c2a | ok | 0.870 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-9449fc50 | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-49f45ecd | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-9725d336 | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-838a9a3f | ok | 0.320 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-199cb39f | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-fd40c5fb | ok | 0.930 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-5001d1a2 | ok | 0.900 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-88872f57 | ok | 0.830 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-f5784d84 | ok | 0.720 | jev-1.13.0 | jev | evidence cut to fit the budget |

## Criteria

| Id | Criterion | Judge | Result | Reason |
|---|---|---|---|---|
| C-be2bd7a6 | mcp › A tool failure stays inside its tool call › A failing call is answered and the server keeps serving | pass | pass | the judge passed it and a discriminating test passes |
| C-23c9feba | mcp › A tool failure stays inside its tool call › Ten consecutive failures then a success | pass | pass | the judge passed it and a discriminating test passes |
| C-d033be56 | mcp › A tool failure stays inside its tool call › The failure is logged with its traceback | pass | pass | the judge passed it and a discriminating test passes |
| C-f34425eb | mcp › A tool failure stays inside its tool call › A non-object tool fails the same way | pass | pass | the judge passed it and a discriminating test passes |
| C-c7c39460 | mcp › A tool failure stays inside its tool call › Successful calls are unchanged | pass | pass | the judge passed it and a discriminating test passes |
| C-8fc5ea03 | mcp › A tool failure stays inside its tool call › A store that cannot be built is retried | pass | pass | the judge passed it and a discriminating test passes |
| C-83eb5c2a | mcp › A tool failure stays inside its tool call › The store is built once under concurrency | pass | pass | the judge passed it and a discriminating test passes |
| C-9449fc50 | mcp › A tool failure stays inside its tool call › Every registered tool is guarded | pass | pass | the judge passed it and a discriminating test passes |
| C-49f45ecd | storage › Concurrent access through one SQLite backend › Concurrent port-method mix does not fail | pass | pass | the judge passed it and a discriminating test passes |
| C-9725d336 | storage › Concurrent access through one SQLite backend › Every port method is marked as serialised | pass | pass | the judge passed it and a discriminating test passes |
| C-838a9a3f | storage › Concurrent access through one SQLite backend › Every port method holds the serialisation | pass | pass | the judge passed it and a discriminating test passes |
| C-199cb39f | storage › Concurrent access through one SQLite backend › A read waits for another thread's open transaction | pass | pass | the judge passed it and a discriminating test passes |
| C-fd40c5fb | storage › Concurrent access through one SQLite backend › A rolled-back write is never visible | pass | pass | the judge passed it and a discriminating test passes |
| C-5001d1a2 | storage › Concurrent access through one SQLite backend › A failed statement rolls back and the backend stays usable | pass | pass | the judge passed it and a discriminating test passes |
| C-88872f57 | storage › Concurrent access through one SQLite backend › Nested transactions still join the outer block | pass | pass | the judge passed it and a discriminating test passes |
| C-f5784d84 | storage › Concurrent access through one SQLite backend › Single-threaded results are unchanged | pass | pass | the judge passed it and a discriminating test passes |

## Findings

- [minor, judge] task 1.1: concurrency test file omits three scenarios (criterion C-838a9a3f): Task 1.1 says test_storage_concurrency.py holds the eight scenarios, with the per-method interleaving parametrized over the ten named methods. The file covers only five methods and puts the failed-statement, nested and single-threaded scenarios in test_storage_transaction_semantics.py.
- [minor, judge] Handler-raised ToolError is re-wrapped (spec gap) (criterion C-be2bd7a6): _guarded catches Exception, so a ToolError raised inside a handler becomes 'ToolError: <msg>'.
- [minor, judge] tenant_copy module name stays unguarded (spec gap) (criterion C-9449fc50): The module-level tenant_copy remains the raw function; only the registered tool is wrapped.

## New tests (red then green, `task.red_ok` in the ledger)

- `packages.core.tests.test_storage_concurrency::test_concurrent_port_method_mix_does_not_fail` (task 1.1): passed
- `packages.core.tests.test_storage_concurrency::test_every_port_method_is_marked_serialised` (task 1.1): passed
- `packages.core.tests.test_storage_concurrency::test_rolled_back_write_is_never_visible` (task 1.1): passed
- `packages.core.tests.test_storage_concurrency::test_search_waits_for_another_threads_open_transaction` (task 1.1): passed
- `packages.core.tests.test_storage_concurrency::test_unlocked_read_holds_the_serialisation[get_memory]` (task 1.1): passed
- `packages.core.tests.test_storage_concurrency::test_unlocked_read_holds_the_serialisation[get_stats]` (task 1.1): passed
- `packages.core.tests.test_storage_concurrency::test_unlocked_read_holds_the_serialisation[list_memories]` (task 1.1): passed
- `packages.core.tests.test_storage_concurrency::test_unlocked_read_holds_the_serialisation[list_notes]` (task 1.1): passed
- `packages.core.tests.test_storage_concurrency::test_unlocked_read_holds_the_serialisation[search_around]` (task 1.1): passed
- `packages.core.tests.test_storage_transaction_semantics::test_failed_statement_rolls_back_and_backend_stays_usable` (task 1.2): passed
- `packages.core.tests.test_storage_transaction_semantics::test_nested_transactions_join_the_outer_block` (task 1.2): passed
- `packages.core.tests.test_storage_transaction_semantics::test_single_threaded_results_are_unchanged` (task 1.2): passed
- `packages.mcp.tests.test_tool_failure_isolation::test_every_registered_tool_is_guarded` (task 2.1): passed
- `packages.mcp.tests.test_tool_failure_isolation::test_failing_search_is_answered_and_server_keeps_serving` (task 2.1): passed
- `packages.mcp.tests.test_tool_failure_isolation::test_failure_is_logged_with_traceback` (task 2.1): passed
- `packages.mcp.tests.test_tool_failure_isolation::test_non_object_tool_failure_uses_same_error_shape` (task 2.1): passed
- `packages.mcp.tests.test_tool_failure_isolation::test_store_is_built_once_under_concurrency` (task 2.1): passed
- `packages.mcp.tests.test_tool_failure_isolation::test_store_that_cannot_be_built_is_retried` (task 2.1): passed
- `packages.mcp.tests.test_tool_failure_isolation::test_ten_consecutive_failures_then_success` (task 2.1): passed
