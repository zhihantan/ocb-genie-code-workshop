# Databricks notebook source
# MAGIC %md
# MAGIC # Setup 00 · Create the workshop data (facilitators only)
# MAGIC
# MAGIC **OCB × Databricks · Genie Code hands-on workshop**
# MAGIC
# MAGIC Run this notebook **once** before the workshop (recommended: T-10 days) on serverless compute.
# MAGIC It takes about 4–5 minutes and is safe to re-run: every object is created with `CREATE OR REPLACE` / overwrite.
# MAGIC
# MAGIC All data is **synthetic and seeded**: names, IDs, phone numbers and amounts are generated. Nothing comes from OCB systems.
# MAGIC
# MAGIC | Object in `<catalog>.lab_data` | Used in | What it is |
# MAGIC |---|---|---|
# MAGIC | `branches`, `products` | all labs | 53 branches in 4 regions; 4 unsecured consumer loan products |
# MAGIC | `dim_customer` | Labs 1, 2A | Customer dimension, kept as **SCD Type 2** since the September 2026 CRM migration |
# MAGIC | `loan_applications` | Lab 1 | A-score population: every unsecured loan application since July 2022 |
# MAGIC | `casa_transactions` | Lab 1 | Current-account (CASA) transactions, ~8M rows |
# MAGIC | `cic_inquiries` | Lab 1 | Credit bureau (CIC) inquiries made by other lenders |
# MAGIC | `loan_accounts` | Labs 2A, 2B | Disbursed loans, booked in core banking (`CORE`) or the digital lending platform (`DLP`) |
# MAGIC | `loan_performance_core` | Lab 2A | Monthly loan snapshots from core banking (typed) |
# MAGIC | `dlp_loan_performance_raw` | Lab 2A | Monthly snapshots exported by the digital lending platform (CSV, all strings) |
# MAGIC | `ctl_portfolio_totals` | Lab 2A | Finance control totals per month and product: the reconciliation target |
# MAGIC | `gold_loan_portfolio_monthly` | Lab 2B | Reference portfolio mart, 24 months |
# MAGIC | `mv_loan_portfolio` | Lab 2B | Unity Catalog metric view with the governed KPI definitions |
# MAGIC
# MAGIC Facilitator notes, including what Lab 2A attendees should find, are in `docs/05_answer_key.md`.
# MAGIC After this notebook, run `01_validate_setup`.

# COMMAND ----------

dbutils.widgets.text("catalog", "ocb_genie_code_lab", "1. Catalog")
dbutils.widgets.text("participant_group", "account users", "2. Participant group (gets read + CREATE SCHEMA)")
dbutils.widgets.dropdown("create_catalog", "true", ["true", "false"], "3. Create the catalog if missing")

# COMMAND ----------

import math
import time
from pyspark.sql import functions as F
from pyspark.sql import Window

CATALOG = dbutils.widgets.get("catalog").strip()
GROUP = dbutils.widgets.get("participant_group").strip()
SRC = f"{CATALOG}.lab_data"
T0 = time.time()

if dbutils.widgets.get("create_catalog") == "true":
    spark.sql(f"CREATE CATALOG IF NOT EXISTS {CATALOG} COMMENT 'OCB x Databricks Genie Code workshop. Synthetic data only.'")
spark.sql(
    f"CREATE SCHEMA IF NOT EXISTS {SRC} COMMENT "
    "'Shared, read-only source data for the Genie Code workshop. Synthetic: no real OCB customers. "
    "Attendees write only to their own schema u_<username>.'"
)

AS_OF = "2026-11-30"          # last day of data
FIRST_SNAPSHOT = "2024-12-01"  # 24 monthly snapshots: 2024-12 ... 2026-11
LAST_SNAPSHOT = "2026-11-01"
print(f"Writing synthetic data to {SRC} (as of {AS_OF})")

# ---------------------------------------------------------------------------
# Deterministic random helpers (no external libraries, works on serverless and classic compute)
# ---------------------------------------------------------------------------
M = 2147483647


def u(seed, *cols):
    """Deterministic uniform value in (0, 1) from a seed and one or more columns."""
    return (F.pmod(F.xxhash64(F.lit(seed), *cols), F.lit(M)) + F.lit(1)) / F.lit(float(M) + 1.0)


def z(seed, *cols):
    """Deterministic standard normal value (Box-Muller)."""
    return F.sqrt(F.lit(-2.0) * F.log(u(seed + "_1", *cols))) * F.cos(F.lit(2 * math.pi) * u(seed + "_2", *cols))


def lognormal(seed, median, sigma, *cols):
    return F.exp(F.lit(math.log(median)) + F.lit(sigma) * z(seed, *cols))


def pick(ucol, options):
    """Weighted choice: options = [(value, weight), ...]."""
    total = float(sum(w for _, w in options))
    acc, expr = 0.0, None
    for val, w in options[:-1]:
        acc += w / total
        expr = F.when(ucol < acc, F.lit(val)) if expr is None else expr.when(ucol < acc, F.lit(val))
    return expr.otherwise(F.lit(options[-1][0]))


def from_list(ucol, values):
    arr = F.array(*[F.lit(v) for v in values])
    idx = F.least(F.floor(ucol * len(values)) + 1, F.lit(len(values))).cast("int")
    return F.element_at(arr, idx)


def save(df, name, comment):
    full = f"{SRC}.{name}"
    df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(full)
    spark.sql(f"COMMENT ON TABLE {full} IS '{comment.replace(chr(39), chr(39) * 2)}'")
    n = spark.table(full).count()
    print(f"  {name:<30} {n:>12,} rows   ({time.time() - T0:,.0f}s)")
    return full


def comment_columns(table, comments):
    for col, text in comments.items():
        spark.sql(f"ALTER TABLE {SRC}.{table} ALTER COLUMN {col} COMMENT '{text.replace(chr(39), chr(39) * 2)}'")

# COMMAND ----------

# MAGIC %md ## 1 · Reference data: branches and products

# COMMAND ----------

# (province, region, number of branches, relative loan volume per branch)
BRANCH_PLAN = [
    ("Hà Nội", "North", 9, 2.6), ("Hải Phòng", "North", 2, 1.3), ("Quảng Ninh", "North", 2, 1.0),
    ("Bắc Ninh", "North", 2, 1.1), ("Thái Nguyên", "North", 1, 0.9), ("Ninh Bình", "North", 1, 0.8),
    ("Thanh Hóa", "Central", 1, 1.0), ("Nghệ An", "Central", 2, 0.9), ("Huế", "Central", 1, 0.9),
    ("Đà Nẵng", "Central", 3, 1.4), ("Khánh Hòa", "Central", 2, 1.0), ("Gia Lai", "Central", 1, 0.8),
    ("Lâm Đồng", "Central", 1, 0.8), ("Đắk Lắk", "Central", 1, 0.8),
    ("TP. Hồ Chí Minh", "South", 12, 3.0), ("Đồng Nai", "South", 2, 1.3), ("Tây Ninh", "South", 2, 1.0),
    ("Cần Thơ", "Mekong Delta", 2, 1.3), ("An Giang", "Mekong Delta", 2, 1.0), ("Đồng Tháp", "Mekong Delta", 1, 0.9),
    ("Vĩnh Long", "Mekong Delta", 2, 0.9), ("Cà Mau", "Mekong Delta", 1, 0.8),
]
branch_rows, n = [], 0
for province, region, count, weight in BRANCH_PLAN:
    for i in range(1, count + 1):
        n += 1
        opened = f"{1996 + (n * 7) % 27}-{1 + (n * 5) % 12:02d}-{1 + (n * 11) % 28:02d}"
        branch_rows.append((f"B{n:03d}", f"{province} {i:02d}", province, region, opened, int(round(weight * 10))))

branches_df = spark.createDataFrame(
    branch_rows, "branch_code string, branch_name string, province string, region string, opened_date string, tickets int"
).withColumn("opened_date", F.to_date("opened_date"))
save(branches_df.drop("tickets"), "branches",
     "Branch reference data (synthetic): 53 branches in 4 regions. Join loan_accounts.branch_code = branches.branch_code.")
comment_columns("branches", {
    "branch_code": "Branch code, primary key (B001..B053)",
    "branch_name": "Branch display name",
    "province": "Province or centrally-run city (post-2025 administrative units)",
    "region": "Business region: North, Central, South, Mekong Delta",
    "opened_date": "Date the branch opened",
})

products_df = spark.createDataFrame([
    ("UPL_SAL", "Salary-based personal loan", "Vay tín chấp theo lương", "UNSECURED_CONSUMER", "CORE", 12, 60, 15.0, 19.0),
    ("UPL_DIG", "Digital instant loan", "Vay tiêu dùng trực tuyến", "UNSECURED_CONSUMER", "DLP", 6, 24, 22.0, 29.0),
    ("UPL_HKD", "Household business loan", "Vay tín chấp hộ kinh doanh", "UNSECURED_CONSUMER", "CORE", 12, 48, 16.0, 21.0),
    ("UPL_TOP", "Top-up loan for existing borrowers", "Vay bổ sung cho khách hàng hiện hữu", "UNSECURED_CONSUMER", "CORE", 12, 36, 13.0, 17.0),
], "product_code string, product_name string, product_name_vi string, product_group string, booking_system string, "
   "min_tenor_months int, max_tenor_months int, min_rate_pct double, max_rate_pct double")
save(products_df, "products",
     "Unsecured consumer loan products (synthetic). booking_system tells which system books the loan: CORE = core banking, DLP = digital lending platform.")
comment_columns("products", {
    "product_code": "Product code, primary key",
    "product_name": "Product name (English)",
    "product_name_vi": "Product name (Vietnamese)",
    "booking_system": "System that books and services the loan: CORE (core banking) or DLP (digital lending platform)",
})

bt = (branches_df.withColumn("t", F.explode(F.sequence(F.lit(1), F.col("tickets"))))
      .withColumn("ticket_idx", F.row_number().over(Window.orderBy("branch_code", "t")) - 1)
      .select("ticket_idx", "branch_code", "province", "region"))
N_BRANCH_TICKETS = sum(r[5] for r in branch_rows)

# COMMAND ----------

# MAGIC %md ## 2 · Customers (raw attributes; the SCD2 dimension is built in section 3)

# COMMAND ----------

N_CUST = 200_000
FAMILY = (["Nguyễn"] * 38 + ["Trần"] * 11 + ["Lê"] * 10 + ["Phạm"] * 7 + ["Hoàng"] * 4 + ["Huỳnh"] * 3 + ["Phan"] * 4
          + ["Vũ"] * 3 + ["Võ"] * 3 + ["Đặng"] * 2 + ["Bùi"] * 2 + ["Đỗ"] * 2 + ["Hồ"] * 2 + ["Ngô"] * 2 + ["Dương"] * 1
          + ["Lý"] * 1 + ["Đinh"] * 1 + ["Trương"] * 1)
MIDDLE_F = ["Thị"] * 6 + ["Ngọc", "Thu", "Thanh", "Minh", "Hoàng", "Phương", "Kim"]
MIDDLE_M = ["Văn"] * 5 + ["Đức", "Hữu", "Minh", "Quốc", "Thanh", "Hoàng", "Công", "Gia"]
GIVEN_F = ["Anh", "Châu", "Chi", "Dung", "Giang", "Hà", "Hạnh", "Hoa", "Hương", "Lan", "Linh", "Mai", "My", "Ngân",
           "Nhung", "Oanh", "Phương", "Quyên", "Tâm", "Thảo", "Trang", "Trinh", "Uyên", "Vy", "Yến"]
GIVEN_M = ["An", "Bảo", "Bình", "Cường", "Dũng", "Duy", "Hải", "Hiếu", "Hùng", "Huy", "Khánh", "Khoa", "Long", "Minh",
           "Nam", "Nghĩa", "Phong", "Phúc", "Quang", "Quân", "Sơn", "Thắng", "Toàn", "Tuấn", "Tùng"]

cid = F.col("customer_id")
cust = (spark.range(N_CUST).select((F.col("id") + 1).alias("n"))
        .withColumn("customer_id", F.format_string("C%08d", F.col("n")))
        .withColumn("ticket_idx", F.pmod(F.xxhash64(F.lit("home"), cid), F.lit(N_BRANCH_TICKETS)))
        .join(F.broadcast(bt), "ticket_idx")
        .withColumn("gender", F.when(u("gender", cid) < 0.49, "F").otherwise("M"))
        .withColumn("age", (F.lit(20) + F.floor(F.lit(42) * F.pow(u("age", cid), F.lit(1.5)))).cast("int"))
        .withColumn("bd_off", F.floor(u("bd", cid) * 365).cast("int"))
        .withColumn("birth_date", F.expr("date_sub(DATE'2026-11-30', age * 365 + bd_off)"))
        .withColumn("full_name", F.concat_ws(" ",
                                             from_list(u("fam", cid), FAMILY),
                                             F.when(F.col("gender") == "F", from_list(u("mid", cid), MIDDLE_F)).otherwise(from_list(u("mid", cid), MIDDLE_M)),
                                             F.when(F.col("gender") == "F", from_list(u("giv", cid), GIVEN_F)).otherwise(from_list(u("giv", cid), GIVEN_M))))
        .withColumn("national_id", F.format_string("0%011d", F.pmod(F.xxhash64(F.lit("nid"), cid), F.lit(99999999999))))
        .withColumn("phone_number", F.format_string("09%08d", F.pmod(F.xxhash64(F.lit("tel"), cid), F.lit(100000000))))
        .withColumn("segment", pick(u("seg", cid), [("MASS", 75), ("MASS_AFFLUENT", 20), ("PRIORITY", 5)]))
        .withColumn("employment_type", pick(u("emp", cid), [("SALARIED", 58), ("HOUSEHOLD_BUSINESS", 20), ("SELF_EMPLOYED", 15), ("FREELANCE", 7)]))
        .withColumn("monthly_income_vnd", (F.round(
            F.when(F.col("segment") == "MASS", lognormal("inc", 12e6, 0.45, cid))
             .when(F.col("segment") == "MASS_AFFLUENT", lognormal("inc", 35e6, 0.40, cid))
             .otherwise(lognormal("inc", 90e6, 0.50, cid)) / 1e5) * 1e5).cast("bigint"))
        .withColumn("has_payroll_account", (F.col("employment_type") == "SALARIED") & (u("payroll", cid) < 0.55))
        .withColumn("onb_off", F.floor(F.lit(5417) * F.pow(u("onb", cid), F.lit(0.55))).cast("int"))
        .withColumn("onboard_raw", F.expr("date_add(DATE'2012-01-01', onb_off)"))
        .withColumn("credit_hunger", pick(u("hunger", cid), [("LOW", 70), ("MEDIUM", 22), ("HIGH", 8)]))
        .drop("n", "ticket_idx", "bd_off", "onb_off"))
save(cust, "_stg_customer_raw", "staging (dropped at the end of setup)")
cust = spark.table(f"{SRC}._stg_customer_raw")

# COMMAND ----------

# MAGIC %md ## 3 · Loan applications (A-score population), customer dimension (SCD Type 2) and loans

# COMMAND ----------

N_APP = 420_000
N_MONTHS = 53  # 2022-07 ... 2026-11, so the book is mature by the first snapshot (2024-12)
month_rows = []
for i in range(N_MONTHS):
    y, mth = 2022 + (i + 6) // 12, (i + 6) % 12 + 1
    season = {12: 1.25, 1: 1.30, 2: 0.85}.get(mth, 1.0)  # Tết peak
    month_rows.append((i, f"{y}-{mth:02d}-01", int(round(100 * (1.015 ** i) * season))))
months_df = (spark.createDataFrame(month_rows, "month_idx int, month_start string, tickets int")
             .withColumn("month_start", F.to_date("month_start")))
mt = (months_df.withColumn("t", F.explode(F.sequence(F.lit(1), F.col("tickets"))))
      .withColumn("mt", F.row_number().over(Window.orderBy("month_idx", "t")) - 1)
      .select("mt", "month_idx", "month_start"))
N_MONTH_TICKETS = sum(r[2] for r in month_rows)

# Customers with a stronger credit appetite apply more often
ct = (cust.select("customer_id", "credit_hunger")
      .withColumn("tickets", F.when(F.col("credit_hunger") == "HIGH", 6).when(F.col("credit_hunger") == "MEDIUM", 3).otherwise(1))
      .withColumn("t", F.explode(F.sequence(F.lit(1), F.col("tickets"))))
      .withColumn("ct", F.row_number().over(Window.orderBy("customer_id", "t")) - 1)
      .select("ct", "customer_id"))
save(ct, "_stg_cust_tickets", "staging (dropped at the end of setup)")
ct = spark.table(f"{SRC}._stg_cust_tickets")
N_CUST_TICKETS = ct.count()

aid = F.col("application_id")
apps = (spark.range(N_APP).select((F.col("id") + 1).alias("n"))
        .withColumn("application_id", F.format_string("A%09d", F.col("n")))
        .withColumn("mt", F.pmod(F.xxhash64(F.lit("am"), aid), F.lit(N_MONTH_TICKETS)))
        .join(F.broadcast(mt), "mt")
        .withColumn("day_off", F.floor(u("ad", aid) * F.dayofmonth(F.last_day("month_start"))).cast("int"))
        .withColumn("application_date", F.expr("date_add(month_start, day_off)"))
        .withColumn("ct", F.pmod(F.xxhash64(F.lit("ac"), aid), F.lit(N_CUST_TICKETS)))
        .join(ct, "ct")
        .join(cust.select("customer_id", "branch_code", "region", "employment_type", "monthly_income_vnd",
                          "has_payroll_account", "birth_date", "credit_hunger"), "customer_id"))

campaign = (F.col("application_date") >= F.lit("2025-12-01")) & (F.col("application_date") <= F.lit("2026-02-28"))
dig_share = F.lit(0.12) + F.lit(0.005) * F.col("month_idx") + F.when(campaign, F.lit(0.12)).otherwise(F.lit(0.0))
u_np = u("np", aid)
non_digital = (F.when(F.col("employment_type") == "SALARIED", F.when(u_np < 0.75, "UPL_SAL").otherwise("UPL_TOP"))
               .when(F.col("employment_type") == "HOUSEHOLD_BUSINESS", F.when(u_np < 0.80, "UPL_HKD").otherwise("UPL_TOP"))
               .otherwise(F.when(u_np < 0.55, "UPL_HKD").when(u_np < 0.70, "UPL_SAL").otherwise("UPL_TOP")))
apps = (apps
        .withColumn("product_code", F.when(u("dig", aid) < dig_share, F.lit("UPL_DIG")).otherwise(non_digital))
        .withColumn("channel", F.when(F.col("product_code") == "UPL_DIG", F.lit("DIGITAL"))
                    .otherwise(F.when(u("ch", aid) < 0.72, F.lit("BRANCH")).otherwise(F.lit("DSA"))))
        .withColumn("requested_amount_vnd", (F.least(F.lit(1e9), F.greatest(F.lit(5e6), F.round(
            F.when(F.col("product_code") == "UPL_SAL", lognormal("amt", 120e6, 0.55, aid))
             .when(F.col("product_code") == "UPL_DIG", lognormal("amt", 25e6, 0.60, aid))
             .when(F.col("product_code") == "UPL_HKD", lognormal("amt", 150e6, 0.50, aid))
             .otherwise(lognormal("amt", 70e6, 0.50, aid)) / 1e6) * 1e6))).cast("bigint"))
        .withColumn("tenor_months", F.when(F.col("product_code") == "UPL_SAL", pick(u("ten", aid), [(12, 10), (24, 25), (36, 35), (48, 15), (60, 15)]))
                    .when(F.col("product_code") == "UPL_DIG", pick(u("ten", aid), [(6, 20), (9, 20), (12, 35), (18, 15), (24, 10)]))
                    .when(F.col("product_code") == "UPL_HKD", pick(u("ten", aid), [(12, 15), (24, 35), (36, 35), (48, 15)]))
                    .otherwise(pick(u("ten", aid), [(12, 30), (24, 45), (36, 25)])).cast("int"))
        .withColumn("overdeclared", u("od", aid) < 0.30)
        .withColumn("declared_monthly_income_vnd", (F.round(F.col("monthly_income_vnd") * F.when(
            F.col("overdeclared"), F.lit(1.3) + F.lit(0.7) * u("odf", aid)).otherwise(F.lit(0.95) + F.lit(0.15) * u("odf", aid)) / 1e5) * 1e5).cast("bigint"))
        .withColumn("age_at_app", F.floor(F.months_between("application_date", "birth_date") / 12))
        # latent default probability (never stored in a lab table)
        .withColumn("p_bad", F.least(F.lit(0.65),
                                     F.when(F.col("product_code") == "UPL_SAL", 0.045).when(F.col("product_code") == "UPL_DIG", 0.085)
                                      .when(F.col("product_code") == "UPL_HKD", 0.07).otherwise(0.035)
                                     * F.when(F.col("credit_hunger") == "HIGH", 2.4).when(F.col("credit_hunger") == "MEDIUM", 1.4).otherwise(0.8)
                                     * F.when(F.col("has_payroll_account"), 0.55).otherwise(1.15)
                                     * F.when(F.col("overdeclared"), 1.5).otherwise(1.0)
                                     * F.when(F.col("age_at_app") < 25, 1.4).when(F.col("age_at_app") < 35, 1.1).otherwise(0.9)
                                     * F.when(F.col("region") == "Mekong Delta", 1.25).when(F.col("region") == "Central", 1.1)
                                      .when(F.col("region") == "North", 0.95).otherwise(1.0)
                                     * F.when(campaign & (F.col("product_code") == "UPL_DIG"), 2.2).otherwise(1.0)))
        .withColumn("p_approve", F.least(F.lit(0.95), F.greatest(F.lit(0.15),
                    F.lit(0.82) - F.lit(1.1) * F.col("p_bad") + F.when(campaign & (F.col("product_code") == "UPL_DIG"), 0.12).otherwise(0.0))))
        .withColumn("decision", F.when(u("cx", aid) < 0.06, F.lit("CANCELLED"))
                    .when(u("ap", aid) < F.col("p_approve"), F.lit("APPROVED")).otherwise(F.lit("REJECTED")))
        .withColumn("dec_off", F.when(F.col("channel") == "DIGITAL", 0).otherwise(1 + F.floor(u("dd", aid) * 4)).cast("int"))
        .withColumn("decision_date", F.least(F.lit(AS_OF).cast("date"), F.expr("date_add(application_date, dec_off)")))
        .withColumn("loan_id", F.when(F.col("decision") == "APPROVED", F.concat(F.lit("L"), F.substring(aid, 2, 9)))))
save(apps, "_stg_apps", "staging (dropped at the end of setup)")
apps = spark.table(f"{SRC}._stg_apps")

# New-to-bank applicants: the relationship starts on the day of their first application
first_app = apps.groupBy("customer_id").agg(F.min("application_date").alias("first_app"))
cust = (spark.table(f"{SRC}._stg_customer_raw").join(first_app, "customer_id", "left")
        .withColumn("onboard_date", F.least(F.col("onboard_raw"), F.coalesce(F.col("first_app"), F.col("onboard_raw"))))
        .drop("onboard_raw", "first_app"))
save(cust, "_stg_customer", "staging (dropped at the end of setup)")
cust = spark.table(f"{SRC}._stg_customer")

# Version 2: CRM migration + income refresh between 2026-09-01 and 2026-11-25 (25% of customers)
# Version 3: a second change before 2026-11-28 (about 4% of customers)
scd = (cust
       .withColumn("has_v2", (u("v2", cid) < 0.25) & (F.col("onboard_date") < F.lit("2026-09-01")))
       .withColumn("v2_off", F.floor(u("v2d", cid) * 86).cast("int"))
       .withColumn("v2_date", F.when(F.col("has_v2"), F.expr("date_add(DATE'2026-09-01', v2_off)")))
       .withColumn("has_v3", F.col("has_v2") & (u("v3", cid) < 0.16) & (F.col("v2_date") < F.lit("2026-11-14")))
       .withColumn("v3_off", (F.lit(7) + F.floor(u("v3d", cid) * F.greatest(F.lit(1), F.datediff(F.lit("2026-11-28"), F.col("v2_date")) - 7))).cast("int"))
       .withColumn("v3_date", F.when(F.col("has_v3"), F.expr("date_add(v2_date, v3_off)")))
       .withColumn("income_v2", (F.round(F.col("monthly_income_vnd") * (F.lit(0.92) + F.lit(0.45) * u("i2", cid)) / 1e5) * 1e5).cast("bigint"))
       .withColumn("income_v3", (F.round(F.col("income_v2") * (F.lit(0.95) + F.lit(0.20) * u("i3", cid)) / 1e5) * 1e5).cast("bigint")))


def retier(seg_col, income_col):
    return (F.when(income_col >= 80_000_000, F.lit("PRIORITY"))
            .when((income_col >= 30_000_000) & (seg_col == "MASS"), F.lit("MASS_AFFLUENT"))
            .otherwise(seg_col))


base_cols = ["customer_id", "full_name", "gender", "birth_date", "national_id", "phone_number", "province",
             "employment_type", "has_payroll_account", "onboard_date"]
v1 = scd.select(*base_cols, "segment", "monthly_income_vnd",
                F.col("onboard_date").alias("valid_from"),
                F.col("v2_date").alias("valid_to"),
                (~F.col("has_v2")).alias("is_current"))
v2 = scd.filter("has_v2").select(
    *[c for c in base_cols if c != "province"],
    F.when(u("mv", cid) < 0.03, F.lit("TP. Hồ Chí Minh")).otherwise(F.col("province")).alias("province"),
    retier(F.col("segment"), F.col("income_v2")).alias("segment"),
    F.col("income_v2").alias("monthly_income_vnd"),
    F.col("v2_date").alias("valid_from"),
    F.col("v3_date").alias("valid_to"),
    (~F.col("has_v3")).alias("is_current"))
v3 = scd.filter("has_v3").select(
    *[c for c in base_cols if c != "province"],
    F.when(u("mv", cid) < 0.03, F.lit("TP. Hồ Chí Minh")).otherwise(F.col("province")).alias("province"),
    retier(retier(F.col("segment"), F.col("income_v2")), F.col("income_v3")).alias("segment"),
    F.col("income_v3").alias("monthly_income_vnd"),
    F.col("v3_date").alias("valid_from"),
    F.lit(None).cast("date").alias("valid_to"),
    F.lit(True).alias("is_current"))
cols = base_cols + ["segment", "monthly_income_vnd", "valid_from", "valid_to", "is_current"]
dim_customer = (v1.select(*cols).unionByName(v2.select(*cols)).unionByName(v3.select(*cols))
                .withColumn("customer_sk", F.row_number().over(Window.orderBy("customer_id", "valid_from")).cast("bigint"))
                .select("customer_sk", *cols))
save(dim_customer, "dim_customer",
     "Customer dimension (synthetic). SCD Type 2 since the September 2026 CRM migration: a customer can have several rows. "
     "Use is_current = true for today's attributes, or valid_from <= d AND (valid_to IS NULL OR valid_to > d) for the version valid on date d. "
     "PII columns: full_name, national_id, phone_number.")
comment_columns("dim_customer", {
    "customer_sk": "Surrogate key, one per customer version",
    "customer_id": "Business key of the customer (C00000001...). NOT unique in this table: one row per SCD2 version",
    "full_name": "PII. Customer full name (synthetic). Do not display in outputs",
    "gender": "M or F",
    "birth_date": "Date of birth",
    "national_id": "PII. Citizen ID (CCCD) number, 12 digits (synthetic). Do not display in outputs",
    "phone_number": "PII. Mobile number (synthetic). Do not display in outputs",
    "province": "Home province of the customer in this version",
    "segment": "Customer segment in this version: MASS, MASS_AFFLUENT, PRIORITY",
    "employment_type": "SALARIED, HOUSEHOLD_BUSINESS, SELF_EMPLOYED, FREELANCE",
    "monthly_income_vnd": "Verified monthly income in VND in this version",
    "has_payroll_account": "True if the customer receives salary into an OCB account (payroll customer)",
    "onboard_date": "Date the customer relationship started",
    "valid_from": "SCD2: first day this version is valid (inclusive)",
    "valid_to": "SCD2: day this version stopped being valid (exclusive). NULL for the current version",
    "is_current": "SCD2: true for the current version of the customer",
})

save(apps.select("application_id", "customer_id", "application_date", "product_code", "channel", "branch_code",
                 "requested_amount_vnd", "tenor_months", "declared_monthly_income_vnd", "decision", "decision_date", "loan_id"),
     "loan_applications",
     "Unsecured consumer loan applications (synthetic), Jul 2022 - Nov 2026. This is the A-score population: one row per application. "
     "Approved applications have a loan_id that joins to loan_accounts.")
comment_columns("loan_applications", {
    "application_id": "Application ID, primary key",
    "customer_id": "Applicant. Joins to dim_customer.customer_id (pick the version valid on application_date)",
    "application_date": "Date the application was submitted. A-score features must only use data strictly before this date",
    "product_code": "Requested product. Joins to products.product_code",
    "channel": "Application channel: BRANCH, DSA (direct sales agent), DIGITAL (mobile app)",
    "branch_code": "Booking branch. Joins to branches.branch_code",
    "requested_amount_vnd": "Requested loan amount in VND",
    "tenor_months": "Requested tenor in months",
    "declared_monthly_income_vnd": "Monthly income declared by the applicant in VND (not verified)",
    "decision": "APPROVED, REJECTED or CANCELLED",
    "decision_date": "Date of the credit decision",
    "loan_id": "Loan created for an approved application; NULL otherwise. Joins to loan_accounts.loan_id",
})

loans = (apps.filter(F.col("decision") == "APPROVED")
         .join(F.broadcast(products_df.select("product_code", "booking_system", "min_rate_pct", "max_rate_pct")), "product_code")
         .withColumn("dis_off", F.when(F.col("channel") == "DIGITAL", 0).otherwise(F.floor(u("dis", aid) * 3)).cast("int"))
         .withColumn("disbursement_date", F.least(F.lit(AS_OF).cast("date"), F.expr("date_add(decision_date, dis_off)")))
         .withColumn("principal_amount_vnd", (F.round(F.col("requested_amount_vnd") * F.when(u("pa", aid) < 0.4, F.lit(1.0))
                                                       .otherwise(F.lit(0.8) + F.lit(0.2) * u("paf", aid)) / 1e6) * 1e6).cast("bigint"))
         .withColumn("interest_rate_pct", F.round(F.col("min_rate_pct") + (F.col("max_rate_pct") - F.col("min_rate_pct")) * u("ir", aid)
                                                  + F.lit(3.0) * F.col("p_bad"), 2))
         .withColumn("maturity_date", F.expr("add_months(disbursement_date, tenor_months)"))
         # latent lifecycle
         .withColumn("is_bad", u("bad", aid) < F.col("p_bad"))
         .withColumn("cured", F.col("is_bad") & (u("cure", aid) < 0.30))
         .withColumn("ds", (F.lit(2) + F.floor(u("ds", aid) * 8)).cast("int"))
         .withColumn("prepay_k", F.when(~F.col("is_bad") & (u("pp", aid) < 0.12),
                                        (F.lit(3) + F.floor(u("ppk", aid) * F.greatest(F.lit(1), F.col("tenor_months") - 3))).cast("int")))
         .withColumn("disb_month", F.trunc("disbursement_date", "month"))
         .withColumn("k_now", F.months_between(F.lit(LAST_SNAPSHOT).cast("date"), F.col("disb_month")).cast("int"))
         # a loan that goes delinquent before maturity stays on the book until it is written off (DPD > 360)
         .withColumn("defaults", F.col("is_bad") & ~F.col("cured") & (F.col("ds") <= F.col("tenor_months") - 1))
         .withColumn("k_wo", F.col("ds") + 11)
         .withColumn("k_life", F.when(F.col("defaults"), F.col("k_wo")).otherwise(F.col("tenor_months") - 1))
         .withColumn("k_end", F.least(F.col("k_now"), F.col("k_life"), F.coalesce(F.col("prepay_k") - 1, F.lit(9999))))
         .withColumn("status", F.when(F.col("k_end") == F.col("k_now"), F.lit("ACTIVE"))
                     .when(F.col("defaults") & (F.col("k_wo") < F.col("k_now")), F.lit("WRITTEN_OFF")).otherwise(F.lit("CLOSED"))))
save(loans, "_stg_loans", "staging (dropped at the end of setup)")
loans = spark.table(f"{SRC}._stg_loans")

save(loans.select("loan_id", "application_id", "customer_id", "product_code", "branch_code", "channel",
                  F.col("booking_system").alias("source_system"), "disbursement_date", "principal_amount_vnd",
                  "tenor_months", "interest_rate_pct", "maturity_date", "status"),
     "loan_accounts",
     "Disbursed unsecured consumer loans (synthetic), one row per loan. source_system = CORE (core banking) or DLP "
     "(digital lending platform, product UPL_DIG). Status is as of 2026-11-30.")
comment_columns("loan_accounts", {
    "loan_id": "Loan ID, primary key",
    "application_id": "Originating application. Joins to loan_applications.application_id",
    "customer_id": "Borrower. Joins to dim_customer.customer_id (SCD2: several rows per customer)",
    "product_code": "Joins to products.product_code",
    "branch_code": "Booking branch. Joins to branches.branch_code",
    "channel": "Origination channel: BRANCH, DSA, DIGITAL",
    "source_system": "System that services the loan and sends monthly performance: CORE -> loan_performance_core, DLP -> dlp_loan_performance_raw",
    "disbursement_date": "Disbursement date",
    "principal_amount_vnd": "Disbursed principal in VND",
    "tenor_months": "Contractual tenor in months",
    "interest_rate_pct": "Annual interest rate in percent",
    "maturity_date": "Contractual maturity date",
    "status": "Status as of 2026-11-30: ACTIVE, CLOSED (matured or prepaid), WRITTEN_OFF",
})

# COMMAND ----------

# MAGIC %md ## 4 · Monthly loan performance: core banking, digital lending platform, Finance controls, gold mart

# COMMAND ----------

lid = F.col("loan_id")
k = F.col("k")
perf = (loans
        .withColumn("k_start", F.greatest(F.lit(0), F.months_between(F.lit(FIRST_SNAPSHOT).cast("date"), F.col("disb_month")).cast("int")))
        .filter(F.col("k_end") >= F.col("k_start"))
        .withColumn("k", F.explode(F.sequence(F.col("k_start"), F.col("k_end"))))
        .withColumn("snapshot_month", F.expr("add_months(disb_month, k)"))
        .withColumn("j", F.floor(u("j", lid, k) * 10))
        .withColumn("dpd", F.when(k == 0, 0)
                    .when(F.col("is_bad") & ~F.col("cured") & (k >= F.col("ds")), (k - F.col("ds") + 1) * 30 - F.col("j"))
                    .when(F.col("is_bad") & F.col("cured") & (k >= F.col("ds")) & (k < F.col("ds") + 2), (k - F.col("ds") + 1) * 30 - F.col("j"))
                    .when(u("late", lid, k) < 0.035, 1 + F.floor(u("ld", lid, k) * 25))
                    .otherwise(0).cast("int"))
        .withColumn("paid_months", F.when(F.col("is_bad") & ~F.col("cured") & (k >= F.col("ds")), F.col("ds") - 1).otherwise(k))
        .withColumn("outstanding_principal_vnd", F.round(F.col("principal_amount_vnd") *
                                                         F.greatest(F.lit(0.0), F.lit(1.0) - F.col("paid_months") / F.col("tenor_months"))).cast("bigint"))
        .withColumn("installment_due_vnd", F.when(k == 0, 0).otherwise(F.round(F.col("principal_amount_vnd") / F.col("tenor_months")
                                                                        + F.col("outstanding_principal_vnd") * F.col("interest_rate_pct") / 1200)).cast("bigint"))
        .withColumn("amount_paid_vnd", F.when(k == 0, 0).when(F.col("dpd") == 0, F.col("installment_due_vnd"))
                    .when(F.col("dpd") < 30, F.round(F.col("installment_due_vnd") * 0.5)).otherwise(0).cast("bigint"))
        .select("snapshot_month", "loan_id", "booking_system", "k", "outstanding_principal_vnd", "dpd",
                "installment_due_vnd", "amount_paid_vnd"))
save(perf, "_stg_perf", "staging (dropped at the end of setup)")
perf = spark.table(f"{SRC}._stg_perf")

core = (perf.filter(F.col("booking_system") == "CORE")
        .select("snapshot_month", "loan_id", "outstanding_principal_vnd", "dpd", "installment_due_vnd", "amount_paid_vnd",
                F.expr("to_timestamp(concat(cast(add_months(snapshot_month, 1) as string), ' 00:40:00'))").alias("loaded_at")))
save(core, "loan_performance_core",
     "Month-end loan performance from core banking (synthetic), Dec 2024 - Nov 2026. One row per loan per snapshot_month for loans "
     "booked in CORE (loan_accounts.source_system = CORE). Typed columns.")
comment_columns("loan_performance_core", {
    "snapshot_month": "Snapshot month as a DATE (first day of the month); values are month-end balances",
    "loan_id": "Joins to loan_accounts.loan_id",
    "outstanding_principal_vnd": "Outstanding principal at month end in VND",
    "dpd": "Days past due at month end (0 = current)",
    "installment_due_vnd": "Installment due in the month in VND",
    "amount_paid_vnd": "Amount paid in the month in VND",
    "loaded_at": "Time the core banking extract was loaded",
})

dlp = (perf.filter(F.col("booking_system") == "DLP")
       .select(F.date_format("snapshot_month", "yyyy-MM").alias("snapshot_month"),
               "loan_id",
               F.col("outstanding_principal_vnd").cast("string").alias("outstanding_principal"),
               # Format change in the 2026-11 export: loans not yet due are sent as 'N/A' instead of '0'
               F.when((F.col("snapshot_month") == F.lit(LAST_SNAPSHOT).cast("date")) & (F.col("k") == 0), F.lit("N/A"))
                .otherwise(F.col("dpd").cast("string")).alias("dpd"),
               F.col("installment_due_vnd").cast("string").alias("installment_due"),
               F.col("amount_paid_vnd").cast("string").alias("amount_paid"),
               F.concat(F.lit("dlp_loan_perf_"), F.date_format("snapshot_month", "yyyyMM"), F.lit(".csv")).alias("export_file"),
               F.expr("to_timestamp(concat(cast(date_add(add_months(snapshot_month, 1), 1) as string), ' 01:15:00'))").alias("ingested_at")))
save(dlp, "dlp_loan_performance_raw",
     "Month-end loan performance exported by the digital lending platform (DLP) as CSV and landed as strings (synthetic). "
     "One row per DLP loan (product UPL_DIG) per snapshot_month (format yyyy-MM). Cast the columns before use.")
comment_columns("dlp_loan_performance_raw", {
    "snapshot_month": "Snapshot month as a STRING yyyy-MM",
    "loan_id": "Joins to loan_accounts.loan_id",
    "outstanding_principal": "STRING. Outstanding principal at month end in VND",
    "dpd": "STRING. Days past due at month end",
    "installment_due": "STRING. Installment due in the month in VND",
    "amount_paid": "STRING. Amount paid in the month in VND",
    "export_file": "Name of the CSV export file from DLP",
    "ingested_at": "Time the file was ingested into Databricks",
})

ctl = (perf.join(loans.select("loan_id", "product_code"), "loan_id")
       .groupBy("snapshot_month", "product_code")
       .agg(F.count("*").alias("active_loan_count"), F.sum("outstanding_principal_vnd").alias("total_outstanding_vnd"))
       .withColumn("source", F.lit("FIN_GL_LOAN_SUBLEDGER"))
       .withColumn("extracted_at", F.expr("to_timestamp(concat(cast(date_add(add_months(snapshot_month, 1), 1) as string), ' 07:00:00'))")))
save(ctl, "ctl_portfolio_totals",
     "Finance control totals (synthetic) from the GL loan sub-ledger: number of active loans and total outstanding principal per "
     "snapshot_month and product_code. Any portfolio mart must reconcile to these numbers.")
comment_columns("ctl_portfolio_totals", {
    "snapshot_month": "Snapshot month as a DATE (first day of the month)",
    "product_code": "Joins to products.product_code",
    "active_loan_count": "Number of active loans at month end according to Finance",
    "total_outstanding_vnd": "Total outstanding principal at month end in VND according to Finance",
})

DPD_BUCKET = ("CASE WHEN dpd = 0 THEN 'Current' WHEN dpd <= 30 THEN '1-30' WHEN dpd <= 60 THEN '31-60' "
              "WHEN dpd <= 90 THEN '61-90' WHEN dpd <= 180 THEN '91-180' ELSE '181+' END")
dimc = spark.table(f"{SRC}.dim_customer")
gold = (perf.join(loans.select("loan_id", "customer_id", "product_code", "branch_code", "channel", "disbursement_date", "principal_amount_vnd"), "loan_id")
        .withColumn("month_end", F.last_day("snapshot_month"))
        .join(dimc.select("customer_id", F.col("segment").alias("customer_segment"), "valid_from", "valid_to"), "customer_id")
        .filter((F.col("valid_from") <= F.col("month_end")) & (F.col("valid_to").isNull() | (F.col("valid_to") > F.col("month_end"))))
        .join(F.broadcast(branches_df.select("branch_code", "branch_name", "province", "region")), "branch_code")
        .join(F.broadcast(products_df.select("product_code", "product_name")), "product_code")
        .withColumn("dpd_bucket", F.expr(DPD_BUCKET))
        .withColumn("is_new", F.trunc("disbursement_date", "month") == F.col("snapshot_month"))
        .groupBy("snapshot_month", "region", "province", "branch_code", "branch_name", "product_code", "product_name",
                 "channel", "customer_segment", "dpd_bucket")
        .agg(F.count("*").alias("active_loan_count"),
             F.sum("outstanding_principal_vnd").alias("outstanding_vnd"),
             F.sum(F.when(F.col("dpd") > 90, F.col("outstanding_principal_vnd")).otherwise(F.lit(0))).alias("npl_outstanding_vnd"),
             F.sum(F.when(F.col("dpd") > 90, 1).otherwise(0)).alias("npl_loan_count"),
             F.sum(F.when(F.col("is_new"), 1).otherwise(0)).alias("disbursed_count"),
             F.sum(F.when(F.col("is_new"), F.col("principal_amount_vnd")).otherwise(F.lit(0))).alias("disbursed_amount_vnd")))
save(gold, "gold_loan_portfolio_monthly",
     "Reference portfolio mart for unsecured consumer loans (synthetic), Dec 2024 - Nov 2026. Grain: snapshot_month x branch x product x "
     "channel x customer_segment x dpd_bucket. Customer segment is the SCD2 version valid at month end. Reconciles to ctl_portfolio_totals. "
     "For KPIs prefer the metric view mv_loan_portfolio.")
comment_columns("gold_loan_portfolio_monthly", {
    "snapshot_month": "Snapshot month as a DATE (first day of the month); month-end balances",
    "region": "Business region of the booking branch",
    "province": "Province of the booking branch",
    "branch_code": "Booking branch code",
    "branch_name": "Booking branch name",
    "product_code": "Product code",
    "product_name": "Product name (English)",
    "channel": "Origination channel: BRANCH, DSA, DIGITAL",
    "customer_segment": "Customer segment valid at month end: MASS, MASS_AFFLUENT, PRIORITY",
    "dpd_bucket": "Days-past-due bucket: Current, 1-30, 31-60, 61-90, 91-180, 181+",
    "active_loan_count": "Number of active loans",
    "outstanding_vnd": "Outstanding principal in VND",
    "npl_outstanding_vnd": "Outstanding principal of non-performing loans (DPD > 90, debt groups 3-5) in VND",
    "npl_loan_count": "Number of non-performing loans (DPD > 90)",
    "disbursed_count": "Loans disbursed in the snapshot month",
    "disbursed_amount_vnd": "Principal disbursed in the snapshot month in VND",
})

# COMMAND ----------

# MAGIC %md ## 5 · CASA transactions and credit bureau (CIC) inquiries (A-score feature sources)

# COMMAND ----------

N_TXN = 6_500_000
TXN_START = "2024-01-01"

# Payroll customers get a monthly SALARY credit
salary = (cust.filter("has_payroll_account")
          .select("customer_id", "monthly_income_vnd", "onboard_date")
          .withColumn("m", F.explode(F.sequence(F.lit(0), F.lit(34))))
          .withColumn("month_start", F.expr(f"add_months(DATE'{TXN_START}', m)"))
          .filter(F.col("month_start") >= F.trunc("onboard_date", "month"))
          .withColumn("txn_date", F.least(F.lit(AS_OF).cast("date"),
                                          F.expr("date_add(month_start, 24 + cast(floor(pmod(xxhash64('sd', customer_id, m), 7)) as int))")))
          .withColumn("amount_vnd", (F.round(F.col("monthly_income_vnd") * (F.lit(0.97) + F.lit(0.08) * u("sa", F.col("customer_id"), F.col("m"))) / 1e3) * 1e3).cast("bigint"))
          .withColumn("direction", F.lit("CR")).withColumn("txn_type", F.lit("SALARY")).withColumn("channel", F.lit("PAYROLL"))
          .withColumn("sec", F.lit(9 * 3600) + F.floor(u("ss", F.col("customer_id"), F.col("m")) * 3600 * 8))
          .withColumn("row_seed", F.col("m")))

# Everyday transactions, weighted to more affluent and more active customers
txn_tickets = (cust.select("customer_id", "segment")
               .withColumn("tickets", F.when(F.col("segment") == "PRIORITY", 4).when(F.col("segment") == "MASS_AFFLUENT", 2).otherwise(1))
               .withColumn("t", F.explode(F.sequence(F.lit(1), F.col("tickets"))))
               .withColumn("tt", F.row_number().over(Window.orderBy("customer_id", "t")) - 1)
               .select("tt", "customer_id"))
save(txn_tickets, "_stg_txn_tickets", "staging (dropped at the end of setup)")
txn_tickets = spark.table(f"{SRC}._stg_txn_tickets")
N_TXN_TICKETS = txn_tickets.count()

nid = F.col("n")
other = (spark.range(N_TXN).select((F.col("id") + 1).alias("n"))
         .withColumn("tt", F.pmod(F.xxhash64(F.lit("tc"), nid), F.lit(N_TXN_TICKETS)))
         .join(txn_tickets, "tt")
         .join(cust.select("customer_id", "segment", "onboard_date"), "customer_id")
         .withColumn("start", F.greatest(F.lit(TXN_START).cast("date"), F.col("onboard_date")))
         .withColumn("span", F.greatest(F.lit(1), F.datediff(F.lit(AS_OF).cast("date"), F.col("start"))))
         .withColumn("off", F.floor(F.pow(u("td", nid), F.lit(0.85)) * F.col("span")).cast("int"))
         .withColumn("txn_date", F.expr("date_add(start, off)"))
         .withColumn("txn_type", pick(u("tt", nid), [("TRANSFER_IN", 16), ("TRANSFER_OUT", 22), ("CARD_PAYMENT", 22),
                                                    ("QR_PAYMENT", 14), ("BILL_PAYMENT", 14), ("ATM_WITHDRAWAL", 12)]))
         .withColumn("direction", F.when(F.col("txn_type") == "TRANSFER_IN", F.lit("CR")).otherwise(F.lit("DR")))
         .withColumn("seg_x", F.when(F.col("segment") == "PRIORITY", 4.0).when(F.col("segment") == "MASS_AFFLUENT", 2.0).otherwise(1.0))
         .withColumn("amount_vnd", (F.greatest(F.lit(10_000.0), F.round(F.col("seg_x") *
                                   F.when(F.col("txn_type") == "TRANSFER_IN", lognormal("am", 3.0e6, 1.0, nid))
                                    .when(F.col("txn_type") == "TRANSFER_OUT", lognormal("am", 2.5e6, 1.0, nid))
                                    .when(F.col("txn_type") == "CARD_PAYMENT", lognormal("am", 450e3, 0.9, nid))
                                    .when(F.col("txn_type") == "QR_PAYMENT", lognormal("am", 180e3, 1.0, nid))
                                    .when(F.col("txn_type") == "BILL_PAYMENT", lognormal("am", 600e3, 0.6, nid))
                                    .otherwise(lognormal("am", 1.5e6, 0.6, nid)) / 1e3) * 1e3)).cast("bigint"))
         .withColumn("channel", F.when(F.col("txn_type") == "ATM_WITHDRAWAL", F.lit("ATM"))
                     .when(F.col("txn_type") == "CARD_PAYMENT", F.when(u("cc", nid) < 0.6, F.lit("POS")).otherwise(F.lit("ECOM")))
                     .otherwise(pick(u("chn", nid), [("MOBILE", 85), ("INTERNET", 10), ("BRANCH", 5)])))
         .withColumn("sec", F.lit(6 * 3600) + F.floor(u("sec", nid) * 3600 * 17))
         .withColumn("row_seed", nid))

txn_cols = ["customer_id", "txn_date", "amount_vnd", "direction", "txn_type", "channel", "sec", "row_seed"]
casa = (other.select(*txn_cols).withColumn("src", F.lit(1))
        .unionByName(salary.select(*txn_cols).withColumn("src", F.lit(2)))
        .withColumn("txn_id", F.when(F.col("src") == 1, F.col("row_seed").cast("bigint"))
                    .otherwise(F.lit(100_000_000) + F.substring("customer_id", 2, 8).cast("bigint") * 100 + F.col("row_seed")))
        .withColumn("account_id", F.concat(F.lit("CA"), F.substring("customer_id", 2, 8)))
        .withColumn("txn_ts", F.expr("timestamp_seconds(unix_timestamp(cast(txn_date as timestamp)) + sec)"))
        .select("txn_id", "account_id", "customer_id", "txn_ts", "txn_date", "amount_vnd", "direction", "txn_type", "channel"))
save(casa, "casa_transactions",
     "Current and savings account (CASA) transactions (synthetic), Jan 2024 - Nov 2026, ~8M rows. One row per transaction. "
     "Salary credits have txn_type = SALARY. Large table: always filter on txn_date or join on customer_id.")
comment_columns("casa_transactions", {
    "txn_id": "Transaction ID",
    "account_id": "CASA account number",
    "customer_id": "Account holder. Joins to dim_customer.customer_id",
    "txn_ts": "Transaction timestamp (local time, Asia/Ho_Chi_Minh)",
    "txn_date": "Transaction date",
    "amount_vnd": "Absolute transaction amount in VND (always positive; see direction)",
    "direction": "CR = money in (credit), DR = money out (debit)",
    "txn_type": "SALARY, TRANSFER_IN, TRANSFER_OUT, CARD_PAYMENT, QR_PAYMENT, BILL_PAYMENT, ATM_WITHDRAWAL",
    "channel": "MOBILE, INTERNET, BRANCH, ATM, POS, ECOM, PAYROLL",
})

N_INQ = 450_000
inq_tickets = (cust.select("customer_id", "credit_hunger")
               .withColumn("tickets", F.when(F.col("credit_hunger") == "HIGH", 14).when(F.col("credit_hunger") == "MEDIUM", 5).otherwise(1))
               .withColumn("t", F.explode(F.sequence(F.lit(1), F.col("tickets"))))
               .withColumn("it", F.row_number().over(Window.orderBy("customer_id", "t")) - 1)
               .select("it", "customer_id", "credit_hunger"))
save(inq_tickets, "_stg_inq_tickets", "staging (dropped at the end of setup)")
inq_tickets = spark.table(f"{SRC}._stg_inq_tickets")
N_INQ_TICKETS = inq_tickets.count()

qid = F.col("n")
cic = (spark.range(N_INQ).select((F.col("id") + 1).alias("n"))
       .withColumn("it", F.pmod(F.xxhash64(F.lit("ic"), qid), F.lit(N_INQ_TICKETS)))
       .join(inq_tickets, "it")
       .withColumn("off", F.floor(F.pow(u("qd", qid), F.lit(0.8)) * 1278).cast("int"))  # 2023-06-01 .. 2026-11-30
       .withColumn("inquiry_date", F.expr("date_add(DATE'2023-06-01', off)"))
       .withColumn("inquirer_type", F.when(F.col("credit_hunger") == "HIGH", pick(u("qt", qid), [("FINANCE_COMPANY", 55), ("BANK", 38), ("OTHER", 7)]))
                   .otherwise(pick(u("qt", qid), [("BANK", 60), ("FINANCE_COMPANY", 33), ("OTHER", 7)])))
       .withColumn("purpose", pick(u("qp", qid), [("CONSUMER_LOAN", 60), ("CREDIT_CARD", 25), ("MORTGAGE", 8), ("OTHER", 7)]))
       .select(F.format_string("Q%09d", qid).alias("inquiry_id"), "customer_id", "inquiry_date", "inquirer_type", "purpose"))
save(cic, "cic_inquiries",
     "Credit bureau (CIC, National Credit Information Center of Vietnam) inquiries about OCB customers made by other lenders "
     "(synthetic), Jun 2023 - Nov 2026. Many recent inquiries signal credit-seeking behaviour.")
comment_columns("cic_inquiries", {
    "inquiry_id": "Inquiry ID",
    "customer_id": "Customer the inquiry is about. Joins to dim_customer.customer_id",
    "inquiry_date": "Date of the credit bureau inquiry",
    "inquirer_type": "Type of lender that made the inquiry: BANK, FINANCE_COMPANY, OTHER",
    "purpose": "Declared purpose: CONSUMER_LOAN, CREDIT_CARD, MORTGAGE, OTHER",
})

# COMMAND ----------

# MAGIC %md ## 6 · Metric view with the governed KPI definitions (used by Lab 2B and Genie)

# COMMAND ----------

MV_YAML = f"""
version: 1.1
source: {SRC}.gold_loan_portfolio_monthly
comment: "Unsecured consumer loan portfolio KPIs (synthetic data). Month-end balances. NPL = loans more than 90 days past due (debt groups 3-5)."
dimensions:
  - name: snapshot_month
    expr: snapshot_month
    comment: "Snapshot month (first day of the month); balances are month-end"
  - name: region
    expr: region
    comment: "Business region of the booking branch"
  - name: province
    expr: province
  - name: branch_code
    expr: branch_code
  - name: branch_name
    expr: branch_name
  - name: product_code
    expr: product_code
  - name: product_name
    expr: product_name
  - name: channel
    expr: channel
    comment: "Origination channel: BRANCH, DSA, DIGITAL"
  - name: customer_segment
    expr: customer_segment
  - name: dpd_bucket
    expr: dpd_bucket
    comment: "Days-past-due bucket: Current, 1-30, 31-60, 61-90, 91-180, 181+"
measures:
  - name: active_loans
    expr: SUM(active_loan_count)
    comment: "Number of active loans at month end"
  - name: outstanding_vnd
    expr: SUM(outstanding_vnd)
    comment: "Outstanding principal (du no) in VND. Only add across months as an average, never as a sum"
  - name: npl_outstanding_vnd
    expr: SUM(npl_outstanding_vnd)
    comment: "Outstanding principal of loans with DPD > 90 (no xau, debt groups 3-5) in VND"
  - name: npl_ratio
    expr: SUM(npl_outstanding_vnd) / NULLIF(SUM(outstanding_vnd), 0)
    comment: "NPL ratio (ty le no xau) = NPL outstanding / total outstanding"
  - name: npl_loans
    expr: SUM(npl_loan_count)
  - name: disbursed_amount_vnd
    expr: SUM(disbursed_amount_vnd)
    comment: "Principal disbursed (giai ngan) in the month in VND"
  - name: disbursed_loans
    expr: SUM(disbursed_count)
  - name: avg_outstanding_per_loan_vnd
    expr: SUM(outstanding_vnd) / NULLIF(SUM(active_loan_count), 0)
"""
spark.sql(f"CREATE OR REPLACE VIEW {SRC}.mv_loan_portfolio WITH METRICS LANGUAGE YAML AS $${MV_YAML}$$")
print("  mv_loan_portfolio created")
display(spark.sql(f"""
  SELECT product_name, MEASURE(active_loans) AS active_loans, MEASURE(outstanding_vnd) AS outstanding_vnd,
         ROUND(MEASURE(npl_ratio) * 100, 2) AS npl_ratio_pct
  FROM {SRC}.mv_loan_portfolio
  WHERE snapshot_month = DATE'{LAST_SNAPSHOT}'
  GROUP BY ALL ORDER BY outstanding_vnd DESC"""))

# COMMAND ----------

# MAGIC %md ## 7 · Clean up staging tables, grant access, summary

# COMMAND ----------

for t in ["_stg_customer_raw", "_stg_customer", "_stg_cust_tickets", "_stg_apps", "_stg_loans", "_stg_perf", "_stg_txn_tickets", "_stg_inq_tickets"]:
    spark.sql(f"DROP TABLE IF EXISTS {SRC}.{t}")

# Best-effort tags: a workspace with governed tag policies may reject free-form tags, which is fine for the labs
try:
    for col in ["full_name", "national_id", "phone_number"]:
        spark.sql(f"ALTER TABLE {SRC}.dim_customer ALTER COLUMN {col} SET TAGS ('pii' = 'true')")
    spark.sql(f"ALTER SCHEMA {SRC} SET TAGS ('domain' = 'retail_lending', 'data_classification' = 'synthetic')")
except Exception as e:  # noqa: BLE001
    print(f"  (tags skipped: {str(e)[:120]})")

if GROUP:
    try:
        spark.sql(f"GRANT USE CATALOG, CREATE SCHEMA ON CATALOG {CATALOG} TO `{GROUP}`")
        spark.sql(f"GRANT USE SCHEMA, SELECT ON SCHEMA {SRC} TO `{GROUP}`")
        print(f"  granted USE CATALOG + CREATE SCHEMA on {CATALOG} and SELECT on {SRC} to `{GROUP}`")
    except Exception as e:  # noqa: BLE001
        print(f"  !! grants failed, grant manually: {str(e)[:200]}")

display(spark.sql(f"SHOW TABLES IN {SRC}"))
print(f"Setup finished in {time.time() - T0:,.0f}s. Next: run setup/01_validate_setup.")
