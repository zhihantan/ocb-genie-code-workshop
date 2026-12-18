# Lab 2A · Debug, fix, optimize and schedule a pipeline, under your supervision (40 min)

**Track:** Data Engineering & Platform (and anyone who maintains jobs).

**OCB use cases covered**

- *Understand code context to debug, create jobs and act on Databricks under user supervision (agent mode)*
- *Fix code, debug quickly and optimize end-to-end data processing flows*: fast debugging, in-place fix with diff review, performance tuning, before/after validation
- *Debug data quality issues and optimize queries*: find which source affects the result, find the slow step

| Before (today) | With Genie Code |
|---|---|
| Read the error log, copy it into an AI tool, try fixes one by one | **Diagnose Error** reads the error, the notebook and the tables, and proposes a fix in a diff |
| Run each table one by one to see which one is wrong | Genie Code checks row counts at each step and shows which join changes them |
| Optimize from personal experience; compare before/after by hand | It finds the bottleneck, rewrites it, and proves the output is identical with Delta time travel |
| Configure every job setting in the Jobs UI | Describe the schedule once; review and approve the job it creates |

## Setup (3 min)

1. **Switch to "Ask first".** Genie Code panel → ⋮ **More** → ⚙ **Settings** → **Actions** → **Ask first**.
   From now on you approve every tool call (run a query, edit a cell, run a cell). This is the *"user reviews and approves each step"* in OCB's use case.
2. Open **`Portfolio_Mart_Monthly`** in this folder and read the header: ticket DATA-1184 lists three problems.
3. Connect to **serverless** and click **Run all**.

> You are working in **your own copy** of the notebook, writing to **your own schema**. Nothing you do affects anyone else.

---

## Step 1 · Fix the failing run (7 min)

**Run all** stops in section 2 with:

```
[CAST_INVALID_INPUT] The value 'N/A' of the type "STRING" cannot be cast to "INT" ...
```

Click **Diagnose Error** in the cell results. Genie Code explains the cause and proposes a fix. **Before you accept**, ask:

```
Before you change anything: which loans have dpd = 'N/A' in the 2026-11 DLP file? Are they only loans disbursed in that month? Show me the evidence with a query.
```

> 🇻🇳 `Trước khi sửa: những khoản vay nào có dpd = 'N/A' trong file DLP tháng 2026-11? Có phải chỉ là các khoản giải ngân trong chính tháng đó không? Cho tôi xem bằng chứng bằng một câu truy vấn.`

✅ **What good looks like**
- **2,644** rows have `dpd = 'N/A'`, and **all** of them are loans disbursed in November 2026: the first installment is not due yet. That is a format change in the DLP export (earlier files sent `0`).
- The fix maps `'N/A'` to `0` **explicitly** (`CASE WHEN dpd = 'N/A' THEN 0 ELSE CAST(dpd AS INT) END`), so any *other* bad value still stops the job.
  A blanket `try_cast(dpd AS INT)` would hide the next format change by writing NULLs; `AGENTS.md` says to use `try_cast` only with a documented rule.

🧑‍⚖️ **Your decision, not Genie Code's:** *"N/A means not yet due, so DPD = 0"* is a business rule. Approve it only once the evidence supports it.

Accept the fix, then **Run all** again. Section 5 is slow (about a minute), and then section 7 fails:

```
AssertionError: Reconciliation FAILED for 4 product(s): ... does not match Finance control totals for 2026-11
```

---

## Step 2 · Find why the numbers are too high (10 min)

Start a **new chat** in the notebook's Genie Code panel:

```
The mart for 2026-11 does not reconcile with Finance (@ctl_portfolio_totals): outstanding is too high for every product. Find which input table or join causes the difference by checking row counts at each step of this notebook. Show me the evidence first; don't change the notebook yet.
```

> 🇻🇳 `Mart tháng 2026-11 không khớp với số liệu Tài chính (@ctl_portfolio_totals): dư nợ của mọi sản phẩm đều cao hơn. Hãy tìm bảng đầu vào hoặc phép join nào gây ra chênh lệch bằng cách kiểm tra số dòng ở từng bước của notebook này. Cho tôi xem bằng chứng trước, chưa sửa notebook.`

Approve each query it wants to run, and read the results as they come in.

✅ **What good looks like**
- Row counts per step: the loans in `perf` stay the same through the join with `loan_accounts`, then **jump from 146,216 to 187,597 rows (+28%)** after the join with `dim_customer`.
- Root cause: `dim_customer` is **SCD Type 2** since the September 2026 CRM migration. **49,657** customers have more than one row, so each of their loans is counted once per version.

Then:

```
Fix the customer join so each loan matches the customer version valid at the end of the snapshot month. Re-run the notebook and show the reconciliation.
```

> 🇻🇳 `Sửa phép join khách hàng để mỗi khoản vay chỉ khớp với phiên bản khách hàng còn hiệu lực vào cuối tháng snapshot. Chạy lại notebook và cho xem kết quả đối soát.`

✅ **What good looks like.** The join adds `valid_from <= last_day(snapshot_month) AND (valid_to IS NULL OR valid_to > last_day(snapshot_month))`, and section 7 prints **✅ reconciles with Finance control totals** for all 4 products.

🧑‍⚖️ If Genie Code uses `is_current = true` instead, ask: *"What is the difference between is_current and the version valid at month end if I re-run September 2026?"* For the latest month the results are the same; for restating history, only the as-of join is correct.

---

## Step 3 · Make it fast, and prove nothing changed (10 min)

The output is now correct; keep that version as the baseline. In a **new chat**:

```
This notebook takes about a minute and a half for one month. Find the bottleneck and optimize it without changing the output. Run it, report the new runtime, then use @ocb-reconciliation to prove the new gold_portfolio_monthly is identical to the previous version of the table.
```

> 🇻🇳 `Notebook này mất khoảng một phút rưỡi cho một tháng dữ liệu. Hãy tìm điểm nghẽn và tối ưu mà không làm thay đổi kết quả. Chạy lại, báo thời gian chạy mới, sau đó dùng @ocb-reconciliation để chứng minh bảng gold_portfolio_monthly mới giống hệt phiên bản trước của bảng.`

✅ **What good looks like**
- Bottlenecks found: (1) the **Python UDF** for the DPD bucket processes rows one at a time in Python; (2) the **region × product loop** re-runs the whole join 16 times, plus 16 `count()` actions just for logging.
- Rewrite: a native `CASE WHEN` and **one** set-based `GROUP BY`. Runtime goes from **about 1.5 minutes** to **about 20 seconds**.
- Proof (from the skill): Delta time travel `EXCEPT ALL` in both directions returns **0 rows**, totals by product are identical, Finance reconciliation still passes → **PASS**.

💡 For SQL-only tuning, select a SQL cell and type `/optimize`. To see where time goes, open **See performance → query profile** under a cell's output.

---

## Step 4 · Schedule it (7 min, flex step)

Running late? Finish Step 3 first: the facilitator shows this step during the wrap-up.

```
Create a Lakeflow job named "<your name> · portfolio mart monthly" that runs this notebook on serverless compute on the 2nd of every month at 06:00 Asia/Ho_Chi_Minh, with the job parameters catalog = ocb_genie_code_lab and snapshot_month empty (the notebook then uses the previous month), 1 retry, and an e-mail to me on failure. Keep the schedule paused and don't run it.
```

> 🇻🇳 `Tạo một Lakeflow job tên "<tên bạn> · portfolio mart monthly" chạy notebook này trên serverless vào 06:00 ngày 2 hằng tháng theo giờ Asia/Ho_Chi_Minh, với tham số job catalog = ocb_genie_code_lab và snapshot_month để trống (notebook sẽ tự lấy tháng trước), retry 1 lần, gửi e-mail cho tôi khi chạy lỗi. Để lịch ở trạng thái tạm dừng (paused) và không chạy job.`

✅ **What good looks like.** Genie Code asks for approval to create the job and returns a link. In **Jobs & Pipelines**, check:
the task points to your notebook · compute is serverless · schedule is monthly on the 2nd at 06:00 Asia/Ho_Chi_Minh and **paused** · retries = 1 · failure e-mail to you · parameters `catalog` and `snapshot_month`.

⚠️ **Don't run the job.** With `snapshot_month` empty it builds the previous calendar month, and the synthetic data ends with November 2026. From January 2027, a run stops at once with *"No Finance control totals for … yet"*. That check is deliberate: the notebook never builds a month that Finance has not closed.

🔍 If Genie Code walks you through the Jobs UI instead of creating the job, ask it for the exact settings, create the job yourself in **Jobs & Pipelines → Create → Job** (about 3 minutes), then ask it to check your job against the prompt. Writing the same job as bundle YAML is a stretch goal.

💡 **Production path** (wrap-up topic): production jobs are defined in Git as bundles, reviewed in a merge request, and deployed by CI/CD **as a service principal**. Genie Code helps write and review that YAML; people approve and merge it.

---

## Stretch goals

- *"Write this job as a bundle resource file `resources/portfolio_mart.job.yml` that our CI/CD can deploy to PILOT and PROD as a service principal."*
- *"Write one partition per month with `replaceWhere` instead of overwriting the whole table."*
- *"Add a data-contract check for the DLP feed (allowed DPD values, numeric amounts) that fails with a clear message."* Bonus: as a Lakeflow Spark Declarative Pipeline with expectations.
- Open your Git folder's **changes** dialog and review the diff Genie Code made to the notebook. **Don't commit** to the workshop repo.
- *"Create a Genie Code scheduled task that runs on the 2nd of every month at 08:00 Asia/Ho_Chi_Minh, checks the last run of my portfolio mart job and its reconciliation, and e-mails me only if something failed."* Scheduled tasks run as you and use your Genie allowance every time they run, so **delete it** at the end of the session (full-page Genie Code → **Schedules**).

## Debrief (facilitator, 2 min)

- Which decisions did you make that Genie Code could not make for you? (The `N/A` business rule, as-of versus current, when to commit.)
- Which approvals did you skip or reject, and why?
