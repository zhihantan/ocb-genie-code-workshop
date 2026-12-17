# Business request: monthly unsecured loan portfolio health dashboard

> Fictional request written for the workshop. The roles are illustrative and the numbers come from the synthetic lab data.

**From:** Head of Consumer Lending Risk, Retail Banking Division
**To:** Data Analytics Department (PTDL)
**Subject:** [Request] Unsecured loan portfolio health dashboard for the monthly risk committee

---

Hi team,

Every month-end we build the unsecured lending pack for the risk committee by hand in Excel, from three different extracts.
It takes about two days, and the numbers do not always match Finance. We would like a self-service AI/BI dashboard instead.

### Questions the dashboard must answer every month

1. **Size and growth.** How large is the unsecured consumer loan portfolio, and how fast is it growing?
   Outstanding balance, number of active loans and disbursement in the month.
2. **Asset quality.** Is asset quality deteriorating, and where?
   NPL ratio overall, by product and by region, as a 24-month trend, plus the split of the book by DPD bucket.
3. **Branches to watch.** Which branches need attention?
   Top 10 branches by NPL ratio, ignoring small branches (less than 50 billion VND outstanding).
4. **Digital lending.** Is digital lending growing safely?
   Digital share of disbursement, and the NPL ratio of the digital instant loan compared with the other products.

### Definitions (please use exactly these)

| Term | Definition |
|---|---|
| Outstanding (dư nợ) | Principal outstanding at month end |
| NPL (nợ xấu) | Loans more than 90 days past due (debt groups 3–5) |
| NPL ratio (tỷ lệ nợ xấu) | NPL outstanding ÷ total outstanding |
| Disbursement (giải ngân) | Principal of the loans disbursed in the month |

Only use numbers that reconcile with Finance. Please do not create new definitions in the dashboard.

### Filters

Month (default: latest month), region, product, channel.

### Audience and access

- Risk committee members and the retail risk team (about 25 people), **view only**.
- Later, regional branch managers should see **only their own region**. Please tell us what that would need.

### Refresh

Monthly, after month-end close: on the **2nd of each month at 08:00**. A short e-mail to me when it has refreshed would help.

### Nice to have

- A text box at the top with the three key messages of the month.
- Vietnamese names next to the KPI titles (dư nợ, tỷ lệ nợ xấu, giải ngân).

Thank you!
