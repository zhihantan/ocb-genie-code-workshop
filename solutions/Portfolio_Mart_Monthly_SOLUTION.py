# Databricks notebook source
# MAGIC %md
# MAGIC # SOLUTION · Monthly unsecured-loan portfolio mart (fixed and optimized)
# MAGIC
# MAGIC Reference answer for Lab 2A. Try the lab with Genie Code first; your version can differ and still be correct
# MAGIC as long as it **reconciles with Finance** and **matches the previous output row for row** after the optimization.
# MAGIC
# MAGIC | Issue in the legacy notebook | Root cause | Fix |
# MAGIC |---|---|---|
# MAGIC | 1. Run fails with `CAST_INVALID_INPUT` | From the 2026-11 export, DLP sends `dpd = 'N/A'` for loans disbursed in the month (first installment not yet due) | An explicit business rule: `'N/A'` means not yet due, so DPD = 0 (`CASE WHEN dpd = 'N/A' THEN 0 ELSE CAST(dpd AS INT) END`). Any other non-numeric value still stops the run |
# MAGIC | 2. Outstanding +28% vs Finance | `dim_customer` became SCD Type 2 in Sep 2026; the join on `customer_id` matches every version, so loans are duplicated | Join the customer version valid at month end |
# MAGIC | 3. Slow | Python UDF for the DPD bucket, plus a driver-side loop that re-runs the whole join for every region × product | Native `CASE WHEN` and one set-based aggregation |

# COMMAND ----------

dbutils.widgets.text("catalog", "ocb_genie_code_lab", "Catalog")
dbutils.widgets.text("snapshot_month", "2026-11", "Snapshot month (yyyy-MM, empty = previous month)")
dbutils.widgets.text("target_schema", "", "Target schema (empty = your personal schema)")

# COMMAND ----------

import re
import time
from datetime import date, timedelta
from pyspark.sql import functions as F

spark.conf.set("spark.sql.ansi.enabled", "true")

catalog = dbutils.widgets.get("catalog").strip()
snapshot_month = dbutils.widgets.get("snapshot_month").strip()
if not snapshot_month:  # scheduled runs: previous calendar month
    snapshot_month = (date.today().replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
snapshot_date = f"{snapshot_month}-01"

src = f"{catalog}.lab_data"
me = spark.sql("SELECT current_user()").first()[0]
target_schema = dbutils.widgets.get("target_schema").strip() or "u_" + re.sub(r"[^a-z0-9]", "_", me.split("@")[0].lower())
target = f"{catalog}.{target_schema}.gold_portfolio_monthly"
# Never build a month that Finance has not closed (scheduled runs on the 2nd process the previous month)
if spark.table(f"{src}.ctl_portfolio_totals").filter(F.col("snapshot_month") == F.lit(snapshot_date).cast("date")).isEmpty():
    raise ValueError(f"No Finance control totals for {snapshot_month} yet: run this notebook after month-end close")
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{target_schema}")
print(f"Building {target} for snapshot month {snapshot_month}")
t0 = time.time()

# COMMAND ----------

# MAGIC %md ### Fix 1 · Make the DLP 'N/A' rule explicit, and check the assumption before trusting it

# COMMAND ----------

# Assumption confirmed with the DLP team: 'N/A' is only sent for loans disbursed in the snapshot month.
check = spark.sql(f"""
  SELECT count(*) AS na_rows,
         count_if(trunc(l.disbursement_date, 'MM') <> DATE'{snapshot_date}') AS na_rows_not_new
  FROM {src}.dlp_loan_performance_raw r
  JOIN {src}.loan_accounts l USING (loan_id)
  WHERE r.snapshot_month = '{snapshot_month}' AND r.dpd = 'N/A'
""").first()
print(f"'N/A' rows: {check.na_rows:,} (of which not disbursed this month: {check.na_rows_not_new})")
assert check.na_rows_not_new == 0, "Unexpected 'N/A' DPD on an older loan: stop and ask the DLP team"

perf = spark.sql(f"""
  SELECT snapshot_month, loan_id, outstanding_principal_vnd, dpd, 'CORE' AS source_system
  FROM {src}.loan_performance_core
  WHERE snapshot_month = DATE'{snapshot_date}'
  UNION ALL
  SELECT to_date(concat(snapshot_month, '-01'))               AS snapshot_month,
         loan_id,
         CAST(outstanding_principal AS BIGINT)                  AS outstanding_principal_vnd,
         CASE WHEN dpd = 'N/A' THEN 0                           -- not yet due (DLP format since 2026-11)
              ELSE CAST(dpd AS INT) END                         AS dpd,   -- anything else non-numeric still fails loudly
         'DLP'                                                  AS source_system
  FROM {src}.dlp_loan_performance_raw
  WHERE snapshot_month = '{snapshot_month}'
""")
perf.createOrReplaceTempView("perf")

# COMMAND ----------

# MAGIC %md ### Fix 2 + 3 · As-of customer join, native DPD buckets, one set-based aggregation

# COMMAND ----------

mart = spark.sql(f"""
  WITH enriched AS (
    SELECT p.snapshot_month, p.loan_id, p.outstanding_principal_vnd, p.dpd,
           l.product_code, l.branch_code, l.channel, l.disbursement_date, l.principal_amount_vnd,
           c.segment AS customer_segment
    FROM perf p
    JOIN {src}.loan_accounts l ON l.loan_id = p.loan_id
    JOIN {src}.dim_customer  c ON c.customer_id = l.customer_id
                               -- SCD2: the customer version valid at month end (one row per loan)
                              AND c.valid_from <= last_day(p.snapshot_month)
                              AND (c.valid_to IS NULL OR c.valid_to > last_day(p.snapshot_month))
  )
  SELECT e.snapshot_month, b.region, b.province, e.branch_code, b.branch_name, e.product_code, pr.product_name,
         e.channel, e.customer_segment,
         CASE WHEN e.dpd = 0 THEN 'Current' WHEN e.dpd <= 30 THEN '1-30' WHEN e.dpd <= 60 THEN '31-60'
              WHEN e.dpd <= 90 THEN '61-90' WHEN e.dpd <= 180 THEN '91-180' ELSE '181+' END        AS dpd_bucket,
         count(*)                                                                                     AS active_loan_count,
         sum(e.outstanding_principal_vnd)                                                             AS outstanding_vnd,
         sum(CASE WHEN e.dpd > 90 THEN e.outstanding_principal_vnd ELSE 0 END)                        AS npl_outstanding_vnd,
         sum(CASE WHEN trunc(e.disbursement_date, 'MM') = e.snapshot_month THEN 1 ELSE 0 END)          AS disbursed_count,
         sum(CASE WHEN trunc(e.disbursement_date, 'MM') = e.snapshot_month
                  THEN e.principal_amount_vnd ELSE 0 END)                                             AS disbursed_amount_vnd
  FROM enriched e
  JOIN {src}.branches b  ON b.branch_code = e.branch_code
  JOIN {src}.products pr ON pr.product_code = e.product_code
  GROUP BY ALL
""")

mart.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(target)
print(f"Wrote {spark.table(target).count():,} rows to {target} in {time.time() - t0:,.1f}s")

# COMMAND ----------

# MAGIC %md ### Reconcile with Finance control totals (unchanged check)

# COMMAND ----------

ctl = spark.table(f"{src}.ctl_portfolio_totals").filter(F.col("snapshot_month") == F.lit(snapshot_date).cast("date"))
out = (spark.table(target).groupBy("product_code")
       .agg(F.sum("active_loan_count").alias("mart_loans"), F.sum("outstanding_vnd").alias("mart_outstanding_vnd")))
recon = (ctl.select("product_code", "active_loan_count", "total_outstanding_vnd")
         .join(out, "product_code", "full_outer")
         .withColumn("diff_loans", F.col("mart_loans") - F.col("active_loan_count"))
         .withColumn("diff_outstanding_pct", F.round((F.col("mart_outstanding_vnd") / F.col("total_outstanding_vnd") - 1) * 100, 2))
         .orderBy("product_code"))
display(recon)
failed = recon.filter((F.col("diff_loans") != 0) | (F.abs(F.col("diff_outstanding_pct")) > 0.1) | F.col("mart_loans").isNull()).count()
assert failed == 0, f"Reconciliation FAILED for {failed} product(s)"
print(f"✅ {target} reconciles with Finance control totals for {snapshot_month}")

# COMMAND ----------

# MAGIC %md ### Before/after proof for the optimization (Delta time travel)
# MAGIC
# MAGIC After the **bug fixes**, run the slow version once (version *n*); after the **optimization**, run again (version *n+1*).
# MAGIC Both directions of `EXCEPT ALL` must return 0 rows.

# COMMAND ----------

history = spark.sql(f"DESCRIBE HISTORY {target}").select("version", "timestamp", "operation").orderBy(F.desc("version"))
display(history.limit(5))
versions = [r.version for r in history.limit(2).collect()]
if len(versions) == 2:
    new_v, old_v = versions
    diff = spark.sql(f"""
      SELECT 'only in v{old_v}' AS side, count(*) AS rows FROM (SELECT * FROM {target} VERSION AS OF {old_v} EXCEPT ALL SELECT * FROM {target} VERSION AS OF {new_v})
      UNION ALL
      SELECT 'only in v{new_v}', count(*) FROM (SELECT * FROM {target} VERSION AS OF {new_v} EXCEPT ALL SELECT * FROM {target} VERSION AS OF {old_v})
    """)
    display(diff)
else:
    print("Only one version so far: run the notebook again after a change to compare.")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Production follow-ups (discussed in the wrap-up)
# MAGIC - Schedule with a Lakeflow job (monthly, 2nd at 06:00 Asia/Ho_Chi_Minh, serverless, 1 retry, failure e-mail), deployed through CI/CD with a Declarative Automation Bundle and run as a service principal.
# MAGIC - Write one partition per month (`replaceWhere snapshot_month = ...`) to keep history instead of overwriting the table.
# MAGIC - Move the DLP contract checks into a Lakeflow Spark Declarative Pipeline with expectations, so a format change is caught at ingestion.
