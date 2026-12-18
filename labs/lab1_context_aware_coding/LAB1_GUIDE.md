# Lab 1 · Context-aware coding with Genie Code (35 min, everyone)

**OCB use cases covered**

- *Coding assistant built into Databricks for small, repetitive tasks* (Data Engineering & Platform): syntax help, structured code generation, bulk statements for many columns and periods (1M/3M/6M/12M), Oracle → Spark SQL, conventions.
- *Data mapping and exploration for the A-score model* (Data Science): ask Genie Code about the data catalog first.

| Before (today) | With Genie Code |
|---|---|
| Copy code into an external chat tool, then fix table and column names by hand | Genie Code reads Unity Catalog: real table names, columns, comments and data |
| Switch between windows; paste internal schemas outside the bank | Everything stays in the workspace, under your Unity Catalog permissions |
| Write 24 near-identical feature expressions by hand | Describe the pattern once; Genie Code writes and runs them |
| Each person formats code their own way | Team conventions in `AGENTS.md` apply automatically |

**Setup (1 min).** Open `Lab1_Ascore_Features` in this folder, connect to **serverless**, run the first two cells.
Approval mode: keep **Auto-approve** (the default).
Every prompt below is in English and Vietnamese; use whichever you prefer. Keep table and column names exactly as in Unity Catalog.

---

## Step 1 · Find and understand the data (5 min)

This step is **chat only**: the answers appear in the Genie Code panel, and nothing needs to go in the notebook. Genie Code may run a few queries to check keys and date ranges. If it adds a cell to the notebook anyway, that's fine: keep it under Step 1 or delete it.

In the Genie Code panel (✨, top right):

```
/findTables tables for building an A-score for unsecured consumer loans: loan applications, current account transactions and credit bureau inquiries
```

> 🇻🇳 `/findTables các bảng để xây dựng mô hình A-score cho vay tiêu dùng tín chấp: hồ sơ vay, giao dịch tài khoản thanh toán và tra cứu thông tin tín dụng CIC`

Then:

```
For @loan_applications, @casa_transactions, @cic_inquiries and @dim_customer: what is the grain of each table, how do they join, which columns are PII, and what date range does each table cover? Answer in one table. Don't write a notebook cell.
```

> 🇻🇳 `Với @loan_applications, @casa_transactions, @cic_inquiries và @dim_customer: mỗi bảng có độ chi tiết (grain) là gì, nối với nhau bằng cột nào, cột nào là dữ liệu cá nhân (PII), và dữ liệu của mỗi bảng từ ngày nào đến ngày nào? Trả lời bằng một bảng, không viết cell.`

✅ **What good looks like**
- Grain: one row per application / transaction / inquiry, and **one row per customer version** in `dim_customer` (SCD Type 2, so several rows per customer).
- Joins on `customer_id`; `loan_applications.loan_id` → `loan_accounts` for approved applications.
- PII: `full_name`, `national_id`, `phone_number`.
- Dates: applications Jul 2022 – Nov 2026, CASA Jan 2024 – Nov 2026, CIC Jun 2023 – Nov 2026.

💡 Genie Code answered from the Unity Catalog comments and by querying the data. This is the information you would otherwise ask the data governance contact for, so **good comments in UC make Genie Code better for everyone**.

---

## Step 2 · Generate the window features (8 min)

Click into the **Step 2** cell, press `Cmd + I` (Mac) or `Ctrl + I` (Windows), or use the panel:

```
Write a SQL statement that creates the table ft_ascore_casa in my personal schema, with one row per application in @loan_applications since 2025-01-01 and these features from @casa_transactions for windows of 1, 3, 6 and 12 months strictly before application_date: total inflow, total outflow, salary amount, number of salary credits, number of transactions, number of ATM withdrawals. Use 0 when there are no transactions. Run it and show the row count.
```

> 🇻🇳 `Viết câu lệnh SQL tạo bảng ft_ascore_casa trong schema cá nhân của tôi: mỗi dòng là một hồ sơ trong @loan_applications từ ngày 2025-01-01, với các đặc trưng từ @casa_transactions trong cửa sổ 1, 3, 6 và 12 tháng trước application_date (không tính ngày nộp hồ sơ): tổng tiền vào, tổng tiền ra, tổng tiền lương, số lần nhận lương, số giao dịch, số lần rút tiền ATM. Nếu không có giao dịch thì ghi 0. Chạy câu lệnh và cho xem số dòng.`

✅ **What good looks like**
- 24 feature columns named like `f_casa_inflow_sum_3m`, `f_casa_salary_cnt_6m`. That naming comes from `AGENTS.md`, not from your prompt.
- Window conditions `txn_date >= add_months(application_date, -N)` **and** `txn_date < application_date` (no leakage).
- A `LEFT JOIN`, so applicants without CASA history are kept with zeros.
- Real code values: `direction = 'CR' / 'DR'`, `txn_type = 'SALARY'`, `'ATM_WITHDRAWAL'`.
- Row count = **222,241** applications.

🔍 **Verify.** If the row count is lower, ask Genie Code: *"Why is the row count lower than the number of applications since 2025-01-01?"* (usually an inner join).

---

## Step 3 · Column-by-column quality checks (5 min)

```
For every feature column of ft_ascore_casa, generate and run one query that returns per column: null count, negative count, min, max and average. Also check that application_id is unique and that each 1m value <= 3m <= 6m <= 12m.
```

> 🇻🇳 `Với mọi cột đặc trưng của ft_ascore_casa, viết và chạy một câu truy vấn trả về cho từng cột: số giá trị null, số giá trị âm, min, max và trung bình. Kiểm tra thêm application_id là duy nhất và giá trị 1m <= 3m <= 6m <= 12m.`

✅ **What good looks like.** One query covering all 24 columns (a `UNION ALL` or `stack`), then: 0 nulls, 0 negatives, unique `application_id`, 0 rows that break the window order.

💡 This is the *"null/duplicate checks for each column"* task from OCB's list: 24 near-identical blocks, written and run in seconds.

---

## Step 4 · Convert the legacy Oracle query (7 min)

Click into the Oracle cell (Step 4), then `Cmd/Ctrl + I` or the panel:

```
Convert this Oracle SQL to Databricks SQL using the equivalent Unity Catalog tables in ocb_genie_code_lab.lab_data. Look up the real values of txn_type and direction before you map the 'SAL' and 'C' codes. Keep the outer join semantics. Explain every change in a short table, then run the converted query.
```

> 🇻🇳 `Chuyển câu SQL Oracle này sang Databricks SQL, dùng các bảng tương ứng trong Unity Catalog ocb_genie_code_lab.lab_data. Hãy tra giá trị thực tế của txn_type và direction trước khi ánh xạ mã 'SAL' và 'C'. Giữ nguyên ngữ nghĩa outer join. Giải thích từng thay đổi bằng một bảng ngắn, sau đó chạy câu truy vấn đã chuyển.`

✅ **What good looks like**
- `(+)` → `LEFT JOIN` **with the date conditions in the `ON` clause**, not in `WHERE`.
- `'SAL'` → `'SALARY'` and `'C'` → `'CR'`, found by querying the distinct values.
- `TO_CHAR(d, 'YYYYMM')` → `date_format(d, 'yyyyMM')`, `TRUNC(a) - TRUNC(b)` → `datediff(a, b)`, `TO_DATE('01/12/2025', 'DD/MM/YYYY')` → `DATE'2025-12-01'`.
- `NVL`, `NVL2` and `DECODE` either kept (Databricks SQL supports all three) or rewritten as `coalesce` and `CASE WHEN`. Both are correct.
- The result has **126,788** rows: every application since 2025-12-01, including those with no transactions.

🔍 **The trap.** If the date filters end up in `WHERE`, the outer join silently becomes an inner join and rows disappear. Ask: *"Did the conversion keep the outer join? Prove it with a row count."*

💡 Want to understand old code first? Select the Oracle cell and type `/explain` (add *"line by line"* for detail).
For whole migration projects with hundreds of scripts, Databricks offers **Genie Migrate**, which is built on Genie Code.

---

## Step 5 · Make it follow OCB conventions (5 min, flex step)

Running late? Finish Step 4 first: the facilitator shows this step from the front just before the break.

1. Open **`AGENTS.md`** at the root of this repo (1 min). The team writes conventions once; Genie Code reads the file for every notebook below that folder.
2. Start a **new chat** and ask:

```
Review my ft_ascore_casa query against the conventions you follow in this folder. List every deviation, then rewrite it with the header comment, a table comment and column comments.
```

> 🇻🇳 `Rà soát câu truy vấn ft_ascore_casa của tôi theo các quy ước bạn đang áp dụng trong thư mục này. Liệt kê mọi điểm chưa đúng, sau đó viết lại kèm comment đầu câu lệnh, comment cho bảng và comment cho từng cột.`

3. Then: *"Which instructions and skills are you using in this chat?"*

✅ **What good looks like.** Genie Code quotes the `AGENTS.md` rules (header block, `COMMENT`s, naming, no `SELECT *`) and adds table and column comments.
It names `AGENTS.md` (and the skills you registered in Start Here) as its context.

💡 **Four ways to share standards with Genie Code** (more in `genie_code/README.md`):

| Where | Who it applies to | Who maintains it |
|---|---|---|
| `AGENTS.md` in a Git folder | Everyone who opens files in that repo | The repo's team, through code review |
| User instructions (`.assistant_instructions.md`) | Just you | You |
| Workspace instructions and workspace skills | Everyone in the workspace | Workspace admins |
| Memory (*"Remember that…"*) | Just you | Genie Code, on request |

---

## Stretch goals

- The same pattern for a second source:

  ```
  Add the same four windows for credit bureau inquiries from @cic_inquiries in a separate table ft_ascore_cic: total inquiries, inquiries by banks, inquiries by finance companies.
  ```

  > 🇻🇳 `Thêm 4 cửa sổ thời gian tương tự cho dữ liệu tra cứu CIC từ @cic_inquiries vào bảng riêng ft_ascore_cic: tổng số lần tra cứu, số lần tra cứu bởi ngân hàng, số lần tra cứu bởi công ty tài chính.`
- Convert your Step 2 SQL to PySpark and back. Ask Genie Code which version it would schedule, and why.
- Turn the feature build into an incremental `MERGE INTO` that only processes new applications.
- Ask: *"Define the bad flag (ever more than 90 DPD within 12 months of disbursement) and show the bad rate by band of f_casa_salary_cnt_6m."* Payroll customers should show a clearly lower bad rate.

## Debrief (facilitator, 2 min)

- What did Genie Code know that an external chat tool could not?
- Where did you have to correct it, and how did you notice?
