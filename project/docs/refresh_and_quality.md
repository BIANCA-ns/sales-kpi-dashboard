# Refresh and data-quality note

**Last load:** December 22, 2026, 6:00 AM ET. **Data through:** December 21, 2026.

## Daily schedule (proposed)

| Time (ET) | Step |
|---|---|
| 6:00 AM | Sales system export |
| 6:15 AM | SQL pipeline and validation. The run stops if a required check fails |
| 6:30 AM | Power BI scheduled refresh |

The dashboard always shows sales up to the previous day. If the export is late, the "Data through" date stays behind and alert A5 is raised. Weekends and federal holidays do not raise it. A line can change status after export, for example from Pending to Completed, so recent days may move on the next load.

## Problems found in this load

11,506 rows received, 11,343 sale lines loaded, 159 older copies removed, 4 lines quarantined.

| Issue | Rows | Treatment |
|---|---:|---|
| Repeated sale lines | 159 | Latest export of each `sale_id` kept |
| Status spelled inconsistently | 420 | Trimmed and standardized |
| Dates in MM/DD/YYYY (West export) | 3,265 | Parsed to ISO dates |
| Product code not in the master | 12 | Counted under "Unknown product" |
| Missing customer | 9 | Counted in revenue, not as an active customer |
| Sale booked to a rep who had left | 5 | Kept in the last region and flagged |
| Missing amount | 4 | Quarantined |

Status and date counts are raw rows, before repeated lines are removed.

## Reconciliation with Finance

67 of 69 closed region-months match within $1, and the all-period total matches. Two items in the South are open: +$4,228.03 in March 2026 and -$4,228.03 in April 2026. They offset exactly, which suggests one invoice posted by Finance a month later. Finance still has to confirm it, so the dashboard was not adjusted. December is not reconciled because Finance has not closed it.
