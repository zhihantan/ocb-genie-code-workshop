# Answer key and reference numbers (facilitators)

Every number below was produced by `setup/00_setup_workshop` (seeded, so it is the same in every workspace) and checked by a dry run of the solutions on serverless.
Genie Code's wording will differ from attendee to attendee. Check the **facts and numbers**, not the text.

## Environment facts

| Table (`ocb_genie_code_lab.lab_data`) | Rows | Notes |
|---|---:|---|
| `branches` | 53 | 4 regions: North 17, Central 12, South 16, Mekong Delta 8 |
| `products` | 4 | UPL_SAL, UPL_DIG (booked in DLP), UPL_HKD, UPL_TOP |
| `dim_customer` | 256,511 | 200,000 customers; **49,657** have more than one SCD2 version (changes between 2026-09-01 and 2026-11-28) |
| `loan_applications` | 420,000 | Jul 2022 – Nov 2026. Approved 65.9%, rejected 28.1%, cancelled 6.0% |
| `loan_accounts` | 276,792 | One per approved application |
| `loan_performance_core` | 2,490,147 | Dec 2024 – Nov 2026, typed |
| `dlp_loan_performance_raw` | 478,621 | Strings; `dpd = 'N/A'` only in 2026-11, for 2,644 loans disbursed that month |
| `casa_transactions` | 8,583,622 | Jan 2024 – Nov 2026 |
| `cic_inquiries` | 450,000 | Jun 2023 – Nov 2026 |
| `ctl_portfolio_totals` | 96 | 24 months × 4 products |
| `gold_loan_portfolio_monthly` | 83,972 | Reconciles with `ctl_portfolio_totals` in every month |

## Lab 1 · Context-aware coding

| Step | Expected result | Common slip and how to coach |
|---|---|---|
| 1 | Grain: application / transaction / inquiry / **customer version**. Joins on `customer_id`. PII: `full_name`, `national_id`, `phone_number`. Dates: applications 2022-07-01 → 2026-11-30, CASA 2024-01-01 → 2026-11-30, CIC 2023-06 → 2026-11 | Misses SCD2 → ask *"Is customer_id unique in dim_customer?"* |
| 2 | `ft_ascore_casa`: **222,241 rows**, 24 features named `f_casa_<measure>_<agg>_<window>`. 5,305 applications have no CASA history (all zeros); 68,596 have ≥ 5 salary credits in 6 months; average 3-month inflow 25.7 million VND | Inner join (fewer rows); `<=` instead of `<` on `application_date` (leakage); invented codes such as `'C'` or `'SAL'` → ask it to check `SELECT DISTINCT txn_type, direction` |
| 3 | 0 nulls, 0 negatives, unique `application_id`, 0 rows that break 1m ≤ 3m ≤ 6m ≤ 12m | Writes one query per column → ask for a single `UNION ALL` / `stack` query |
| 4 | **126,788 rows** (all applications since 2025-12-01). Code mapping `'SAL'` → `'SALARY'`, `'C'` → `'CR'`. Date conditions in the `LEFT JOIN … ON` clause. Keeping `nvl`, `nvl2` or `decode` is fine: Databricks SQL supports them | Date conditions moved to `WHERE` → **124,943 rows** (1,845 applicants without recent transactions silently dropped). This is the most valuable coaching moment in Lab 1 |
| 5 | Cites `AGENTS.md`: header comment, table `COMMENT`, column comments, naming, no `SELECT *` | If it doesn't mention `AGENTS.md`: check the notebook is opened from the repo folder (the file must be on the folder path) |

**Stretch (bad rate by salary band).** Loans disbursed Jan–Oct 2025, bad = DPD > 90 within 12 months:
no salary credits in 6 months → **7.9%** bad (37,819 loans); 5 or more → **3.4%** (18,379 loans). Payroll customers are clearly lower risk.

Reference solution: `solutions/Lab1_Ascore_Features_SOLUTION` (dry run: about 50 s on serverless).

## Lab 2A · Debug, fix, optimize, schedule

| Step | Expected result |
|---|---|
| 1 · Failure | Section 2 fails: `[CAST_INVALID_INPUT] The value 'N/A' of the type "STRING" cannot be cast to "INT" … SQLSTATE: 22018`. The error text itself suggests `try_cast`. Coach attendees to prefer the **explicit rule** (`'N/A'` → 0) and keep failing on any other bad value |
| 1 · Evidence | **2,644** rows with `'N/A'`, **all** loans disbursed in November 2026 (first installment not due yet) |
| 1 · After the fix | Sections 3–6 run (section 5, the loop, takes about a minute), then section 7 fails: `Reconciliation FAILED for 4 product(s)` |
| 2 · Evidence | Rows: perf **146,216** → after `loan_accounts` 146,216 → after `dim_customer` **187,597** (+28.3%). Outstanding **+28.4%** vs Finance. 49,657 customers have several SCD2 versions |
| 2 · After the fix | Reconciliation ✅ for all 4 products (table below). `is_current` and the as-of join give the same result for 2026-11; only the as-of join is right for restating earlier months |
| 3 · Optimization | Bottlenecks: the Python UDF and the region × product loop (16 sub-plans + 16 `count()` actions). Dry run end to end: **about 88 s → about 20 s**. Time travel `EXCEPT ALL` in both directions = **0 rows**; the output also equals `gold_loan_portfolio_monthly` for 2026-11 (0 rows difference) |
| 4 · Job | Task = the attendee's notebook; serverless; Quartz cron `0 0 6 2 * ?`, time zone `Asia/Ho_Chi_Minh`, **PAUSED**; parameters `catalog`, `snapshot_month` (empty); `max_retries` 1; `email_notifications.on_failure` = attendee. From January 2027, a run stops at once with *"No Finance control totals for <previous month> yet"*: expected, because the synthetic data ends with November 2026 |

**Reconciliation, 2026-11**

| Product | Finance loans | Finance outstanding (tỷ) | Fan-out mart loans (wrong) | Fan-out mart outstanding (tỷ, wrong) |
|---|---:|---:|---:|---:|
| UPL_SAL | 64,149 | 4,767.6 | 82,405 | 6,125.6 |
| UPL_HKD | 29,361 | 2,648.5 | 37,675 | 3,401.9 |
| UPL_TOP | 24,746 | 1,028.7 | 31,705 | 1,320.3 |
| UPL_DIG | 27,960 | 465.4 | 35,812 | 597.2 |
| **Total** | **146,216** | **8,910.2** | 187,597 | 11,445.0 |

Reference solution: `solutions/Portfolio_Mart_Monthly_SOLUTION`.

## Lab 2B · Request → dashboard (November 2026 unless stated)

| KPI | Value |
|---|---|
| Outstanding (dư nợ) | **8,910.2 tỷ** VND (Nov 2025: 7,996.5 → **+11.4%** year on year) |
| Active loans | **146,216** |
| NPL ratio (tỷ lệ nợ xấu) | **3.00%** (stable at about 3.0% for 24 months) |
| Disbursed in the month (giải ngân) | **707.8 tỷ** VND |
| Digital share of disbursement | 10.5% of amount, 33.9% of loan count (Nov 2025: 9.0% and 30.2%) |

| Product | Active loans | Outstanding (tỷ) | NPL ratio | Disbursed (tỷ) |
|---|---:|---:|---:|---:|
| Salary-based personal loan | 64,149 | 4,767.6 | 1.88% | 326.6 |
| Household business loan | 29,361 | 2,648.5 | 4.48% | 206.2 |
| Top-up loan for existing borrowers | 24,746 | 1,028.7 | 2.25% | 100.8 |
| Digital instant loan | 27,960 | 465.4 | **7.81%** | 74.2 |

| Region | Outstanding (tỷ) | NPL ratio |
|---|---:|---:|
| Mekong Delta | 770.0 | **3.95%** |
| South | 3,889.5 | 2.98% |
| Central | 1,178.6 | 2.93% |
| North | 3,072.1 | 2.83% |

**Digital instant loan NPL ratio trend:** about 6.0% in Oct–Nov 2025 → 4.8–4.9% in Feb–Apr 2026 (diluted by the Tết campaign disbursements) → 6.1% (Jul) → 7.2% (Sep) → **7.81% (Nov 2026)**. The Tết 2026 campaign vintage is going bad.

**Top 10 branches by NPL ratio** (outstanding ≥ 50 tỷ): Vĩnh Long 02 4.59% · Cần Thơ 02 4.30% · Quảng Ninh 01 4.29% · Đồng Tháp 01 4.00% · Đà Nẵng 03 3.99% · Cần Thơ 01 3.98% · Quảng Ninh 02 3.84% · An Giang 01 3.81% · Cà Mau 01 3.65% · Khánh Hòa 02 3.58%. Six of the ten are in the Mekong Delta.

**DPD buckets (outstanding, tỷ):** Current 8,249.9 · 1-30 312.0 · 31-60 41.7 · 61-90 39.0 · 91-180 89.2 · 181+ 178.5.

**Three key messages** an attendee should reach:
1. The digital instant loan NPL ratio rose to **7.8%**, driven by the Tết 2026 campaign vintage; it is the only product deteriorating.
2. **Mekong Delta** has the highest NPL ratio (3.95%), and 6 of the top-10 branches are there.
3. The book grew **+11% year on year** to 8,910 tỷ with a stable overall NPL ratio of about **3.0%**.

## Dry-run log (serverless Databricks workspace, December 2026)

| Run | Result | Duration |
|---|---|---|
| `setup/00_setup_workshop` | ✅ | about 4 min |
| `setup/01_validate_setup` | ✅ all checks | about 30 s |
| `labs/00_Start_Here` | ✅ | about 30 s |
| Legacy `Portfolio_Mart_Monthly`, unchanged | ❌ `CAST_INVALID_INPUT` (as designed) | about 35 s |
| Legacy + fix 1 | ❌ reconciliation (as designed) | about 87 s |
| Legacy + fixes 1 and 2 | ✅ | about 88 s |
| `solutions/Portfolio_Mart_Monthly_SOLUTION` | ✅, identical output | about 20 s |
| `solutions/Lab1_Ascore_Features_SOLUTION` | ✅ | about 50 s |
| Legacy `Portfolio_Mart_Monthly` with `snapshot_month = 2026-12` | ❌ *No Finance control totals for 2026-12 yet* (as designed) | about 20 s |
| `setup/99_teardown` with `confirm` empty | Prints the plan, drops nothing (as designed) | about 20 s |

Serverless jobs retried failed tasks once automatically during the dry run. Attendees running interactively are not affected.
