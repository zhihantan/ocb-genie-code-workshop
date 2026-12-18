# Databricks notebook source
# MAGIC %md
# MAGIC # Monthly unsecured-loan portfolio mart (legacy)
# MAGIC
# MAGIC | | |
# MAGIC |---|---|
# MAGIC | **Output** | `<catalog>.<your schema>.gold_portfolio_monthly`: one snapshot month, consumed by the Risk committee dashboard |
# MAGIC | **Inputs** | `lab_data.loan_performance_core` (core banking) · `lab_data.dlp_loan_performance_raw` (digital lending platform CSV export) · `loan_accounts` · `dim_customer` · `branches` · `products` |
# MAGIC | **Owner** | Handed over by a colleague who moved teams. Runs by hand after month-end close. |
# MAGIC | **Control** | Must reconcile with Finance control totals (`lab_data.ctl_portfolio_totals`) before Risk uses it |
# MAGIC
# MAGIC **Open ticket DATA-1184 (2 Dec):**
# MAGIC 1. The run for **2026-11 fails** since this morning's DLP file.
# MAGIC 2. Risk says outstanding balances have looked **too high since September**; Finance numbers don't match.
# MAGIC 3. It is **slow**, even for one month, and we want to schedule it.
# MAGIC
# MAGIC 👉 Work through **`LAB2A_GUIDE.md`** in this folder with Genie Code. Do not rewrite the notebook by hand.

# COMMAND ----------

dbutils.widgets.text("catalog", "ocb_genie_code_lab", "Catalog")
dbutils.widgets.text("snapshot_month", "2026-11", "Snapshot month (yyyy-MM, empty = previous month)")
dbutils.widgets.text("target_schema", "", "Target schema (empty = your personal schema)")

# COMMAND ----------

import re
from datetime import date, timedelta
from pyspark.sql import functions as F

spark.conf.set("spark.sql.ansi.enabled", "true")  # data platform standard: fail on bad casts instead of silently writing NULLs

catalog = dbutils.widgets.get("catalog").strip()
snapshot_month = dbutils.widgets.get("snapshot_month").strip()
if not snapshot_month:  # scheduled runs: previous calendar month
    snapshot_month = (date.today().replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
snapshot_date = f"{snapshot_month}-01"

src = f"{catalog}.lab_data"
me = spark.sql("SELECT current_user()").first()[0]
target_schema = dbutils.widgets.get("target_schema").strip() or "u_" + re.sub(r"[^a-z0-9]", "_", me.split("@")[0].lower())
target = f"{catalog}.{target_schema}.gold_portfolio_monthly"
print(f"Building {target} for snapshot month {snapshot_month}")
# Never build a month that Finance has not closed (scheduled runs on the 2nd process the previous month)
if spark.table(f"{src}.ctl_portfolio_totals").filter(F.col("snapshot_month") == F.lit(snapshot_date).cast("date")).isEmpty():
    raise ValueError(f"No Finance control totals for {snapshot_month} yet: run this notebook after month-end close")

# COMMAND ----------

# MAGIC %md ### 1. Core banking feed

# COMMAND ----------

core = spark.sql(f"""
  SELECT snapshot_month,
         loan_id,
         outstanding_principal_vnd,
         dpd,
         'CORE' AS source_system
  FROM {src}.loan_performance_core
  WHERE snapshot_month = DATE'{snapshot_date}'
""")

# COMMAND ----------

# MAGIC %md ### 2. Digital lending platform (DLP) feed: CSV export, every column is a string

# COMMAND ----------

dlp = spark.sql(f"""
  SELECT to_date(concat(snapshot_month, '-01'))     AS snapshot_month,
         loan_id,
         CAST(outstanding_principal AS BIGINT)        AS outstanding_principal_vnd,
         CAST(dpd AS INT)                             AS dpd,
         'DLP'                                        AS source_system
  FROM {src}.dlp_loan_performance_raw
  WHERE snapshot_month = '{snapshot_month}'
""")

perf = core.unionByName(dlp)
display(perf.groupBy("source_system").agg(F.count("*").alias("loans"), F.sum("outstanding_principal_vnd").alias("outstanding_vnd")))

# COMMAND ----------

# MAGIC %md ### 3. Enrich with loan, customer, branch and product attributes

# COMMAND ----------

loans = spark.table(f"{src}.loan_accounts").select(
    "loan_id", "customer_id", "product_code", "branch_code", "channel", "disbursement_date", "principal_amount_vnd")
customers = spark.table(f"{src}.dim_customer").select("customer_id", F.col("segment").alias("customer_segment"))
branches = spark.table(f"{src}.branches").select("branch_code", "branch_name", "province", "region")
products = spark.table(f"{src}.products").select("product_code", "product_name")

enriched = (perf
            .join(loans, "loan_id")
            .join(customers, "customer_id")
            .join(branches, "branch_code")
            .join(products, "product_code"))

# COMMAND ----------

# MAGIC %md ### 4. DPD bucket (risk policy RP-07)

# COMMAND ----------

@F.udf("string")
def dpd_bucket(dpd):
    # Phân nhóm DPD theo chính sách rủi ro RP-07
    if dpd is None:
        return "Unknown"
    if dpd == 0:
        return "Current"
    elif dpd <= 30:
        return "1-30"
    elif dpd <= 60:
        return "31-60"
    elif dpd <= 90:
        return "61-90"
    elif dpd <= 180:
        return "91-180"
    else:
        return "181+"


enriched = (enriched
            .withColumn("dpd_bucket", dpd_bucket(F.col("dpd")))
            .withColumn("is_new", F.trunc("disbursement_date", "month") == F.col("snapshot_month")))

# COMMAND ----------

# MAGIC %md ### 5. Aggregate region by region and product by product (so a failure is easy to locate)

# COMMAND ----------

combos = [(r["region"], r["product_code"]) for r in enriched.select("region", "product_code").distinct().collect()]
mart = None
for region, product in sorted(combos):
    part = (enriched
            .filter((F.col("region") == region) & (F.col("product_code") == product))
            .groupBy("snapshot_month", "region", "province", "branch_code", "branch_name", "product_code", "product_name",
                     "channel", "customer_segment", "dpd_bucket")
            .agg(F.count("loan_id").alias("active_loan_count"),
                 F.sum("outstanding_principal_vnd").alias("outstanding_vnd"),
                 F.sum(F.when(F.col("dpd") > 90, F.col("outstanding_principal_vnd")).otherwise(0)).alias("npl_outstanding_vnd"),
                 F.sum(F.when(F.col("is_new"), 1).otherwise(0)).alias("disbursed_count"),
                 F.sum(F.when(F.col("is_new"), F.col("principal_amount_vnd")).otherwise(0)).alias("disbursed_amount_vnd")))
    print(f"{region:<14} {product:<8} {part.count():>6} rows")
    mart = part if mart is None else mart.unionByName(part)

# COMMAND ----------

# MAGIC %md ### 6. Write the mart

# COMMAND ----------

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{target_schema}")
mart.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(target)
print(f"Wrote {spark.table(target).count():,} rows to {target}")

# COMMAND ----------

# MAGIC %md ### 7. Reconcile with Finance control totals (added after Risk raised the question)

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
assert failed == 0, f"Reconciliation FAILED for {failed} product(s): {target} does not match Finance control totals for {snapshot_month}"
print(f"✅ {target} reconciles with Finance control totals for {snapshot_month}")
