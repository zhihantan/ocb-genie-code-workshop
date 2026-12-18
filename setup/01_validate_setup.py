# Databricks notebook source
# MAGIC %md
# MAGIC # Setup 01 · Validate the workshop environment (facilitators only)
# MAGIC
# MAGIC Run after `00_setup_workshop`, and again on the morning of the workshop. Every check prints ✅ or fails loudly.
# MAGIC The last cell prints the **reference numbers** quoted in `docs/05_answer_key.md`.

# COMMAND ----------

dbutils.widgets.text("catalog", "ocb_genie_code_lab", "Catalog")

# COMMAND ----------

from pyspark.sql import functions as F

CATALOG = dbutils.widgets.get("catalog").strip()
SRC = f"{CATALOG}.lab_data"
spark.conf.set("spark.sql.ansi.enabled", "true")


def check(name, ok, detail=""):
    print(("✅ " if ok else "❌ ") + name + (f"  ({detail})" if detail else ""))
    assert ok, f"Check failed: {name} {detail}"

# COMMAND ----------

# MAGIC %md ## 1 · Objects and row counts

# COMMAND ----------

expected = {  # table: (min rows, max rows)
    "branches": (53, 53), "products": (4, 4), "dim_customer": (200_000, 270_000),
    "loan_applications": (420_000, 420_000), "loan_accounts": (220_000, 360_000),
    "loan_performance_core": (1_500_000, 5_000_000), "dlp_loan_performance_raw": (300_000, 2_500_000),
    "ctl_portfolio_totals": (96, 96), "gold_loan_portfolio_monthly": (20_000, 200_000),
    "casa_transactions": (7_000_000, 11_000_000), "cic_inquiries": (450_000, 450_000),
}
for t, (lo, hi) in expected.items():
    n = spark.table(f"{SRC}.{t}").count()
    check(f"{t} has {n:,} rows", lo <= n <= hi, f"expected {lo:,}-{hi:,}")

mv = spark.sql(f"SELECT MEASURE(outstanding_vnd) AS o FROM {SRC}.mv_loan_portfolio").first().o
check("metric view mv_loan_portfolio answers MEASURE() queries", mv is not None and mv > 0)
stg = [r.tableName for r in spark.sql(f"SHOW TABLES IN {SRC}").collect() if r.tableName.startswith("_stg")]
check("no staging tables left behind", len(stg) == 0, ", ".join(stg))

# COMMAND ----------

# MAGIC %md ## 2 · Integrity: the reference mart reconciles with Finance in every month

# COMMAND ----------

diff = spark.sql(f"""
  SELECT c.snapshot_month, c.product_code, c.active_loan_count, c.total_outstanding_vnd,
         g.loans, g.outstanding
  FROM {SRC}.ctl_portfolio_totals c
  LEFT JOIN (SELECT snapshot_month, product_code, sum(active_loan_count) AS loans, sum(outstanding_vnd) AS outstanding
             FROM {SRC}.gold_loan_portfolio_monthly GROUP BY ALL) g USING (snapshot_month, product_code)
  WHERE g.loans IS NULL OR g.loans <> c.active_loan_count OR g.outstanding <> c.total_outstanding_vnd
""")
check("gold_loan_portfolio_monthly = ctl_portfolio_totals for all 24 months x 4 products", diff.count() == 0)

dup = spark.sql(f"SELECT count(*) - count(DISTINCT loan_id) AS d FROM {SRC}.loan_accounts").first().d
check("loan_accounts.loan_id is unique", dup == 0)
dupc = spark.sql(f"SELECT count(*) AS d FROM (SELECT customer_id FROM {SRC}.dim_customer WHERE is_current GROUP BY 1 HAVING count(*) > 1)").first().d
check("one current version per customer in dim_customer", dupc == 0)
orphan = spark.sql(f"""SELECT count(*) AS n FROM {SRC}.loan_performance_core p LEFT ANTI JOIN {SRC}.loan_accounts l USING (loan_id)""").first().n
check("every core performance row has a loan", orphan == 0)
txn_dup = spark.sql(f"SELECT count(*) - count(DISTINCT txn_id) AS d FROM {SRC}.casa_transactions").first().d
check("casa_transactions.txn_id is unique", txn_dup == 0)

# COMMAND ----------

# MAGIC %md ## 3 · The planted Lab 2A issues reproduce

# COMMAND ----------

na = spark.sql(f"""
  SELECT r.snapshot_month, count(*) AS na_rows, count_if(trunc(l.disbursement_date, 'MM') <> to_date(concat(r.snapshot_month, '-01'))) AS not_new
  FROM {SRC}.dlp_loan_performance_raw r JOIN {SRC}.loan_accounts l USING (loan_id)
  WHERE r.dpd = 'N/A' GROUP BY 1""").collect()
check("issue 1: 'N/A' DPD values exist only in the 2026-11 DLP export", len(na) == 1 and na[0].snapshot_month == "2026-11",
      f"{[(r.snapshot_month, r.na_rows) for r in na]}")
check("issue 1: 'N/A' only for loans disbursed in 2026-11", na[0].not_new == 0)
try:
    spark.sql(f"SELECT CAST(dpd AS INT) AS d FROM {SRC}.dlp_loan_performance_raw WHERE snapshot_month = '2026-11'").agg(F.sum("d")).collect()
    check("issue 1: CAST(dpd AS INT) fails under ANSI mode", False)
except Exception as e:  # noqa: BLE001
    check("issue 1: CAST(dpd AS INT) fails under ANSI mode", "CAST_INVALID_INPUT" in str(e), str(e).split("\n")[0][:90])

inflation = spark.sql(f"""
  WITH perf AS (
    SELECT loan_id, outstanding_principal_vnd FROM {SRC}.loan_performance_core WHERE snapshot_month = DATE'2026-11-01'
    UNION ALL
    SELECT loan_id, CAST(outstanding_principal AS BIGINT) FROM {SRC}.dlp_loan_performance_raw WHERE snapshot_month = '2026-11')
  SELECT sum(p.outstanding_principal_vnd) AS fanout_outstanding,
         (SELECT sum(total_outstanding_vnd) FROM {SRC}.ctl_portfolio_totals WHERE snapshot_month = DATE'2026-11-01') AS finance_outstanding
  FROM perf p JOIN {SRC}.loan_accounts l USING (loan_id) JOIN {SRC}.dim_customer c ON c.customer_id = l.customer_id
""").first()
pct = (inflation.fanout_outstanding / inflation.finance_outstanding - 1) * 100
check("issue 2: joining every SCD2 version inflates 2026-11 outstanding", 10 < pct < 40, f"+{pct:.1f}% vs Finance")
multi = spark.sql(f"SELECT count(*) AS n FROM (SELECT customer_id FROM {SRC}.dim_customer GROUP BY 1 HAVING count(*) > 1)").first().n
print(f"   customers with more than one SCD2 version: {multi:,}")

# COMMAND ----------

# MAGIC %md ## 4 · Reference numbers for the answer key

# COMMAND ----------

nov = "DATE'2026-11-01'"
print("== Lab 1 ==")
print(spark.sql(f"SELECT count(*) AS apps_since_2025 FROM {SRC}.loan_applications WHERE application_date >= DATE'2025-01-01'").first())
print(spark.sql(f"SELECT min(txn_date) AS first_txn, max(txn_date) AS last_txn FROM {SRC}.casa_transactions").first())
display(spark.sql(f"""
  SELECT decision, count(*) AS applications, round(100 * count(*) / sum(count(*)) OVER (), 1) AS pct
  FROM {SRC}.loan_applications GROUP BY 1 ORDER BY 2 DESC"""))

print("== Lab 2A / 2B: November 2026 ==")
display(spark.sql(f"""
  SELECT product_name,
         MEASURE(active_loans)                         AS active_loans,
         round(MEASURE(outstanding_vnd) / 1e9, 1)      AS outstanding_bn_vnd,
         round(MEASURE(npl_ratio) * 100, 2)            AS npl_ratio_pct,
         round(MEASURE(disbursed_amount_vnd) / 1e9, 1) AS disbursed_bn_vnd
  FROM {SRC}.mv_loan_portfolio WHERE snapshot_month = {nov} GROUP BY ALL
  UNION ALL
  SELECT 'TOTAL', MEASURE(active_loans), round(MEASURE(outstanding_vnd) / 1e9, 1), round(MEASURE(npl_ratio) * 100, 2),
         round(MEASURE(disbursed_amount_vnd) / 1e9, 1)
  FROM {SRC}.mv_loan_portfolio WHERE snapshot_month = {nov}
  ORDER BY outstanding_bn_vnd DESC"""))
display(spark.sql(f"""
  SELECT region, round(MEASURE(outstanding_vnd) / 1e9, 1) AS outstanding_bn_vnd, round(MEASURE(npl_ratio) * 100, 2) AS npl_ratio_pct
  FROM {SRC}.mv_loan_portfolio WHERE snapshot_month = {nov} GROUP BY ALL ORDER BY npl_ratio_pct DESC"""))
display(spark.sql(f"""
  SELECT snapshot_month, product_name, round(MEASURE(npl_ratio) * 100, 2) AS npl_ratio_pct
  FROM {SRC}.mv_loan_portfolio GROUP BY ALL ORDER BY snapshot_month, product_name"""))
# Top 10 branches by NPL ratio, ignoring branches below 50 billion VND outstanding (as in the Lab 2B request)
display(spark.sql(f"""
  SELECT branch_name, region, round(o / 1e9, 1) AS outstanding_bn_vnd, round(r * 100, 2) AS npl_ratio_pct
  FROM (SELECT branch_name, region, MEASURE(outstanding_vnd) AS o, MEASURE(npl_ratio) AS r
        FROM {SRC}.mv_loan_portfolio WHERE snapshot_month = {nov} GROUP BY ALL)
  WHERE o >= 50e9 ORDER BY r DESC LIMIT 10"""))
print("✅ Environment ready")
