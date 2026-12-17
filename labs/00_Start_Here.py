# Databricks notebook source
# MAGIC %md
# MAGIC # 00 · Start here (5 minutes, every attendee)
# MAGIC
# MAGIC **OCB × Databricks · Genie Code hands-on workshop**
# MAGIC
# MAGIC Run all cells (**Run all**, top of the page) on **serverless** compute. When every check shows ✅, do the four
# MAGIC Genie Code settings at the bottom. If anything shows ❌, raise your hand: a facilitator will fix it before Lab 1.

# COMMAND ----------

dbutils.widgets.text("catalog", "ocb_genie_code_lab", "Catalog")

# COMMAND ----------

import os
import re

catalog = dbutils.widgets.get("catalog").strip()
me = spark.sql("SELECT current_user()").first()[0]
my_schema = "u_" + re.sub(r"[^a-z0-9]", "_", me.split("@")[0].lower())

n_branches = spark.sql(f"SELECT count(*) AS n FROM {catalog}.lab_data.branches").first().n
print(f"✅ You can read the shared data: {catalog}.lab_data ({n_branches} branches)")

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{my_schema} COMMENT 'Personal workshop schema of {me}'")
print(f"✅ Your personal schema is ready: {catalog}.{my_schema}  ← everything you build today goes here")

agents_md = os.path.abspath(os.path.join(os.getcwd(), "..", "AGENTS.md"))
if os.path.exists(agents_md):
    print(f"✅ Team conventions found: {agents_md} (Genie Code reads this file automatically)")
else:
    print("⚠️  AGENTS.md not found next to the labs folder: open this notebook from your copy of the workshop repo")

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Quick look at the data you will use today
# MAGIC SELECT table_name, comment
# MAGIC FROM system.information_schema.tables
# MAGIC WHERE table_catalog = :catalog AND table_schema = 'lab_data'
# MAGIC ORDER BY table_name

# COMMAND ----------

# MAGIC %md
# MAGIC ## Genie Code settings (2 minutes)
# MAGIC
# MAGIC Open Genie Code with the **✨ icon** (top right of any page).
# MAGIC
# MAGIC | # | Setting | Where | Why |
# MAGIC |---|---|---|---|
# MAGIC | 1 | Model selector on **Auto** | Selector in the prompt box | Best quality. Requests that pin a specific model are not covered by the free monthly Genie allowance |
# MAGIC | 2 | Approval mode: leave **Auto-approve** for Lab 1 | ⋮ **More** → ⚙ **Settings** → **Actions** | You switch to **Ask first** at the start of Lab 2A to approve every step yourself |
# MAGIC | 3 | Register the workshop **skills** folder | ⋮ **More** → 📚 **Customizations** → **Skills** → **New** → **Add from workspace folder** → choose `<your repo>/genie_code/skills` | Adds `ocb-reconciliation` and `ocb-dashboard-standards` for you only. No admin needed |
# MAGIC | 4 | Say hello | Prompt box | Type the prompt below and press Enter |
# MAGIC
# MAGIC ```
# MAGIC @branches How many branches does each region have? Answer in one short table, don't write a notebook cell.
# MAGIC ```
# MAGIC Vietnamese works too: `@branches Mỗi vùng có bao nhiêu chi nhánh? Trả lời bằng một bảng ngắn.`
# MAGIC
# MAGIC ### House rules for today
# MAGIC - **One chat per task.** Start a new chat (➕) for each lab step that changes topic: answers stay focused and cheaper.
# MAGIC - **Point, don't make it search.** Use `@table`, `@notebook` or `@cell` to give context.
# MAGIC - **Trust, then verify.** Check every number Genie Code gives you against a query result or the expected result in the guide.
# MAGIC - **You stay in charge.** Read the diff before you accept it. Nothing Genie Code does can exceed your own Unity Catalog permissions.
# MAGIC
# MAGIC ✅ Done? Open `lab1_context_aware_coding/LAB1_GUIDE.md`.
