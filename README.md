# space_availability_lookup — read-only space & meeting-room availability tool

P1 AI-assistant tool for the member space platform: answers "does a room for 12
people exist next Tuesday afternoon" / "how many free desks on floor 3" —
without ever returning pricing data, and without any booking capability.

## Behaviour

- Registered read-only tool `space_availability_lookup` via the executor entry
  (`registry.execute(tool_name, args)`); invalid args never reach any stub
  (downstream-call spy asserted in tests).
- Params: `kind` enum (`meeting_room` / `workstation` / `private_office`);
  `site_id` defaults to the current user's site (S2-IAM stub); `date` or
  `date_range` (max 14 days); `time_range` (required for rooms, 30-minute
  granularity); `min_capacity` (1-200); `features` (taken from the feature
  dictionary: 投影 / 视频会议 / 白板 / 电话亭 / 茶水).
- Responses: rooms -> matching rooms with free 30-minute slots (max 10);
  workstations/private offices -> available counts, earliest move-in date and
  area ranges. Empty results always carry a `reason`:
  `capacity_insufficient` or `no_free_slots`.
- No pricing anywhere: response types have no price fields (type-level
  absence), and pricing questions get the fixed line
  「价格以报价单为准，可通过招商 AI 起草报价单。」
- No booking capability: this tool only reads; booking goes through the normal
  process (stated in the tool description below).

## Layout

```
src/space_availability_tool/
  registry.py     tool registry + executor entry (validation gate, spy hook)
  schemas.py      LookupArgs validation (14-day cap, bounds, 30-min alignment)
  tool.py         lookup implementation (rooms / workstations / offices)
  stubs/space_stub.py  S2-SPACE interface stub (2 fictional sites, 30-min slots)
  stubs/iam_stub.py    S2-IAM interface stub (current user's site)
tests/            27 tests incl. the 8 fictional Q&A fixtures (test_qa8.py)
```

## Run & test

```bash
pip install -r requirements.txt
python -m pytest tests/ -q
```

No database needed: the space and identity interfaces are in-memory stubs per
the ticket's "interface stub first" convention.

Determinism note: the tool runs on a fictional calendar anchored at
`SPACE_TOOL_TODAY` (default 2026-11-30, Monday). Everything date-related —
the past-date validation, the seeded occupancy pattern, the "next Tuesday"
fixtures — is computed relative to this anchor only. The real system clock is
never read. The anchor is fictional platform data (this is a fictional
platform's stub data), so the test suite produces byte-identical results on
any machine and any run date; 2026-11-30 is a fictional anchor, not the
delivery date.

## Integration points (stubs per the ticket brief)

| Stub | Where | Real integration |
|---|---|---|
| S2-SPACE (space & lease) | `stubs/space_stub.py` (`list_rooms`, `busy_slots`, `free_slots`, `workstation_summary`, `private_office_summary`) | Replace with real S2-SPACE housing + occupancy API; signatures are the contract |
| S2-IAM (identity) | `stubs/iam_stub.py` (`get_current_site`) | Replace with real S2-IAM site resolution |

Response semantics note: for workstations/private offices the query `date` is
context only — 可入驻日期 (earliest move-in) is a listing attribute, independent
of the queried date; meeting-room slots are date-dependent. Stub payloads are
minimal on purpose; the real field contract lands with the S2-SPACE ticket and
the README integration table stays the single connection point.

Fictional data only: sites 示例空间一号站/二号站 (site-demo-0001/0002), rooms 会议室 A/B/大会议室/董事会室/路演厅/洽谈室/多功能厅/视频会议室, person 张三（虚构）. No client name; no real personal or enterprise information.
