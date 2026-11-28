# VERIFICATION — space_availability_lookup

Environment: Windows, Python 3.13.14 (`sys.version`), pytest 9.2.0, pydantic 2.14.4.
No database required (S2-SPACE / S2-IAM are in-memory interface stubs per the
ticket convention "接口桩或 mock 先行"). Determinism: the fictional calendar
anchor `SPACE_TOOL_TODAY=2026-11-30` (Monday) is fictional platform data — the
real system clock is never read; the past-date validation, the seeded occupancy
and every fixture are computed relative to this anchor only, so the suite gives
identical results on any machine and any run date.

## Command and raw output

```bash
python -m pytest tests/ -v
```

Raw tail (full log in `evidence/pytest_full_output.txt`):

```
============================= 30 passed in 0.15s ==============================
```

## Acceptance criteria mapping

| AC (ticket) | Tests |
|---|---|
| 1. date_range 超过 14 天时参数校验失败（测试） | `tests/test_param_validation.py::test_range_over_14_days_rejected_with_zero_downstream`（15 天拒绝 + 下游调用 spy 为空）, `::test_exactly_14_days_passes`, `::test_start_after_end_rejected`, `::test_past_date_rejected` |
| 2. 测试断言结果中没有价格类字段，也没有货币符号或「元」字样 | `tests/test_no_pricing.py::test_no_price_keys_or_symbols_in_serialized_results`（三类 kind × 6 组参数全序列化扫描）、`::test_notice_branch_never_enters_result_payloads` |
| 3. 容量不足与无空闲两种情况返回空列表并带 reason 字段（测试） | `tests/test_empty_reasons.py::test_capacity_insufficient_returns_empty_with_reason`、`::test_no_free_slots_returns_empty_with_reason`、`::test_workstation_capacity_insufficient_reason`、`::test_mixed_case_partial_match_excludes_below_capacity` |
| 4. 8 个虚构问答测试全部通过 | `tests/test_qa8.py`（8 条：qa1..qa8，含跨周末、容量不足、无空闲三情况） |

## Mutation experiments (implementation mutated -> test red -> reverted)

| Mutation | Test that went red |
|---|---|
| Removed the `reason` field from an empty result | `tests/test_empty_reasons.py::test_capacity_insufficient_returns_empty_with_reason` |
| Allowed 15-day date_range | `tests/test_param_validation.py::test_range_over_14_days_rejected_with_zero_downstream` |
| Injected a `price_cents` field into the workstation response | `tests/test_no_pricing.py::test_no_price_keys_or_symbols_in_serialized_results` |
| Feature-mismatch empty result mislabeled `capacity_insufficient` | `tests/test_empty_reasons.py::test_feature_mismatch_reason_is_explainable` |
| Microsecond in `time_range` bypassed slot alignment | `tests/test_empty_reasons.py::test_time_range_microsecond_bypass_rejected` |

The first three mutations were applied, the targeted test failed, then the
change was reverted and the full suite re-run green. The last two rows are
regression assertions added for the review findings (fixed mislabeled reason,
closed microsecond bypass) — their red counterparts are the committed tests.
Current suite: 30 passed.

## Scope coverage

- Read-only registration + executor entry: `registry.py` (`readonly: True`,
  description states 不提供预订能力，预订走正常流程).
- S2-SPACE / S2-IAM interface stubs with 2 fictional sites (README integration
  point table).
- No booking capability anywhere in the tool surface.
- Fictional data only; no client name; no real personal/enterprise information.
