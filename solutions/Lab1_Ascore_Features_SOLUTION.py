# Databricks notebook source
# MAGIC %md
# MAGIC # SOLUTION · Lab 1: A-score features
# MAGIC
# MAGIC One correct answer per step. Genie Code usually writes the features out longhand; here the repetitive part is
# MAGIC generated with a small Python loop so the pattern is easy to read. Results must match the checks at the end.

# COMMAND ----------

dbutils.widgets.text("catalog", "ocb_genie_code_lab", "Catalog")
dbutils.widgets.text("target_schema", "", "Target schema (empty = your personal schema)")

# COMMAND ----------

import re

catalog = dbutils.widgets.get("catalog").strip()
me = spark.sql("SELECT current_user()").first()[0]
my_schema = dbutils.widgets.get("target_schema").strip() or "u_" + re.sub(r"[^a-z0-9]", "_", me.split("@")[0].lower())
src = f"{catalog}.lab_data"
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{my_schema}")
print(src, "->", f"{catalog}.{my_schema}")

# COMMAND ----------

# MAGIC %md ## Step 1 · Find and understand the data

# COMMAND ----------

display(spark.sql(f"""
  SELECT table_name, comment FROM system.information_schema.tables
  WHERE table_catalog = '{catalog}' AND table_schema = 'lab_data' AND table_name IN
        ('loan_applications', 'casa_transactions', 'cic_inquiries', 'dim_customer', 'loan_accounts')"""))
display(spark.sql(f"""
  SELECT 'loan_applications' AS t, count(*) AS rows, count(DISTINCT application_id) AS keys, min(application_date) AS min_d, max(application_date) AS max_d FROM {src}.loan_applications
  UNION ALL SELECT 'casa_transactions', count(*), count(DISTINCT txn_id), min(txn_date), max(txn_date) FROM {src}.casa_transactions
  UNION ALL SELECT 'cic_inquiries', count(*), count(DISTINCT inquiry_id), min(inquiry_date), max(inquiry_date) FROM {src}.cic_inquiries
  UNION ALL SELECT 'dim_customer', count(*), count(DISTINCT customer_id), min(valid_from), max(valid_from) FROM {src}.dim_customer"""))
# Joins: loan_applications.customer_id = casa_transactions.customer_id = cic_inquiries.customer_id = dim_customer.customer_id (SCD2)
#        loan_applications.loan_id = loan_accounts.loan_id (approved only)

# COMMAND ----------

# MAGIC %md ## Step 2 · Window features: 6 measures × 4 windows = 24 features

# COMMAND ----------

windows = [1, 3, 6, 12]
measures = {  # name: (aggregate, value expression, filter)
    "inflow_sum": ("SUM", "t.amount_vnd", "t.direction = 'CR'"),
    "outflow_sum": ("SUM", "t.amount_vnd", "t.direction = 'DR'"),
    "salary_sum": ("SUM", "t.amount_vnd", "t.txn_type = 'SALARY'"),
    "salary_cnt": ("COUNT", "t.txn_id", "t.txn_type = 'SALARY'"),
    "txn_cnt": ("COUNT", "t.txn_id", "TRUE"),
    "atm_cnt": ("COUNT", "t.txn_id", "t.txn_type = 'ATM_WITHDRAWAL'"),
}
features = []
for name, (agg, value, cond) in measures.items():
    for w in windows:
        expr = f"{agg}(CASE WHEN {cond} AND t.txn_date >= add_months(a.application_date, -{w}) THEN {value} END)"
        features.append(f"    COALESCE({expr}, 0) AS f_casa_{name}_{w}m")
feature_list = ",\n".join(features)

feature_sql = f"""
-- Purpose : A-score CASA features, one row per application since 2025-01-01
-- Inputs  : {src}.loan_applications, {src}.casa_transactions
-- Output  : {catalog}.{my_schema}.ft_ascore_casa
-- Grain   : application_id. Windows of 1/3/6/12 months strictly before application_date (no leakage)
CREATE OR REPLACE TABLE {catalog}.{my_schema}.ft_ascore_casa
COMMENT 'A-score CASA features: one row per application since 2025-01-01, windows of 1/3/6/12 months strictly before application_date'
AS
WITH apps AS (
  SELECT application_id, customer_id, application_date
  FROM {src}.loan_applications
  WHERE application_date >= DATE'2025-01-01'
)
SELECT
    a.application_id,
    a.customer_id,
    a.application_date,
{feature_list}
FROM apps a
LEFT JOIN {src}.casa_transactions t
  ON  t.customer_id = a.customer_id
  AND t.txn_date >= add_months(a.application_date, -12)
  AND t.txn_date <  a.application_date
GROUP BY a.application_id, a.customer_id, a.application_date
"""
print(feature_sql[:1500], "...")
spark.sql(feature_sql)
ft = f"{catalog}.{my_schema}.ft_ascore_casa"
display(spark.sql(f"SELECT count(*) AS rows, count(DISTINCT application_id) AS apps FROM {ft}"))

# COMMAND ----------

# MAGIC %md ## Step 3 · Column-by-column quality checks

# COMMAND ----------

cols = [c for c in spark.table(ft).columns if c.startswith("f_")]
checks = "\nUNION ALL\n".join(
    f"SELECT '{c}' AS column_name, count_if({c} IS NULL) AS nulls, count_if({c} < 0) AS negatives, "
    f"min({c}) AS min_value, max({c}) AS max_value, round(avg({c}), 1) AS avg_value FROM {ft}" for c in cols)
display(spark.sql(checks))
display(spark.sql(f"SELECT count(*) - count(DISTINCT application_id) AS duplicate_application_ids FROM {ft}"))
# Logical checks: every measure must be monotonic over the windows (1m <= 3m <= 6m <= 12m)
order_checks = ",\n  ".join(
    f"count_if(NOT (f_casa_{m}_1m <= f_casa_{m}_3m AND f_casa_{m}_3m <= f_casa_{m}_6m AND f_casa_{m}_6m <= f_casa_{m}_12m)) AS {m}_out_of_order"
    for m in measures)
display(spark.sql(f"SELECT\n  {order_checks}\nFROM {ft}"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 4 · Legacy Oracle → Databricks SQL
# MAGIC Things a correct conversion gets right:
# MAGIC - `(+)` outer join → `LEFT JOIN`, with the conditions on `t` **in the `ON` clause**. Moving them to `WHERE` silently turns it into an inner join and drops applicants with no transactions.
# MAGIC - Code values differ between systems: `'SAL'` → `txn_type = 'SALARY'`, `DR_CR_IND = 'C'` → `direction = 'CR'` (check with `SELECT DISTINCT`).
# MAGIC - `NVL` → `coalesce`, `DECODE` → `CASE WHEN` (or Spark's `decode`), `TO_CHAR(d, 'YYYYMM')` → `date_format(d, 'yyyyMM')`,
# MAGIC   `TRUNC(d1) - TRUNC(d2)` → `datediff(d1, d2)`, `NVL2(x, a, b)` → `CASE WHEN x IS NOT NULL THEN a ELSE b END`, `TO_DATE('01/12/2025', 'DD/MM/YYYY')` → `DATE'2025-12-01'`.

# COMMAND ----------

converted = f"""
SELECT a.application_id                                                                      AS app_id,
       a.customer_id                                                                         AS cust_no,
       COALESCE(SUM(CASE WHEN t.txn_type = 'SALARY' THEN t.amount_vnd ELSE 0 END), 0)        AS sal_amt_6m,
       COUNT(DISTINCT CASE WHEN t.txn_type = 'SALARY' THEN date_format(t.txn_date, 'yyyyMM') END) AS sal_months_6m,
       CASE WHEN MAX(t.txn_date) IS NOT NULL
            THEN datediff(a.application_date, MAX(t.txn_date)) END                           AS days_since_last_txn,
       ROUND(COALESCE(SUM(CASE WHEN t.direction = 'CR' THEN t.amount_vnd ELSE 0 END), 0) / 6, -3) AS avg_monthly_inflow_6m
FROM {src}.loan_applications a
LEFT JOIN {src}.casa_transactions t
  ON  t.customer_id = a.customer_id
  AND t.txn_date >= add_months(a.application_date, -6)
  AND t.txn_date <  a.application_date
WHERE a.application_date >= DATE'2025-12-01'
  AND a.product_code LIKE 'UPL%'
GROUP BY a.application_id, a.customer_id, a.application_date
ORDER BY sal_amt_6m DESC NULLS LAST
"""
conv = spark.sql(converted)
display(conv.limit(20))
n_conv = conv.count()
n_apps = spark.sql(f"SELECT count(*) AS n FROM {src}.loan_applications WHERE application_date >= DATE'2025-12-01'").first().n
print(f"Converted query returns {n_conv:,} rows = {n_apps:,} applications since 2025-12-01 (outer join preserved: {n_conv == n_apps})")

# COMMAND ----------

# MAGIC %md ## Checks used in the answer key

# COMMAND ----------

display(spark.sql(f"""
  SELECT count(*)                                         AS rows,
         count_if(f_casa_txn_cnt_12m = 0)                 AS apps_without_casa_history,
         count_if(f_casa_salary_cnt_6m >= 5)              AS apps_with_regular_salary,
         round(avg(f_casa_inflow_sum_3m) / 1e6, 1)        AS avg_inflow_3m_mn_vnd
  FROM {ft}"""))
