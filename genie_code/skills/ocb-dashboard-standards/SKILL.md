---
name: ocb-dashboard-standards
description: OCB standards for AI/BI dashboards. Use when creating, editing, reviewing, beautifying or sharing an AI/BI dashboard for OCB, including KPI counters, page layout, number formats (VND in billions, tỷ đồng), colors, titles, filters, footnotes and sharing rules.
---

# OCB AI/BI dashboard standards (workshop edition)

Example standards written for the workshop. Replace them with the bank's own BI guidelines before reusing them.

## Data

- Use the governed metric view `ocb_genie_code_lab.lab_data.mv_loan_portfolio` whenever the KPI exists there. Do **not** re-implement NPL ratio, outstanding or disbursement in custom SQL.
- Never build a dashboard dataset on raw transaction tables (`casa_transactions`) or on tables that contain PII.
- Outstanding is a month-end balance: across months show it per month or as an average, never as a sum.

## Layout

1. **Header row:** title, one-line purpose, and the global filters: Month (single select, default = latest month), Region, Product, Channel.
2. **KPI row:** four counters, left to right: Outstanding (tỷ VND) · NPL ratio (%) · Active loans · Disbursed this month (tỷ VND).
3. **Trend row:** outstanding and NPL ratio over the last 24 months (bar for outstanding, line for NPL ratio).
4. **Breakdown row:** NPL ratio by region, NPL ratio by product, DPD bucket distribution.
5. **Detail:** top 10 branches by NPL ratio (only branches with outstanding ≥ 50 tỷ VND), as a table.
6. **Footnote** (text widget at the bottom): `Source: mv_loan_portfolio (Unity Catalog) · Month-end balances · NPL = DPD > 90 (debt groups 3–5) · Refreshed monthly on the 2nd`.

## Formats

- VND amounts in billions: value / 1e9, one decimal, suffix ` tỷ` (format example: `1,234.5 tỷ`). Thousands separators always.
- Ratios as percentages with 2 decimals (format example: `2.15%`). Counts as integers with separators.
- Titles in sentence case, stating the measure and unit: `NPL ratio by region (%)`. Add the Vietnamese term in brackets for business KPIs: `Outstanding (dư nợ)`, `NPL ratio (tỷ lệ nợ xấu)`, `Disbursement (giải ngân)`.
- Every chart has a one-line description that says how to read it.

## Colors

- Use the bank's brand palette if one is configured. Otherwise use a neutral palette.
- Risk measures (NPL ratio, DPD 91+) are always red; healthy or current measures are green or neutral. Use the same color for the same product on every chart.

## Sharing

- Share with **groups**, never with individual users or "All users".
- Publish with embedded credentials only for audiences the data owner has approved. Otherwise publish with individual (viewer) credentials so Unity Catalog row filters and masks apply per viewer.
- Schedule refreshes after the data lands (month-end close: the 2nd of each month), not more often than the data changes.
