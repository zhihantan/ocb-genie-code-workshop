# Databricks notebook source
# MAGIC %md
# MAGIC # Setup 99 · Teardown (facilitators only)
# MAGIC
# MAGIC Removes the workshop objects. **Irreversible.** Run it only after attendees no longer need their work
# MAGIC (we suggest one week after the workshop).
# MAGIC
# MAGIC - `mode = attendee_schemas` drops every `u_*` schema in the catalog (attendees' work).
# MAGIC - `mode = everything` drops the whole catalog, including `lab_data`.
# MAGIC
# MAGIC Jobs and dashboards that attendees created are **not** deleted here: list them in the Jobs and Dashboards pages
# MAGIC (filter by creator) and delete them there.

# COMMAND ----------

dbutils.widgets.text("catalog", "ocb_genie_code_lab", "Catalog")
dbutils.widgets.dropdown("mode", "attendee_schemas", ["attendee_schemas", "everything"], "What to drop")
dbutils.widgets.text("confirm", "", "Type the catalog name to confirm")

# COMMAND ----------

catalog = dbutils.widgets.get("catalog").strip()
mode = dbutils.widgets.get("mode")
assert dbutils.widgets.get("confirm").strip() == catalog, "Type the catalog name in the 'confirm' widget to proceed"

if mode == "everything":
    spark.sql(f"DROP CATALOG IF EXISTS {catalog} CASCADE")
    print(f"Dropped catalog {catalog}")
else:
    schemas = [r[0] for r in spark.sql(f"SHOW SCHEMAS IN {catalog}").collect() if r[0].startswith("u_") or r[0] == "facilitator_smoke"]
    for s in schemas:
        spark.sql(f"DROP SCHEMA IF EXISTS {catalog}.{s} CASCADE")
        print(f"Dropped {catalog}.{s}")
    print(f"Dropped {len(schemas)} attendee schemas; {catalog}.lab_data is kept")
