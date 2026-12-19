# Slides: opening (10 min) and wrap-up (20 min)

Slide-by-slide content for the two talk blocks. Keep each slide to its headline plus three or four lines; the labs carry the detail.
Speaker notes are in *italics*.

The workshop deck has 22 slides: these 13 talk slides, plus slides for the agenda and the hands-on blocks. The facilitator guide uses the deck's numbering:

| This file | Workshop deck |
|---|---|
| 1 · Title | 1 |
| (deck only) | 2 · Agenda |
| 2–7 · Your use cases → House rules | 3–8 |
| (deck only) | 9 · Live demo · 10 · Start Here · 11 · Lab 1 · 12 · Break · 13 · Choose your track · 14 · Lab 2A · 15 · Lab 2B |
| 8 · Show and tell | 16 |
| 9 · Cost | 17 |
| 10 · Automation and Genie One at scale | 18 (automation) and 19 (Genie One at scale) |
| 11 · Safe in production | 20 |
| 12 · Repos and context | 21 |
| 13 · Next steps | 22 |

---

## Opening

### 1 · Genie Code at OCB: from assistant to agent

OCB × Databricks · hands-on workshop · [date] · [facilitators]

*OCB host opens (2 min): why the data team invested two hours today, and what they want to see afterwards.*

### 2 · Your use cases, today's three

| OCB's list | Today |
|---|---|
| Coding assistant for repetitive tasks (+ A-score data exploration) | **A · Lab 1**, everyone |
| Agent mode: debug, fix, optimize, schedule; data quality; end-to-end flows | **B · Lab 2A**, DE & Platform track |
| Dashboards end to end | **C · Lab 2B**, DA / DS track |
| Multi-repo infra tracing | Follow-up clinic on your own repos |

*Two labs per person, not three. Everything runs on synthetic bank data in your own schema.*

### 3 · One agent across the workspace

Notebooks · SQL editor · Lakeflow pipelines · Jobs · AI/BI dashboards · MLflow · full-page command center · scheduled tasks

It plans, retrieves context, runs code, reads the results and fixes its own errors.

*Chats follow you from page to page. Several chats can run in parallel.*

### 4 · Context is the difference

- **Unity Catalog:** tables, columns, comments, lineage, metric views: real names, not guesses
- **Your work:** the open notebook, `@table`, `@notebook`, `@file`, `@cell`
- **Your rules:** `AGENTS.md` in Git folders · workspace and user instructions · skills · memory

*This is why code from an external chat tool needs fixing and Genie Code's code usually runs first time.*

### 5 · You stay in control

- Genie Code acts **as you**: it can never exceed your Unity Catalog permissions
- **Auto-approve** (default): an AI judge lets safe steps run and blocks actions beyond your request. **Ask first**: you approve every step
- Changes arrive as **diffs**; production changes go through Git, review and CI/CD

*In Lab 2A you will use Ask first on purpose.*

### 6 · Banks already doing this

- **Banco Bradesco:** new ML optimization features for its credit pricing engines in about **8 hours instead of 80**, with Genie Code
- **NAB:** early use shows **2–4 days** of development time saved per use case, with Databricks' Genie and Genie Code tools
- *"In banking, we must balance speed with strong governance, and this approach lets us do both."* (Jessica Cuthbertson, NAB Executive for Data and Analytics)

*Sources: Bradesco, databricks.com/customers/banco-bradesco/genie-code. NAB, its own press release of 18 June 2026 on nab.com.au ("NAB first bank in Australia rolling out conversational AI data tool…"), which is where the 2–4 days and the quote appear. Attribute precisely: NAB's figure covers the Genie and Genie Code rollout together.*

### 7 · House rules for today

1. **One chat per task**: focused answers, lower cost
2. **Point, don't make it search**: `@` the table or the cell
3. **Trust, then verify**: every guide step has *What good looks like*
4. **Model on Auto**, prompts in English or Vietnamese, identifiers exactly as in Unity Catalog

*Then the 3-minute live demo (facilitator guide), then Start Here.*

---

## Wrap-up

### 8 · Show and tell

Lab 2A: the reconciliation ✅ and the runtime before and after · Lab 2B: the dashboard and its three messages

*One volunteer per track, 4 minutes each, the volunteer drives.*

### 9 · What it costs, and how to keep it low

- **Genie Code:** a free monthly allowance per user, then pay-as-you-go. **Budgets** per account, workspace, group and user, with alerts
- **Habits:** one chat per task, `@` references, clear verification targets, **skills** for repeated work, model on Auto
- **Compute:** gold aggregates and metric views for BI, a right-sized serverless warehouse, refresh on the data's cadence, serverless jobs
- Genie One and Genie Agents usage by users is free during the current promotion (through 31 Jan 2027)

*Drop the last line if the workshop is after 31 January 2027.*

### 10 · How far automation goes, and Genie One at scale

- Requirement → spec → data → datasets → dashboard: **agent work with human review**
- Access, publishing and production promotion: **human decisions, by design**
- **Build with Genie Code, consume in Genie One**, one KPI definition in a Unity Catalog metric view, standards as skills and instructions

### 11 · Safe in production

1. Genie Code acts as the user, under Unity Catalog permissions
2. Agents work in DEV; PILOT and PROD change only through CI/CD (bundles, run as service principals)
3. People approve: Ask first near shared assets, feature branches, merge-request review, branch protection
4. Everything is auditable: audit logs, Genie Code events, traces (Beta), shared chats

### 12 · Repos and context

- Genie Code doesn't load whole repos: it works from what you open, reference and retrieve, plus `AGENTS.md` on the path
- One Git folder per repo under a parent folder with a **platform-map `AGENTS.md`**; lineage system tables for job → table
- Git folder limits: 1 GB per working branch; fewer than 20,000 assets recommended; no monorepos (use sparse checkout)

### 13 · Next steps

1. **Platform mapping clinic** on OCB's own repos (60–90 min)
2. **Production guardrails session**: workspace instructions, approval policy, bundles and CI/CD, traces
3. **Two-week pilot**: one real pipeline and one real report, measured with the Genie Code events dashboard

*Survey QR code. Thank the OCB host and admins.*
