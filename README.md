# OCB × Databricks · Genie Code hands-on workshop

A self-contained, **2-hour hands-on workshop** on Genie Code for OCB's data teams (Data Engineering & Platform, Data Analytics, Data Science), built on **three use cases from OCB's own Genie Code use case list**.
All data is **synthetic and seeded**: no real customers, and the same numbers in every workspace.

| | Use case | Lab | Who |
|---|---|---|---|
| **A** | Context-aware coding: find the data, generate 1/3/6/12-month features, check every column, convert legacy Oracle SQL, follow team conventions | [Lab 1](labs/lab1_context_aware_coding/LAB1_GUIDE.md) · 35 min | Everyone |
| **B** | Agent mode under supervision: debug a failing job, find the join that inflates the numbers, optimize and prove nothing changed, schedule it | [Lab 2A](labs/lab2a_debug_optimize_schedule/LAB2A_GUIDE.md) · 40 min | DE & Platform track |
| **C** | From a business request to a governed AI/BI dashboard, then share and operate it | [Lab 2B](labs/lab2b_request_to_dashboard/LAB2B_GUIDE.md) · 40 min | DA / DS track |

Each attendee does **two labs**: Lab 1, then one track. The full plan, with use case selection, agenda, roles, timeline and risks, is in [`docs/01_workshop_plan.md`](docs/01_workshop_plan.md).

## Agenda (120 min)

| Time | Block |
|---|---|
| 0:00–0:10 | Opening: the three use cases, how Genie Code works today, house rules, live demo |
| 0:10–0:15 | [Start Here](labs/00_Start_Here.py): environment check and Genie Code settings |
| 0:15–0:50 | **Lab 1** · context-aware coding (everyone) |
| 0:50–1:00 | Break and catch-up |
| 1:00–1:40 | **Lab 2A** (debug → fix → optimize → schedule) **or Lab 2B** (request → dashboard) |
| 1:40–2:00 | Show and tell · production guardrails, cost and Q&A · next steps |

## Quick start

### Facilitators (once, about 10 minutes)

1. Check the [prerequisites](docs/03_prerequisites_checklist.md) with OCB's admins.
2. Bring this repo into the workspace as a **Git folder**, then run [`setup/00_setup_workshop`](setup/00_setup_workshop.py) (about 4 min on serverless) and [`setup/01_validate_setup`](setup/01_validate_setup.py). Both take the `catalog` widget (default `ocb_genie_code_lab`).
   Or use the bundle:
   ```bash
   databricks bundle deploy --profile <profile>
   databricks bundle run workshop_setup --profile <profile>       # data + validation
   databricks bundle run workshop_smoke_test --profile <profile>  # Start Here + solutions, at T-2 and on the day
   ```
3. Read the [facilitator guide](docs/02_facilitator_guide.md) and the [answer key](docs/05_answer_key.md).

### Attendees (5 minutes, before the workshop)

1. **Workspace → Create → Git folder** → paste this repo's URL → create it in your home folder.
2. Open `labs/00_Start_Here`, click **Run all** on serverless, and follow the four settings at the bottom.
3. Keep [`genie_code/prompt_cheat_sheet.md`](genie_code/prompt_cheat_sheet.md) open during the labs.

## Repository map

```
AGENTS.md                         Team conventions: Genie Code reads this for every notebook below this folder
labs/
  00_Start_Here.py                Environment check, personal schema, Genie Code settings
  lab1_context_aware_coding/      Lab 1 notebook + guide (EN/VI prompts)
  lab2a_debug_optimize_schedule/  Legacy portfolio-mart notebook (3 planted issues) + guide
  lab2b_request_to_dashboard/     Business request + guide
genie_code/
  skills/ocb-reconciliation/      Skill: before/after and control-total validation
  skills/ocb-dashboard-standards/ Skill: OCB AI/BI dashboard standards
  workspace_instructions_example.md   Starter workspace instructions for OCB admins (production safety)
  prompt_cheat_sheet.md
setup/                            00 create data · 01 validate · 99 teardown (facilitators)
solutions/                        Reference solutions for Labs 1 and 2A
docs/
  01_workshop_plan.md             The plan
  02_facilitator_guide.md         Minute-by-minute run of show, demo script, coaching notes
  03_prerequisites_checklist.md   What to enable, with owners and checks
  04_advisory_answers.md          Answers to OCB's open questions: cost, automation, Genie One, safety, repos
  05_answer_key.md                Expected results and reference numbers
slides/opening_and_wrapup.md      Slide-by-slide content for the talk blocks
databricks.yml, resources/        Optional bundle for facilitators (setup and smoke-test jobs)
```

## The data

`ocb_genie_code_lab.lab_data`: unsecured consumer lending for a Vietnamese bank. Applications from July 2022, monthly portfolio snapshots December 2024 – November 2026.

| Table | Rows | Used in |
|---|---:|---|
| `loan_applications` | 420,000 | Lab 1 (A-score population) |
| `casa_transactions` | 8.6 M | Lab 1 |
| `cic_inquiries` | 450,000 | Lab 1 |
| `dim_customer` (SCD Type 2) | 256,511 | Labs 1, 2A |
| `loan_accounts` | 276,792 | Labs 2A, 2B |
| `loan_performance_core` · `dlp_loan_performance_raw` | 2.5 M · 0.5 M | Lab 2A |
| `ctl_portfolio_totals` | 96 | Lab 2A (Finance reconciliation) |
| `gold_loan_portfolio_monthly` · metric view `mv_loan_portfolio` | 83,972 | Lab 2B |
| `branches` · `products` | 53 · 4 | All |

Every table and column has a Unity Catalog comment; that is part of what makes Genie Code accurate.

## Verified

Dry-run on a serverless Databricks workspace in December 2026: setup about 4 min; validation ✅;
the legacy notebook fails exactly as designed (cast error, then reconciliation); the fixed version reconciles with Finance;
the optimized version runs in about 20 s instead of about 88 s with an identical output (Delta time travel `EXCEPT ALL` = 0 rows both ways).
Details in [`docs/05_answer_key.md`](docs/05_answer_key.md).

---

*Prepared by the Databricks account team for OCB. Synthetic data only; the roles, ticket and request in the labs are fictional.*
