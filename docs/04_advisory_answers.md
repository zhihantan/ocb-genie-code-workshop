# Answers to OCB's open questions on Genie Code

OCB's use case list asks Databricks for advice on seven points. This page answers them. The wrap-up of the workshop covers the headlines (10 minutes), and the details are here for the platform, data and security leads.

| # | OCB's question | From use case | Section |
|---|---|---|---|
| 1 | How can DBU consumption and compute costs be reduced across the whole process? | #2 Dashboards | [A](#a--cost-what-you-pay-for-and-how-to-keep-it-low) |
| 2 | To what extent can the end-to-end process be automated? | #2 Dashboards | [B](#b--automation-how-far-the-dashboard-process-goes) |
| 3 | How should Genie Code and Genie One be combined and rolled out across many departments? | #2 Dashboards | [C](#c--genie-code-and-genie-one-at-scale) |
| 4 | Best practices to keep agent mode safe in production environments | #4 Agent mode | [D](#d--production-safety-agent-mode-and-code-changes) |
| 5 | Safety controls when Genie Code changes code in production repos (reviews, permissions, branches) | #6 Fix and optimize | [D](#d--production-safety-agent-mode-and-code-changes) |
| 6 | Limits on the number of repos and the codebase size Genie Code can hold in context | #5 Multi-repo tracing | [E](#e--repositories-limits-and-how-to-organize-them) |
| 7 | How to organize repos and Git folders so Genie Code understands the context best | #5 Multi-repo tracing | [E](#e--repositories-limits-and-how-to-organize-them) |

---

## A · Cost: what you pay for, and how to keep it low

There are two separate cost lines. Treat them separately.

### 1. Genie Code usage (the AI part)

- **Pay-as-you-go with a free monthly allowance per user.** Every identified user gets 150 DBUs of free Genie usage each month, one pool shared by Genie Code, Genie One and Genie Agents, reset on the 1st. Usage above it is billed in DBUs based on the underlying model usage. Service principals have no free allowance.
- **Budgets** (account console → Usage → Budgets, resource type *Unity Gateway*, tag `databricks-product: genie`) let OCB set a shared monthly ceiling plus daily or monthly limits per user, with overrides per group, alerts by e-mail or webhook, and optional blocking. Enforcement is near real time, so treat a budget as a guardrail rather than an exact cap.
- **Genie One and Genie Agents usage by users is free during the current promotion** (through 31 January 2027), and it doesn't count toward the free allowance. That is a good window for a business-user pilot.
- **Visibility:** `system.billing.usage` holds the actual spend per user and product; the Genie Code events dashboard shows who uses it for what.

**Levers that cut Genie Code consumption** (each one is also a habit taught in the workshop):

| Lever | Why it works |
|---|---|
| A new chat per task | Each turn re-sends the chat's context, so long "marathon" chats cost more per message |
| `@`-reference tables, notebooks and files | Genie Code reads what you point to instead of exploring broadly |
| Specific prompts with a verification target | Fewer rounds: *"must reconcile with ctl_portfolio_totals"* beats *"check it"* |
| **Skills for repeated work** (for example `ocb-reconciliation`) | A procedure, or a script, turns a multi-turn task into one short turn for everyone who uses it |
| Lean workspace instructions; turn off MCP servers you don't use | Both are loaded with every message |
| Model selector on **Auto**; **Cost optimized** for small edits | Requests that pin a specific model are not covered by the free allowance and are billed at 1.2× that model's list price |
| Autocomplete and Quick Fix | They do not draw on the paid allowance |

Recommended rollout: a 2–4 week **discovery period** with an alert-only budget, then per-persona tiers (beginner, practitioner, power user) set from observed usage. This is the approach in Databricks' [Genie consumption guide](https://docs.databricks.com/aws/en/genie/consumption-guide).

### 2. Compute (warehouses, notebooks, jobs)

| Step of the dashboard process | Lever |
|---|---|
| Data preparation | Build **gold aggregates** (as in the lab) so dashboards never scan raw transactions. Use `/optimize` and the query profile on heavy queries; Lab 2A cuts a job's runtime by about 75% |
| Datasets | Point datasets at **Unity Catalog metric views** on gold tables. One definition, smaller queries, and the same numbers in dashboards, Genie Agents and Genie One |
| Dashboards | One right-sized **serverless SQL warehouse** with a short auto-stop for BI; refresh on the data's cadence (monthly here) rather than more often; published dashboards serve repeat views from cached results |
| Scheduled jobs | **Serverless jobs**, with standard (cost-optimized) performance mode for batch work that has no tight SLA; no all-purpose clusters for schedules |
| Monitoring | `system.billing.usage` and compute system tables per warehouse and job; a monthly review of the top 10 consumers |

---

## B · Automation: how far the dashboard process goes

OCB's six steps, mapped to what Genie Code does today and what deliberately stays with people:

| OCB step | Automated with Genie Code | Stays with people |
|---|---|---|
| 1. Requirement definition | Turns a request (file, text or sketch) into a specification mapped to governed measures, with open questions | Business sign-off on definitions |
| 2. Data preparation | Writes, runs and optimizes SQL and Python; builds gold tables and metric views; validates against control totals | Review the logic and the reconciliation |
| 3. Dataset creation | The dashboard agent creates datasets, preferably on metric views | |
| 4. Dashboard development | Builds pages, charts, filters and text from one prompt; refines and beautifies on request | Final review |
| 5. Access management | Explains and prepares the setup (groups, credentials mode, Unity Catalog row filters) | **Publishing and sharing require human approval by design**: Genie Code asks before it publishes, and Auto-approve blocks permission changes nobody asked for |
| 6. Operations | Dashboard schedules and subscriptions; **Genie Code scheduled tasks** that review a dashboard and notify only on conditions; Genie Code tasks inside Lakeflow Jobs; dashboards versioned and deployed with Declarative Automation Bundles | Ownership and escalation |

**In practice:** steps 1–4 and most of step 6 are agent work with human review. Definitions, access and production promotion stay human decisions, which is what a bank's controls require. Upstream, **Genie ZeroOps** (Beta) monitors the jobs, pipelines and tables that feed the dashboards and proposes fixes.

---

## C · Genie Code and Genie One at scale

```
                 Business users (Risk, Retail, Branches, Finance)
                 ┌──────────────────────────────────────────────┐
  CONSUME        │ Genie One: one place for dashboards, Genie   │  read-only, runs as the user:
                 │ Agents and apps: web, mobile, Slack, Teams   │  UC permissions, row filters, masks
                 └──────────────────────────────────────────────┘
                                   ▲ certified assets
                 ┌──────────────────────────────────────────────┐
  BUILD          │ Genie Code (data teams): pipelines → gold →  │  standards from AGENTS.md,
                 │ metric views → dashboards → Genie Agents     │  workspace skills and instructions
                 └──────────────────────────────────────────────┘
                                   ▲
                 ┌──────────────────────────────────────────────┐
  CONTEXT        │ Unity Catalog + Unity Ontology: comments,    │  curate once, used by every agent
                 │ tags, metric views, lineage, business terms  │
                 └──────────────────────────────────────────────┘
```

**Principles**

1. **One definition per KPI.** Put each KPI (dư nợ, tỷ lệ nợ xấu, giải ngân …) in a Unity Catalog metric view owned by the domain. Genie Code builds on it; dashboards, Genie Agents and Genie One reuse it, so the numbers match everywhere.
2. **Data teams build, business users consume.** Genie Code is for practitioners in the workspace; Genie One is the business front door. Both work from the same governed context.
3. **Domain ownership.** Each domain (unsecured lending, cards, treasury, …) owns its gold tables, metric views and one or more Genie Agents with instructions and verified answers. A central platform team owns the workspace skills, instructions, budgets and the CI/CD template.
4. **Standards as code.** `AGENTS.md` per repo, workspace skills (for example `ocb-dashboard-standards`) and workspace instructions, all reviewed in Git like code. New departments inherit them on day one.
5. **Measure and expand.** Start with one or two domains (for example the unsecured lending use case from the workshop), measure with the Genie Code events dashboard and Genie One usage, then add a domain per quarter.

---

## D · Production safety: agent mode and code changes

**Four principles**

1. **Genie Code acts as the user.** It runs under the user's own identity and Unity Catalog permissions, so it can never do more than the user could do by hand.
2. **Agents work in DEV; PILOT and PROD change only through CI/CD.**
3. **People approve.** Approval modes, merge-request review and branch protection keep a human decision on every change that matters.
4. **Everything is reviewable and auditable.** Diffs, shared chats, audit logs, Genie Code events and traces.

**Controls**

| Layer | Control | How |
|---|---|---|
| Identity and access | Least privilege | Developers have read-only access (or none) to PROD catalogs and write only to DEV and sandbox schemas. Production jobs run as **service principals** |
| Approvals | **Ask first** near shared or production-adjacent resources | Genie Code settings → Actions. **Auto-approve** (an LLM judge that blocks actions beyond the request) is the productivity default for sandboxes. Databricks documents it as a productivity feature, not a security boundary, so permissions remain the real control. Creating or editing clusters and publishing dashboards always ask |
| Workspace rules | Workspace instructions | For example: never write to `prod` or `pilot` schemas, feature branches only, never change permissions. A starter is in `genie_code/workspace_instructions_example.md` |
| Git | Branches and review | Work in Git folders on **feature branches**; Genie Code edits, a person reviews the diff and commits; **branch protection** on `main` in OCB's GitLab (no direct pushes, approvals required). Genie ZeroOps (Beta) pushes a proposed fix only when asked, to a new or named branch, so a pull request is the path to production |
| Deployment | Declarative Automation Bundles via CI/CD | Jobs, pipelines and dashboards defined in YAML, deployed by Jenkins or GitLab CI as a service principal, the same definition promoted DEV → PILOT → PROD. This also removes today's manual per-environment rebuild |
| Validation | Evidence before merge | Reconciliation (the `ocb-reconciliation` skill), tests and data-quality expectations in pipelines as merge-request checks |
| Unattended runs | Least-privilege identities | Genie Code scheduled tasks and Genie Code job tasks always run with auto-approve. A scheduled task runs as the user who created it, so keep production checks in jobs. A Genie Code job task runs as the job's *Run as* identity: use a least-privilege service principal, and grant `CAN MANAGE RUN` only to people you would trust to edit the prompt (a parameter override changes what the agent does) |
| Audit | Full trail | `system.access.audit`, `system.access.assistant_events` (Genie Code events) and Genie Code **traces** (Beta: prompts, code run, assets changed); shared chats for peer review |

**Data handling, stated precisely.** Genie Code runs in OCB's workspace and only sees data the user can access. To answer, it sends the prompt and the relevant context (code, table metadata, sample values, cell outputs) to model endpoints that Databricks operates or that run under **zero-data-retention** terms with model partners. Databricks does not use this data to train models offered to others, and Genie Code respects Geo data-residency controls as a Designated Service. Compared with pasting code into an external chat tool, this keeps the work inside OCB's governed environment.

---

## E · Repositories: limits, and how to organize them

### Limits

- **Genie Code does not load whole repositories into its context.** It works from the asset you have open, the files and notebooks you point to with `@`, what it retrieves for the task, and the `AGENTS.md` files on the folder path. The practical limit is how well the code is organized and documented, not how many repos there are.
- For repositories that are not cloned into the workspace (for example GitLab-only infrastructure repos), connect Genie Code to the Git provider through an **MCP server** under Customizations → Connectors.
- **Git folder limits:** no limit on repository size; a working branch can be up to 1 GB; files over 10 MB can't be viewed in the UI; each Git operation can use up to 2 GB of memory and 4 GB of disk. Databricks recommends fewer than 20,000 workspace assets and files, and recommends against monorepos (use sparse checkout for large repositories).
- **Instructions** load with every message: workspace and user instruction files are capped at 20,000 characters, and `AGENTS.md` files should stay just as lean. **Skills** load only when relevant.
- For repo-wide analysis on a laptop (for example Terraform plus bundles plus CI files across many local clones), **Genie Code CLI** (GA) works over local folders with the same Databricks context.

### Organizing repos so Genie Code understands the platform

1. **One Git folder per repo under a common parent**, for example `/Workspace/Users/<me>/ocb-platform/{ingestion, transformation, jobs, infra, dashboards}`.
2. **A parent-level `AGENTS.md` as the platform map.** Genie Code reads every `AGENTS.md` on the path to the file you open, so one file at the parent describes all repos: what each owns, environments, naming, and where to look for what. Each repo adds its own `AGENTS.md` for local rules.
3. **Infrastructure and jobs as code.** Bundle definitions (`databricks.yml`, `resources/*.yml`) and Terraform in the repos let Genie Code read how jobs, pipelines and warehouses are configured.
4. **Lineage for "which job writes which table".** Unity Catalog lineage (`system.access.table_lineage` and column lineage) gives exact job-to-table edges; ask Genie Code to combine lineage with code reading for impact analysis.
5. **Consistent names across repos** (table prefixes, job names, variables), so a search finds every reference.
6. **Living documentation.** Keep `architecture.md` and diagrams in the repo and ask Genie Code to update them in each merge request.

**Proposed next step:** a 60–90 minute *platform mapping clinic* on OCB's own repos, with OCB's Git access in the DEV workspace.

---

## Settings to confirm during onboarding

| Setting | Why | Owner |
|---|---|---|
| Partner-powered AI features (account and workspace) | Needed for the dashboard authoring agent and the richest agent experience | OCB account admin |
| Cross-Geo processing for Designated Services | For workspaces outside the Americas and Europe, some Genie Code models and features use cross-Geo processing; confirm OCB's setting against its data-residency policy | OCB account admin with security |
| Genie budgets (discovery, then per persona) | Cost guardrails before a broad rollout | OCB account admin |
| Workspace instructions and workspace skills | Shared rules and standards for every user | OCB workspace admin |
| Approval-mode guidance (Ask first near production) | Consistent supervision | Platform lead |
| Genie Code traces (Beta) and the events dashboard | Audit and adoption measurement | OCB admins |
| Genie ZeroOps (Beta), via the Previews page | Background monitoring of jobs, pipelines and tables | Platform lead; production readiness to be confirmed |
| Git provider connectivity (GitLab) and branch protection | Git folders and the pull-request path | Platform team |
