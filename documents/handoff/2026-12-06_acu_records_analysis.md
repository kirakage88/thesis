# ACU records analysis (2026-12-06)

Source: `ACU RECORDS.xlsx` (repo root). Sheets used: `ACInventory`, `ACCleaning`, `ACReMain`. The cleaning log runs from 2024-09-16 to 2026-11-29; the repair log from 2024-09-10 to 2026-11-27.

Supersedes `#ACU MASTERLIST 2024NOV26.xlsx`, whose lower half (1,229 of 2,466 unit rows) is a near-copy of the upper half. Its SUMMARY pivot totals 1,181 units, so the "2,599 units" figure double-counts.

These are agent-computed figures, not hand-verified. Ask PPO to confirm the logs are complete before citing them. Today's date for "overdue" figures is 2026-12-06.

## Cleaning and repair figures

| Figure | Value |
|---|---|
| Units on record | about 1,231 (1,135 with a building; 1,058 not marked "Not Found") |
| Scheduled interval (due date minus date cleaned) | 120–123 days |
| Valid cleaning rows | 2,403 on 938 units (21 rows dropped for impossible dates, 27 same-day duplicates dropped) |
| Median gap between consecutive cleanings | 166 days (IQR 132–239); 24% within 130 days; 43% over 180 days |
| Units cleaned 3+ times | 4.9% in 2025; 2.1% in 2026 (through November) |
| Cleaned units past their due date on 2026-12-06 | 82%; 26% over a year |
| Inventory units never cleaned in the log | 191 of 1,058 (18%) |
| Valid repairs | 125 on 105 units (3 rows dropped for impossible dates); 18 units repaired more than once |
| Days since previous cleaning at repair | median 135 (IQR 76–245), for 82 repairs with a prior logged cleaning; 43 repairs precede a unit's first logged cleaning |
| Repair categories | refrigerant leak or piping 73, compressor 19, controller or receiver 14, fan motor 8, capacitor or contactor 6, other 5 |
| Repair cost | median 5,750; compressor median 18,650; total about 1.26 million (currency not stated) |
| Study sites (Engineering and SBM) | 67 units, 57 split-type; median cleaning gap 224 days; 80% overdue; 13 repairs on 12 units |
| Unit status | 1,008 Operational, 18 With Concern, 7 other non-operational; 77 Not Found |

## Method

- Cleaning dates parsed from `Date Cleaned`; rows outside 2024-09-01 to 2026-12-06 excluded. The log's "Days Since Last Clean" column is corrupted and was recomputed.
- Repair categories assigned by keyword match on `Issue Description` and `Parts Replaced`, in the order capacitor, compressor, leak or pipe, fan motor, controller. Approximate.
- Repair timing is measured from the last logged cleaning before the repair date.

## Caveats

- The log may lag; the 2026 cleaning rate may be understated.
- The repair log may not capture every fault.
- Repair rate by number of cleanings is not interpretable: units that are serviced get repairs recorded.
- Comparison with the old masterlist (2023–24: median gap 158 days, 5.5% cleaned 3+ times in 2024, 10.8% of units repaired) is approximate. The windows and counting methods differ.
