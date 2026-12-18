# Databricks notebook source
# MAGIC %md
# MAGIC # Setup 99 · Teardown (facilitators only)
# MAGIC
# MAGIC Removes the workshop objects. **Irreversible.** Run it only after attendees no longer need their work
# MAGIC (we suggest one week after the workshop).
# MAGIC
# MAGIC - `mode = attendee_schemas` drops every `u_*` schema and `facilitator_smoke` in the catalog (attendees' work).
# MAGIC - `mode = everything` also drops `lab_data`. The catalog itself is dropped only if `00_setup_workshop` created it.
# MAGIC   An existing sandbox catalog passed in the `catalog` widget is kept, together with its other schemas.
# MAGIC
# MAGIC **Two runs:** first run it with `confirm` empty. It prints exactly what it would drop, then stops.
# MAGIC Check the list, type the catalog name in `confirm`, and run it again.
# MAGIC
# MAGIC Jobs, dashboards and Genie Code scheduled tasks that attendees created are **not** deleted here. Find jobs and
# MAGIC dashboards in the Jobs and Dashboards pages (filter by creator) and delete them there. Attendees delete their own
# MAGIC scheduled tasks in full-page Genie Code → Schedules.

# COMMAND ----------

dbutils.widgets.text("catalog", "ocb_genie_code_lab", "Catalog")
dbutils.widgets.dropdown("mode", "attendee_schemas", ["attendee_schemas", "everything"], "What to drop")
dbutils.widgets.text("confirm", "", "Type the catalog name to confirm")

# COMMAND ----------

WORKSHOP_CATALOG_COMMENT = "OCB x Databricks Genie Code workshop. Synthetic data only."  # set by 00_setup_workshop

catalog = dbutils.widgets.get("catalog").strip()
mode = dbutils.widgets.get("mode")

row = spark.sql(f"SELECT comment FROM system.information_schema.catalogs WHERE catalog_name = '{catalog}'").first()
assert row is not None, f"Catalog {catalog} not found, or you cannot see it"
created_by_setup = (row.comment or "").strip() == WORKSHOP_CATALOG_COMMENT

schemas = [r[0] for r in spark.sql(f"SHOW SCHEMAS IN {catalog}").collect()]
to_drop = [s for s in schemas if s.startswith("u_") or s == "facilitator_smoke"]
if mode == "everything" and "lab_data" in schemas:
    to_drop.append("lab_data")
drop_catalog = mode == "everything" and created_by_setup

print(f"Teardown plan for catalog {catalog} (mode = {mode})")
if drop_catalog:
    print(f"  DROP CATALOG {catalog} CASCADE: it was created by 00_setup_workshop. All {len(schemas)} schemas go with it:")
    for s in schemas:
        print(f"    - {s}")
else:
    if mode == "everything":
        print("  The catalog was not created by 00_setup_workshop, so it is kept. Only the workshop schemas below are dropped.")
    print(f"  DROP SCHEMA ... CASCADE for {len(to_drop)} schema(s):")
    for s in to_drop:
        print(f"    - {catalog}.{s}")
    kept = [s for s in schemas if s not in to_drop]
    print(f"  Kept: {', '.join(kept) if kept else '(none)'}")

assert dbutils.widgets.get("confirm").strip() == catalog, (
    "Nothing dropped. Check the plan above, then type the catalog name in the 'confirm' widget and run again")

# COMMAND ----------

if drop_catalog:
    spark.sql(f"DROP CATALOG IF EXISTS {catalog} CASCADE")
    print(f"Dropped catalog {catalog}")
else:
    for s in to_drop:
        spark.sql(f"DROP SCHEMA IF EXISTS {catalog}.{s} CASCADE")
        print(f"Dropped {catalog}.{s}")
    print(f"Dropped {len(to_drop)} schema(s); the catalog {catalog} is kept")
