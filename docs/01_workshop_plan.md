# OCB × Databricks · Genie Code hands-on workshop: plan

**Version 1.0 · December 2026** · prepared by the Databricks account team for OCB's data teams

## At a glance

| | |
|---|---|
| **Format** | 2 hours, hands-on, in a room at OCB (a dial-in link works for remote attendees) |
| **Audience** | OCB data practitioners: Data Engineering & Platform (KT&NTDL), Data Analytics (PTDL), Data Science (KHDL). Data Governance (QTDL) welcome |
| **Size** | Up to 25 hands-on attendees, with 1 facilitator per 10–12 people |
| **Use cases** | 3, all taken from OCB's own Genie Code use case list (see section 2) |
| **Shape** | One shared lab for everyone, then a choice of two track labs. **Each person does 2 labs, not 3** |
| **Time on keyboard** | About 80 of the 120 minutes |
| **Environment** | OCB DEV workspace (recommended) or a Databricks-provided workspace, loaded with **synthetic** bank data. No real customer data is needed |
| **Materials** | This repository: setup notebooks, lab notebooks and guides, Genie Code skills and instructions, solutions, facilitator guide, answers to OCB's open questions |

## 1 · Why this workshop

OCB's teams already use Genie Code in seven areas (OCB use case list, English tab). Their notes show three recurring needs:

1. **Stop copy-pasting into external AI tools.** Code generated outside Databricks doesn't know OCB's tables, has to be fixed by hand, and exposes internal structures.
2. **Hand over multi-step work safely.** Debugging, fixing, optimizing and scheduling, with people approving each step, especially near production.
3. **Scale it across departments**, with clear answers on cost, automation limits, Genie Code with Genie One, and production guardrails.

The workshop takes attendees from *"an assistant I paste into"* to *"an agent that works on our data, under our rules and our supervision"*, on problems that mirror their own.

**By the end, every attendee has:**

- generated, run and verified code that uses Unity Catalog context (real tables, columns, comments and data);
- completed one end-to-end task in their track: *debug → fix → optimize → schedule*, or *business request → governed dashboard*;
- used the mechanisms that encode team standards: `AGENTS.md`, skills, approval modes;
- heard Databricks' answers to OCB's open questions on cost, automation, Genie One and production safety (written up in [`04_advisory_answers.md`](04_advisory_answers.md)).

## 2 · Use case selection: 3 of OCB's 7

Selection criteria: **(a)** frequent, painful work today; **(b)** covers all three teams; **(c)** can be done hands-on in 40 minutes or less on synthetic data; **(d)** shows Genie Code capabilities OCB is not using yet.

| # | OCB use case, in the order of OCB's list (department) | In the workshop | Why |
|---|---|---|---|
| 1 | A-score model: data mapping and exploration (Data Science) | **Lab 1, step 1** (warm-up) | Five minutes of `/findTables` and questions about grain, joins and PII. It is the natural first step of use case A |
| 2 | Build AI/BI dashboards automatically, end to end (Data Analytics) | **Use case C · Lab 2B** | The only Data Analytics use case. It also carries OCB's questions on cost, automation and Genie One at scale |
| 3 | Coding assistant for small, repetitive tasks (Data Engineering & Platform) | **Use case A · Lab 1** | Everyone's daily work, and where the copy-paste habit lives. Covers bulk generation (1M/3M/6M/12M), Oracle → Spark SQL and conventions |
| 4 | Understand context to debug, create jobs and act under supervision, agent mode (Data Engineering & Platform) | **Use case B · Lab 2A** | Agent mode with **Ask first** approvals, job creation, and the production-safety question |
| 5 | Trace infra code across multiple repos (Data Engineering & Platform) | **Not hands-on.** Answered in [`04_advisory_answers.md`](04_advisory_answers.md) and offered as a follow-up clinic | Needs OCB's own Terraform, bundle and CI/CD repos and Git access; synthetic repos would not show real value in 2 hours |
| 6 | Fix code, debug quickly, optimize end-to-end flows (Data Engineering & Platform) | **Use case B · Lab 2A**, steps 1–3 | Same loop as #4: error log → fix in place → tune → prove before/after |
| 7 | Debug data quality issues and optimize queries (Data Engineering & Platform) | **Use case B · Lab 2A**, steps 2–3 | *"Which source is affecting the result"* and *"which join is the bottleneck"* are the heart of Lab 2A |

**The three workshop use cases**

| | Use case | Lab | Who | OCB use cases (#) |
|---|---|---|---|---|
| **A** | Context-aware coding: discover, generate, check, convert, standardize | Lab 1 (35 min) | Everyone | 3 (+1) |
| **B** | Agent mode under supervision: debug → fix → optimize → schedule | Lab 2A (40 min) | Data Engineering & Platform track | 4, 6, 7 |
| **C** | Business request → governed AI/BI dashboard → share and operate | Lab 2B (40 min) | Data Analytics / Data Science track | 2 |

## 3 · Format: why it is not packed

- **Two labs per person.** Everyone does Lab 1; then each attendee picks the track that matches their job. Use cases #4, #6 and #7 describe one daily loop, so Lab 2A teaches them as one story instead of three demos.
- **Core path at about 75–80% of each time box.** Each lab ends with a short **flex step** (Lab 1 step 5, Lab 2A step 4, Lab 2B step 5) and a few minutes of buffer. If a group runs late, the facilitator shows the flex step from the front, so nobody has to rush. Fast attendees continue with stretch goals.
- **Buffers.** A 10-minute break between the labs doubles as catch-up time, and the wrap-up is fixed at 20 minutes.
- **Self-paced written guides** with *"what good looks like"* checks, so facilitators coach instead of dictating clicks.
- **Verified data and notebooks.** The data setup, lab notebooks and reference solutions were dry-run on serverless, with timings. Facilitators dry-run the Genie Code prompts in the target workspace at T-10 (section 8).

## 4 · Agenda (120 minutes)

| Time | Block | Who | Format |
|---|---|---|---|
| 0:00–0:10 | **Opening:** why we're here, the 3 use cases, how Genie Code works today (agent, context, approvals, customizations), house rules. 3-minute live demo | All | Talk + demo |
| 0:10–0:15 | **Start Here:** environment check, personal schema, Genie Code settings, register skills | All | Hands-on |
| 0:15–0:50 | **Lab 1 · Context-aware coding** (use case A): find the data → 24 window features → column-by-column checks → Oracle conversion → conventions with `AGENTS.md` | All | Hands-on |
| 0:50–1:00 | **Break** and catch-up buffer | All | |
| 1:00–1:40 | **Track lab, choose one:**<br>**Lab 2A** · Debug, fix, optimize and schedule under supervision (use case B)<br>**Lab 2B** · Business request → AI/BI dashboard (use case C) | DE & Platform → 2A<br>DA / DS → 2B | Hands-on |
| 1:40–1:48 | **Show and tell:** one attendee per track shows their result (4 minutes each) | All | Demo |
| 1:48–1:58 | **Production guardrails, cost and Q&A:** answers to OCB's open questions | All | Talk + Q&A |
| 1:58–2:00 | **Next steps and survey** | All | |

## 5 · Lab summaries

### Lab 1 · Context-aware coding (35 min, everyone): use case A

**Scenario:** the Data Science team builds a new A-score for unsecured consumer loans.

| Step | Min | What attendees do | Genie Code capability | Success check |
|---|---|---|---|---|
| 1 | 5 | `/findTables`, then grain, joins, PII and date ranges for four tables | Unity Catalog metadata and comments, data queries | Mentions SCD2 `dim_customer` and the three PII columns |
| 2 | 8 | One prompt → 24 features (6 measures × 1/3/6/12 months) → run | Bulk, structured code that uses real names; runs the code | 222,241 rows; names follow `AGENTS.md` |
| 3 | 5 | Null, negative, min/max and uniqueness checks for every column | Repetitive generation | One query for all 24 columns, all checks green |
| 4 | 7 | Convert a legacy Oracle query (`(+)`, `DECODE`, `NVL2`, different code values) | Conversion that looks up the real code values in the data | 126,788 rows: the outer join is preserved |
| 5 · flex | 5 | Review against `AGENTS.md`, add comments | Project instructions in Git folders; standards without admin rights | Cites the rules; adds table and column comments |

Core path: 26 of the 33 minutes on the keyboard (setup and steps 1–4). The CIC feature table is a stretch goal.

### Lab 2A · Debug, fix, optimize and schedule (40 min, DE & Platform): use case B

**Scenario:** a legacy monthly portfolio mart, ticket DATA-1184: the November run fails, numbers are too high since September, and it is slow.
Approval mode is **Ask first**, so every tool call is approved by the attendee.

| Step | Min | What happens | Root cause (planted) | Success check |
|---|---|---|---|---|
| 1 | 7 | **Diagnose Error** → ask for evidence → approve a fix | DLP export now sends `dpd = 'N/A'` for new loans (2,644 rows) | Explicit rule `'N/A'` → 0; other bad values still fail |
| 2 | 10 | *"Find which join makes outstanding too high; evidence first"* → fix | `dim_customer` became SCD2; join fan-out +28% | Reconciles with Finance for all 4 products |
| 3 | 10 | *"Find the bottleneck, optimize, prove identical"* with the `ocb-reconciliation` skill | Python UDF plus a region × product loop | About 1.5 min → about 20 s; `EXCEPT ALL` = 0 both ways |
| 4 · flex | 7 | *"Create a monthly job …"* (serverless, schedule, parameters, retry, alert) | | Job created and paused; settings match the prompt |

Core path: 27 of the 37 minutes after the track kick-off (steps 1–3).

### Lab 2B · Business request → AI/BI dashboard (40 min, DA / DS): use case C

**Scenario:** the Head of Consumer Lending Risk asks for a monthly portfolio health dashboard ([`business_request.md`](../labs/lab2b_request_to_dashboard/business_request.md)).

| Step | Min | What happens | Genie Code capability | Success check |
|---|---|---|---|---|
| 1 | 5 | Request → spec mapped to metric-view measures, plus open questions | Requirement definition grounded in governed metrics | No new NPL formula |
| 2 | 15 | Dashboard agent builds pages, datasets, charts and filters | Dashboard authoring agent, `ocb-dashboard-standards` skill | All requested visuals present |
| 3 | 5 | Check KPIs against reference values; ask for the query behind the NPL ratio counter | Explain and verify | 8,910.2 tỷ · NPL 3.00% · digital 7.81% |
| 4 | 5 | Three key messages, then beautify | Analysis and layout | Finds the digital NPL rise and the Mekong Delta |
| 5 · flex | 5 | Publish (approval), look at sharing to a group, add the monthly schedule | Access and operations | Published; schedule set |

Core path: 30 of the 37 minutes after the track kick-off (steps 1–4). A Genie Code scheduled task that reviews the dashboard is a stretch goal.

## 6 · Roles and staffing

| Role | Who | Responsibilities |
|---|---|---|
| Lead facilitator | Databricks SA | Opening, Lab 1, wrap-up, Q&A |
| Track facilitator, Lab 2A | Databricks SA or DSA | Coaches the DE & Platform track; owns the production-guardrails answers |
| Track facilitator, Lab 2B | Databricks SA | Coaches the DA / DS track; owns the dashboard and Genie One answers |
| OCB host | Data team manager | Opens with the *why*, picks the show-and-tell volunteers, owns the follow-ups |
| OCB workspace admin | OCB platform team | On call for the first 15 minutes (access, Git, warehouse) |

With one Databricks facilitator, run the tracks one after the other in the same 40 minutes (shared Lab 1 demo, then two written guides) and ask OCB's admin to act as helper.

## 7 · Environment

| Option | When | Notes |
|---|---|---|
| **A · OCB DEV workspace** (recommended) | OCB can grant 25 users access to a sandbox catalog | Real Genie Code configuration and network, so what attendees learn carries over on Monday. Synthetic data only |
| **B · Databricks-provided workspace** | Option A can't be ready in time | Same repo and setup notebooks; accounts are created per attendee |

The full checklist, with owners and how to verify each item, is in [`03_prerequisites_checklist.md`](03_prerequisites_checklist.md).

## 8 · Preparation timeline

| When | What | Owner |
|---|---|---|
| T-14 days | Confirm the date, attendee list with track choice, and environment option. Admin starts the checklist | OCB host + Databricks |
| T-10 | Run `setup/00_setup_workshop` and `01_validate_setup` in the target workspace. Dry-run every lab step and note timings | Databricks |
| T-5 | Send attendees the pre-work: log in, clone the repo, run `labs/00_Start_Here` (5 min), skim the cheat sheet | OCB host |
| T-2 | Re-run validation. Check budgets and free allowance for attendees. Prepare the fallback workspace | Databricks + OCB admin |
| T-0, 45 min before | Warm up the SQL warehouse, run `01_validate_setup`, open the demo tabs, test the room network and screen | Facilitators |

Tip: Genie Code's free monthly allowance resets on the 1st of the month. A date in the first half of a month leaves attendees the most headroom.

## 9 · Success measures

| When | Measure | Target |
|---|---|---|
| During | Attendees who finish the Lab 1 core path | ≥ 80% |
| During | Attendees who finish their track's core path | ≥ 70% |
| End | Survey (from Databricks' Genie Code impact guidance): satisfaction, perceived productivity gain, expected time saved | ≥ 4 / 5 |
| +2 weeks | Follow-ups started: `AGENTS.md` and one workspace skill in OCB DEV; workspace instructions and budgets agreed; one real OCB pipeline and one real report rebuilt with Genie Code | 3 of 4 |
| +4 weeks | Genie Code adoption baseline from system tables (Genie Code events dashboard) | Live |

## 10 · Risks and mitigations

| Risk | Mitigation |
|---|---|
| Access or settings not ready on the day | Pre-work at T-5; admin on call; checklist with verification steps; fallback workspace (option B) |
| Agent answers vary between attendees | Guides describe *what good looks like*, not exact text; facilitators coach *"verify against the expected result"* |
| An agent step is slow, or loops | Core paths sized at about 75–80% of the time, with a flex step at the end of each lab; "stop, add detail, continue" coaching; solution notebooks for anyone who falls behind |
| A budget threshold blocks an attendee | Check per-user budgets at T-2; keep the model on **Auto**; avoid the end of the month |
| GitHub is not reachable from OCB's network | Import the repo as a zip, mirror it to OCB's GitLab, or deploy it to a shared folder with the bundle (`databricks bundle deploy -t shared`) |
| A Vietnamese prompt gives a less precise answer | Every prompt also exists in English; keep identifiers exactly as in Unity Catalog |
| An agent touches something it shouldn't | **Ask first** in Lab 2A; personal schemas; `lab_data` is read-only for attendees by Unity Catalog grants |
| Schedules created in the labs keep running afterwards | The Lab 2A job is created paused. Dashboard schedules and Genie Code scheduled tasks (stretch goals) are deleted at the end of the session (facilitator guide, *After the session*) |

## 11 · After the workshop: proposed follow-ups

1. **Platform mapping clinic** (60–90 min, OCB use case #5): OCB's ingestion, transformation, jobs, infra and dashboard repos in Git folders; a parent-level `AGENTS.md` as the platform map; lineage system tables for *"which job writes which table"*; impact analysis on a real change.
2. **Production guardrails working session** with the platform and security teams: workspace instructions, approval-mode policy, DEV → PILOT → PROD with bundles and service principals, branch protection, Genie Code traces.
3. **Two-week pilot with measurement:** one real pipeline (DE) and one real report (DA) rebuilt with Genie Code, measured with the Genie Code events dashboard and the survey.
4. **Genie One for business users** on top of the governed metric views and dashboards the pilot produces.

## Appendix · Materials in this repository

| Path | For | What |
|---|---|---|
| `README.md` | Everyone | Overview and quick start |
| `AGENTS.md` | Genie Code | Team conventions, read automatically |
| `labs/00_Start_Here` | Attendees | Environment check and settings |
| `labs/lab1_context_aware_coding/` | Attendees | Notebook and guide for Lab 1 |
| `labs/lab2a_debug_optimize_schedule/` | Attendees | Legacy notebook and guide for Lab 2A |
| `labs/lab2b_request_to_dashboard/` | Attendees | Business request and guide for Lab 2B |
| `genie_code/` | Attendees, admins | Skills, workspace-instructions starter, cheat sheet |
| `setup/` | Facilitators | Data generation, validation, teardown |
| `solutions/` | Facilitators | Reference solutions for Labs 1 and 2A |
| `docs/02_facilitator_guide.md` | Facilitators | Minute-by-minute run of show and coaching notes |
| `docs/03_prerequisites_checklist.md` | OCB admin | What to enable, with owners and checks |
| `docs/04_advisory_answers.md` | OCB leads | Answers to the open questions in OCB's use case list |
| `docs/05_answer_key.md` | Facilitators | Expected results and reference numbers |
| `slides/opening_and_wrapup.md` | Facilitators | Slide-by-slide content for the opening and the wrap-up |
| `databricks.yml` | Facilitators | Bundle to deploy and run the setup and a smoke test |
