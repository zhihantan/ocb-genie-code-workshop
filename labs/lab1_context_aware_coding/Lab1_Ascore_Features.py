# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 1 · Context-aware coding with Genie Code: A-score features for unsecured consumer loans
# MAGIC
# MAGIC **Scenario.** The Data Science team is building a new **A-score** (application scorecard) for unsecured consumer loans.
# MAGIC Before modelling, you need to:
# MAGIC 1. find and understand the data, without waiting for the data governance contact;
# MAGIC 2. build a feature table with CASA and credit-bureau (CIC) features over **1 / 3 / 6 / 12-month** windows before each application;
# MAGIC 3. check its quality, column by column;
# MAGIC 4. migrate a legacy Oracle query from the old scorecard.
# MAGIC
# MAGIC Today you do that with Genie Code **inside Databricks**: it knows the Unity Catalog tables, columns and comments,
# MAGIC follows the team conventions in `AGENTS.md` (repo root), and runs the code for you.
# MAGIC
# MAGIC 👉 Follow **`LAB1_GUIDE.md`** (same folder) for the prompts. Use the Genie Code panel (✨ top right) or `Cmd/Ctrl + I` inside a cell.
# MAGIC
# MAGIC | Step | Minutes | OCB use case |
# MAGIC |---|---|---|
# MAGIC | 1 · Find and understand the data | 5 | Data mapping and exploration (Data Science) |
# MAGIC | 2 · Generate window features | 8 | Repetitive, structured code generation |
# MAGIC | 3 · Column-by-column quality checks | 5 | Repetitive tasks |
# MAGIC | 4 · Convert legacy Oracle SQL | 7 | Convert and explain |
# MAGIC | 5 · Make it follow OCB conventions (flex step) | 5 | Code formatting and conventions |

# COMMAND ----------

dbutils.widgets.text("catalog", "ocb_genie_code_lab", "Catalog")

# COMMAND ----------

import re

catalog = dbutils.widgets.get("catalog").strip()
me = spark.sql("SELECT current_user()").first()[0]
my_schema = "u_" + re.sub(r"[^a-z0-9]", "_", me.split("@")[0].lower())
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{my_schema}")
print(f"Source data (read-only): {catalog}.lab_data")
print(f"Your schema (write here): {catalog}.{my_schema}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 1 · Find and understand the data (5 min)
# MAGIC This step happens in the **Genie Code panel**, not in the notebook. The answers appear in the chat: first the tables `/findTables` finds,
# MAGIC then one table with grain, joins, PII and date ranges. Prompts are in `LAB1_GUIDE.md` (in English and Vietnamese).
# MAGIC Nothing needs to go in the cell below. Use it only to keep a query you want to reuse, or if Genie Code adds exploration code anyway.

# COMMAND ----------

# Step 1 (optional): the answers for this step are in the Genie Code chat. Keep any query you want to reuse here.


# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 2 · Generate the window features (8 min)
# MAGIC Target table: `<catalog>.<your schema>.ft_ascore_casa`, **one row per application** since 2025-01-01.

# COMMAND ----------

# Step 2: feature query from Genie Code goes here


# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 3 · Column-by-column quality checks (5 min)

# COMMAND ----------

# Step 3: data-quality checks from Genie Code go here


# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 4 · Convert the legacy Oracle query (7 min)
# MAGIC The next cell is copied from the old Oracle scorecard script. **It does not run on Databricks** (try it: you will get a syntax error).
# MAGIC Select the cell and ask Genie Code to convert it (see the guide). The Oracle tables map to Unity Catalog tables in `lab_data`,
# MAGIC and some codes differ: let Genie Code look up the real values instead of guessing.

# COMMAND ----------

# MAGIC %sql
# MAGIC -- LEGACY ORACLE SQL (scorecard v3, Oracle DWH). Does NOT run on Databricks.
# MAGIC -- Salary-based income estimate per applicant over the 6 months before the application.
# MAGIC -- Oracle -> Databricks: DWH.LOAN_APP = lab_data.loan_applications, DWH.CASA_TXN = lab_data.casa_transactions
# MAGIC SELECT a.APP_ID,
# MAGIC        a.CUST_NO,
# MAGIC        NVL(SUM(DECODE(t.TXN_TYPE_CD, 'SAL', t.TXN_AMT, 0)), 0)                  AS SAL_AMT_6M,
# MAGIC        COUNT(DISTINCT DECODE(t.TXN_TYPE_CD, 'SAL', TO_CHAR(t.TXN_DT, 'YYYYMM')))  AS SAL_MONTHS_6M,
# MAGIC        NVL2(MAX(t.TXN_DT), TRUNC(a.APP_DT) - TRUNC(MAX(t.TXN_DT)), NULL)          AS DAYS_SINCE_LAST_TXN,
# MAGIC        ROUND(NVL(SUM(DECODE(t.DR_CR_IND, 'C', t.TXN_AMT, 0)), 0) / 6, -3)         AS AVG_MONTHLY_INFLOW_6M
# MAGIC FROM   DWH.LOAN_APP a, DWH.CASA_TXN t
# MAGIC WHERE  a.CUST_NO = t.CUST_NO (+)
# MAGIC AND    t.TXN_DT (+) >= ADD_MONTHS(TRUNC(a.APP_DT), -6)
# MAGIC AND    t.TXN_DT (+) <  TRUNC(a.APP_DT)
# MAGIC AND    a.APP_DT >= TO_DATE('01/12/2025', 'DD/MM/YYYY')
# MAGIC AND    a.PROD_CD LIKE 'UPL%'
# MAGIC GROUP  BY a.APP_ID, a.CUST_NO, a.APP_DT
# MAGIC ORDER  BY SAL_AMT_6M DESC NULLS LAST

# COMMAND ----------

# Step 4: converted Databricks SQL goes here (as %sql or spark.sql)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 5 · Make it follow OCB conventions (5 min, flex step: if you are late, finish Step 4 and watch the facilitator demo)
# MAGIC Open `AGENTS.md` at the root of this repo: Genie Code reads it automatically for every notebook in this folder tree.
# MAGIC Then ask Genie Code to review your Step 2 query against it (see the guide).

# COMMAND ----------

# Step 5: the reviewed, documented feature query goes here


# COMMAND ----------

# MAGIC %md
# MAGIC ## Stretch goals (if you finish early)
# MAGIC - Add CIC features for the same windows: inquiries in total, by banks and by finance companies → `ft_ascore_cic`.
# MAGIC - Convert your Step 2 SQL to PySpark, then back. Compare the two plans.
# MAGIC - Turn the feature query into an incremental `MERGE INTO` that only processes new applications.
# MAGIC - Ask Genie Code to define the bad flag (ever 90+ DPD within 12 months of disbursement) and show the bad rate by `f_casa_salary_cnt_6m` band.
