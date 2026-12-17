---
name: ocb-reconciliation
description: Validate a data change at OCB with a standard reconciliation. Use when the user asks to validate or test a fix, compare before and after results of a table or query, prove that a refactor or optimization did not change results, or reconcile a portfolio mart with Finance control totals (ctl_portfolio_totals). Produces one reconciliation table and a PASS or FAIL verdict.
---

# OCB reconciliation procedure

Use this procedure whenever logic that produces a table changes: a bug fix, a refactor, a performance optimization or a migration.
The goal is evidence that a reviewer can trust, not a narrative.

## Rules

- **Read-only.** Never modify, overwrite or drop the tables you are validating. Write scratch results only to the user's own schema (`u_<login>`).
- Compare **business columns only**. Exclude load timestamps and technical columns (`loaded_at`, `ingested_at`, `_rescued_data`).
- Never print PII columns (`full_name`, `national_id`, `phone_number`).
- Use fully qualified names and the same `snapshot_month` on both sides.

## Steps

1. **Identify** the table under test, its grain (key columns) and its measures. State them in one line.
2. **Row-level comparison (before vs after).** For a Delta table, use time travel:
   - `DESCRIBE HISTORY <table>` to find the previous version `n` and the current version `m`.
   - Run both directions and expect 0 rows each:
     ```sql
     SELECT 'only_before' AS side, count(*) AS rows FROM (
       SELECT * FROM <table> VERSION AS OF <n> EXCEPT ALL SELECT * FROM <table> VERSION AS OF <m>)
     UNION ALL
     SELECT 'only_after', count(*) FROM (
       SELECT * FROM <table> VERSION AS OF <m> EXCEPT ALL SELECT * FROM <table> VERSION AS OF <n>)
     ```
   - If the change is **meant** to alter results (a bug fix), skip this step and explain which rows should change and why.
3. **Aggregate comparison.** Row count and `SUM` of every measure, by the main business dimension (for example `product_code`), with absolute and % difference.
4. **Control totals** (portfolio marts). Compare `SUM(active_loan_count)` and `SUM(outstanding_vnd)` by `product_code` with `ocb_genie_code_lab.lab_data.ctl_portfolio_totals` for the same `snapshot_month`. Tolerance: 0 loans and 0.1% of outstanding.
5. **Grain check.** The key columns must be unique: `SELECT <keys>, count(*) FROM <table> GROUP BY ALL HAVING count(*) > 1` must return no rows.

## Output format

Return one table with the columns `check`, `expected`, `actual`, `difference`, `status` (✅ / ❌), followed by a one-line verdict:

- `PASS: <table> reconciles (<n> checks)`, or
- `FAIL: <check> (<what differs and the most likely cause>)`.

## Example

User: "@ocb-reconciliation validate my optimized gold_portfolio_monthly against the previous version"

1. Grain: `snapshot_month, branch_code, product_code, channel, customer_segment, dpd_bucket`. Measures: `active_loan_count, outstanding_vnd, npl_outstanding_vnd, disbursed_count, disbursed_amount_vnd`.
2. Time travel `EXCEPT ALL` in both directions: 0 and 0 rows ✅
3. Totals by product: identical ✅
4. Finance control totals for 2026-11: 0 loans and 0.00% difference ✅
5. Grain unique ✅

`PASS: gold_portfolio_monthly reconciles (5 checks)`
