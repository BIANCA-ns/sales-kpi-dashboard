# Access levels and alerts (proposal)

## Row-level security

| Role | Sees |
|---|---|
| Regional director | Sales, targets and Finance figures of their own region |
| Executive | All regions |

One role, `Regional access`, covers both. It reads the signed-in e-mail with `USERPRINCIPALNAME()` and looks up the allowed regions in `user_region_access`. Giving someone access means adding a row, not editing the model. The addresses in the file are `example.com` placeholders.

A second role, `Test - West only`, exists to test the filter in Desktop. Nobody should be assigned to it.

**Known gaps.** The names of customers and salespeople from other regions can still appear in filter lists, though without any figures. If that matters, filter those dimensions as well. Row-level security does not restrict workspace Admins, Members or Contributors, so directors should receive Viewer access. The browser version has no access control and holds all regions.

## Alerts

| Rule | Condition | Goes to |
|---|---|---|
| A1 | Month to date below 90% of the business-day pace | Regional director |
| A2 | Attainment below 95% for two closed months in a row | Regional director and sales director |
| A3 | Active customers 20% or more below the average of the three months before | Regional director |
| A4 | Last closed month differs from Finance by more than $1 | BI and Finance |
| A5 | Data more than one business day old | BI |

The thresholds are a starting point. Review them after two or three months, looking at how many alerts led to an action. The current results are in [`data/results/alerts.csv`](../data/results/alerts.csv).
