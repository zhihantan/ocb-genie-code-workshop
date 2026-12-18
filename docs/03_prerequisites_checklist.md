# Prerequisites checklist

Complete by **T-5 days**. Each item has an owner and a way to verify it. Items marked ★ block the workshop.

## 1 · Workspace and Genie Code (OCB account and workspace admins)

| ★ | Item | How to verify |
|---|---|---|
| ★ | Genie Code available in the workshop workspace, with its agentic features | Open ✨ Genie Code, ask *"Run SELECT 1"*: it runs the query in the chat |
| ★ | **Partner-powered AI features** enabled for the account and the workspace. Required for the dashboard authoring agent in Lab 2B; with it off, Genie Code falls back to a Databricks-hosted model, which needs cross-Geo processing in OCB's region (next line) | Account console → Settings → Feature enablement; workspace admin settings |
| ★ | Data-residency setting confirmed. For workspaces outside the Americas and Europe, some Genie Code models and features need **cross-Geo processing** (the account setting *Enforce data processing within workspace Geography for Designated Services* turned off). Confirm against OCB policy | Account console → Settings; then the Genie Code check above |
| ★ | **Serverless compute** for notebooks and jobs | Attach a notebook to *Serverless* |
| ★ | A **serverless SQL warehouse** for dashboards, with `CAN USE` for attendees | SQL Warehouses → Permissions |
|   | Genie budgets allow about 2 hours of agentic work per attendee on the day (or no blocking budget applies) | Account console → Usage → Budgets (resource type Unity Gateway, tag `databricks-product: genie`) |
|   | (Optional) Genie One enabled for attendees, for the Lab 2B stretch goal | Workspace home shows Genie One |
|   | (Optional) Previews: none are required. Genie ZeroOps (Beta) is only mentioned in the wrap-up | |

## 2 · Unity Catalog (OCB metastore or workspace admin)

| ★ | Item | How to verify |
|---|---|---|
| ★ | A catalog for the workshop: `ocb_genie_code_lab` (setup can create it), or an existing sandbox catalog passed as the `catalog` widget | `SHOW CATALOGS` |
| ★ | A group of attendees, for example `ocb-genie-code-workshop` | Workspace admin → Groups |
| ★ | Grants run by setup (or manually): `USE CATALOG` + `CREATE SCHEMA` on the catalog, `USE SCHEMA` + `SELECT` on `lab_data`, to the attendee group | `SHOW GRANTS ON SCHEMA ocb_genie_code_lab.lab_data` |
|   | Attendees have **no write access** to `lab_data` (it stays the shared, read-only source) | Same |

> If OCB uses a catalog name other than `ocb_genie_code_lab`, also update the catalog name in `AGENTS.md`, `genie_code/skills/*/SKILL.md`, the metric view source in `setup/00_setup_workshop.py`, and the widget defaults in the notebooks.

## 3 · Getting the repo into the workspace (OCB platform team)

Pick **one** route:

| Route | Steps | Needs |
|---|---|---|
| **A · Git folder per attendee** (recommended) | Each attendee: Workspace → Create → **Git folder** → URL of this repo → their home folder | Outbound HTTPS to github.com from the workspace; Git folders enabled |
| **B · Mirror to OCB GitLab** | Platform team mirrors the repo; attendees create Git folders from the GitLab URL | A GitLab credential per attendee, or a public internal project |
| **C · Shared folder** | A facilitator runs `databricks bundle deploy -t shared`, which syncs to `/Workspace/Shared/ocb-genie-code-workshop`; attendees **clone** the `files` folder into their home folder | CLI access for one facilitator |

`AGENTS.md` must sit at the **root of each attendee's copy**, above the `labs` folder. All three routes preserve this.

## 4 · Data setup (Databricks facilitator, T-10, then re-validate at T-2 and T-0)

| ★ | Item | How to verify |
|---|---|---|
| ★ | Run `setup/00_setup_workshop` (about 4 min on serverless), with widgets `catalog` and `participant_group` | Ends with *Setup finished* |
| ★ | Run `setup/01_validate_setup` | Every line ✅; the reference numbers match `docs/05_answer_key.md` |
| ★ | Dry run: `labs/00_Start_Here`, then both solution notebooks with `target_schema = facilitator_smoke` | All succeed; or use the bundle job `workshop_smoke_test` |
|   | Facilitators register the skills folder and try one prompt from each lab | Genie Code answers as in the answer key |

## 5 · Attendee pre-work (OCB host sends at T-5; 10 minutes)

- [ ] Log in to the workshop workspace with your OCB account.
- [ ] Create your copy of the repo (route A, B or C above).
- [ ] Open `labs/00_Start_Here`, click **Run all**, and check the three ✅ lines.
- [ ] Do the four Genie Code settings at the bottom of Start Here.
- [ ] Skim `genie_code/prompt_cheat_sheet.md` (2 minutes).
- [ ] Choose your track: **Lab 2A** (data engineering, jobs, pipelines) or **Lab 2B** (dashboards, reporting).

## 6 · Room and logistics (OCB host)

- [ ] A room for up to 25 people, with a projector or large screen and power for every laptop.
- [ ] Guest or corporate Wi-Fi that reaches the workspace URL (test it at T-2 with an attendee laptop).
- [ ] A dial-in link for remote attendees, plus a chat channel watched by one facilitator.
- [ ] Calendar invite with the pre-work, the date and room, and the track choice.
- [ ] Survey link or QR code for the end of the session.
