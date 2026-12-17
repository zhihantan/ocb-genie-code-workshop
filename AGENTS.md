# AGENTS.md · OCB data team conventions (workshop edition)

> Genie Code reads this file automatically for every notebook and file in this folder tree, with no setup needed.
> These are **example conventions written for the workshop**. Replace them with OCB's own standards before reusing them.

## Where things live

- Shared source data, **read-only**: `ocb_genie_code_lab.lab_data`. Never create, modify or drop anything in `lab_data`.
- Each person writes only to their own schema `ocb_genie_code_lab.u_<login>`. `<login>` is the part of the user's e-mail before `@`, lower-cased, with every character that is not a letter or digit replaced by `_` (`nguyen.van.a@ocb.com.vn` → `u_nguyen_van_a`). Work it out with `current_user()`.
- Always use fully qualified three-part names: `catalog.schema.table`.
- Main tables in `lab_data` and their grain:
  - `loan_applications`: one row per application (A-score population). `loan_id` is set when approved.
  - `loan_accounts`: one row per disbursed loan. `source_system` = `CORE` or `DLP` (digital lending platform).
  - `loan_performance_core` (typed) and `dlp_loan_performance_raw` (all strings): one row per loan per `snapshot_month`.
  - `dim_customer`: one row **per customer version** (SCD Type 2). `branches`, `products`: reference data.
  - `casa_transactions`: one row per account transaction (~8M rows). `cic_inquiries`: one row per credit bureau inquiry.
  - `ctl_portfolio_totals`: Finance control totals per `snapshot_month` and `product_code`.
  - `gold_loan_portfolio_monthly` and the metric view `mv_loan_portfolio`: governed portfolio KPIs.

## Data semantics: get these right

- `dim_customer` is SCD Type 2. Join on the version valid on the relevant date `d`:
  `valid_from <= d AND (valid_to IS NULL OR valid_to > d)`. Use `is_current = true` only for today's view.
- Amounts are integers in VND (`_vnd`). Show large amounts in billions of VND (tỷ đồng) = value / 1e9.
- `snapshot_month` is a DATE (first day of the month) that holds month-end balances. In `dlp_loan_performance_raw` it is a STRING `yyyy-MM`.
- NPL (nợ xấu) = DPD > 90 (debt groups 3–5). DPD buckets: `Current`, `1-30`, `31-60`, `61-90`, `91-180`, `181+`.
- A-score features may only use data **strictly before** `application_date` (no leakage). CASA history starts on 2024-01-01, so 12-month windows are complete for applications from 2025-01-01.
- PII columns: `full_name`, `national_id`, `phone_number`. Never select them into outputs, samples or examples.

## Naming

- snake_case for tables, columns and variables.
- Tables: `<layer>_<subject>_<grain>`, for example `gold_portfolio_monthly`. Feature tables: `ft_<model>_<source>`, for example `ft_ascore_casa`.
- Features: `f_<source>_<measure>_<agg>_<window>`, for example `f_casa_inflow_sum_3m`, `f_casa_salary_cnt_6m`, `f_cic_inquiry_cnt_1m`. Windows are `1m`, `3m`, `6m`, `12m`.
- Suffixes: `_vnd` amounts, `_date` dates, `_ts` timestamps, `_cnt` counts, `_pct` percentages; `is_` / `has_` for booleans.

## SQL and PySpark style

- Prefer SQL for transformations; use PySpark only when SQL is awkward.
- Uppercase SQL keywords, one column per line, CTEs instead of nested subqueries, ANSI joins only, explicit column lists (no `SELECT *` in saved code).
- Start every cell that writes a table with a header comment: purpose, inputs, output, grain.
- Add a `COMMENT` to every table you create, and a column comment to every feature.
- Use `try_cast` only when a documented business rule says what a bad value means. Otherwise let the job fail loudly.
- No Python UDFs when a built-in function exists. No driver-side loops over data (`collect()` + `for`). No `toPandas()` on large tables.
- Filter large tables (`casa_transactions`) on dates and join keys as early as possible.

## Working style

- Before changing a notebook, explain the root cause with evidence (a query result), then propose the change.
- Show a short plan for multi-step work and prefer small, reviewable edits.
- After any change to logic, validate it: row counts, key totals, and reconciliation to `lab_data.ctl_portfolio_totals` where relevant.
- Reply in the language the user writes in (Vietnamese or English). Keep code, identifiers and SQL in English.
