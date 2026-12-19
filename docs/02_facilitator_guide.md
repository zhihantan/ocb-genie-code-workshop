# Facilitator guide: run of show

For the Databricks facilitators. Read it together with the [plan](01_workshop_plan.md) and the [answer key](05_answer_key.md).
Slide numbers follow the 22-slide workshop deck. The talk content is also in [`slides/opening_and_wrapup.md`](../slides/opening_and_wrapup.md), which maps its slides to the deck.

## Before the room opens (T-45 min)

- [ ] Run `setup/01_validate_setup` in the workshop workspace: every check ✅.
- [ ] Warm up the SQL warehouse used for dashboards (run any query).
- [ ] Open these tabs on the presenter laptop: workspace home with full-page Genie Code · `labs/00_Start_Here` · `Lab1_Ascore_Features` · `AGENTS.md` · an empty dashboard · `docs/04_advisory_answers.md`.
- [ ] In the presenter's Genie Code: model on **Auto**, approval on **Auto-approve**, skills folder registered, **no old chats open**.
- [ ] Test the projector at 125% browser zoom; check the room Wi-Fi reaches the workspace.
- [ ] On the whiteboard: Wi-Fi details, workspace URL, repo URL, and the track choice (*Lab 2A: DE & Platform · Lab 2B: DA / DS*).

## Run of show

| Clock | Min | Block | Slides | Lead | Say / do | Watch for |
|---|---|---|---|---|---|---|
| 0:00 | 3 | Welcome | 1–2 | OCB host, then lead | OCB host: why the data team is here (2 min). Lead: agenda, two labs per person, tracks after the break | Late arrivals: send them straight to Start Here |
| 0:03 | 4 | How Genie Code works today | 3–8 | Lead | Today's three use cases; one agent across notebooks, SQL, pipelines, dashboards and jobs; context = Unity Catalog + your code + `@` + `AGENTS.md` / skills / memory; you stay in control (permissions, Auto-approve vs Ask first, diffs); banks already doing this; house rules | Keep it to 4 minutes; the labs teach the rest |
| 0:07 | 3 | **Live demo** (script below) | 9 | Lead | Full-page Genie Code: one question on the data, then a peek at `AGENTS.md` | Don't run anything slow live |
| 0:10 | 5 | Start Here | 10 | All | *"Run all, then do the 4 settings at the bottom."* Floaters walk the room | Anyone with ❌ → OCB admin, now |
| 0:15 | 2 | Lab 1 intro | 11 | Lead | Scenario: A-score features. *"Prompts are in the guide, in English and Vietnamese. Check every result against **What good looks like**."* | |
| 0:17 | 33 | **Lab 1** | 11 | All | Floaters coach; lead calls time checks at 0:23 (step 2), 0:36 (step 4) and 0:43 (step 5, the flex step). At 0:46, show step 5 from the front for anyone still on step 4 | See the coaching notes below |
| 0:50 | 10 | Break / catch-up | 12 | | Remind: after the break, open the guide for your track | Behind on Lab 1? Use the break to finish step 4, skip step 5 |
| 1:00 | 3 | Track kick-off | 13 | Track leads | 2A: switch to **Ask first** now. 2B: read `business_request.md` first | Wrong track? Fine, they can switch |
| 1:03 | 37 | **Lab 2A / 2B** | 14 (2A) · 15 (2B) | Tracks | Time checks. 2A: 1:10 step 2 · 1:20 step 3 · 1:30 step 4 (flex). 2B: 1:08 step 2 · 1:23 step 3 · 1:33 step 5 (flex). At 1:30, pick the show-and-tell volunteers (one per track) | Stuck agents: *stop, add detail, continue* |
| 1:40 | 8 | Show and tell | 16 | Volunteers | 4 minutes each: 2A shows the reconciliation ✅ and the before/after runtime; 2B shows the dashboard and its three messages | Volunteer drives, facilitator narrates |
| 1:48 | 10 | Production guardrails, cost, Q&A | 17–21 | Lead | Answers to OCB's questions: cost, automation, Genie One at scale, safety, repos. Park deep dives for the follow-up sessions | Use `04_advisory_answers.md` for precise wording |
| 1:58 | 2 | Next steps and survey | 22 | OCB host | The three follow-ups; survey QR code | |

**If you run late:** cut the flex steps: Lab 1 step 5 (show it from the front in 2 minutes) and Lab 2A step 4 / Lab 2B step 5 (demo them during the wrap-up). **Never cut the wrap-up**: it answers OCB's questions.

## Live demo script (3 minutes)

1. Workspace home → prompt box → **✨ Code** → type:
   `Which tables in ocb_genie_code_lab.lab_data would I use to analyse unsecured loan performance by branch? Answer in 5 bullet points, don't write code.`
   Point out: real table names, it read the comments, it took seconds, nothing left the workspace.
2. Open `AGENTS.md`: *"This is how the team tells Genie Code its rules: naming, the SCD2 join, PII. It lives in Git, and it is reviewed like code. You'll see it in action in Lab 1."*
3. Settings → **Actions**: *"Auto-approve is the default: an AI judge lets safe steps run and blocks anything beyond your request. In Lab 2A you'll switch to **Ask first** and approve every step. Either way, Genie Code can only do what your own permissions allow."*

## Coaching notes

### Lab 1

| Step | Typical issue | What to say |
|---|---|---|
| 1 | Genie Code writes a long notebook cell instead of answering | *"Add: 'Answer in one table, don't write a cell'."* |
| 2 | Row count below 222,241 | *"Ask it why. Look for an inner join or a filter in `WHERE`."* |
| 2 | Uses `<=` on `application_date` | *"Is the application day itself allowed? Check `AGENTS.md`: strictly before."* |
| 2 | Slow (more than 1 minute) | Normal on a busy warehouse: 222k applications × 12 months of transactions. Let it run |
| 4 | 124,943 rows | **Best teaching moment.** *"The Oracle `(+)` was an outer join. Where did the date conditions go?"* |
| 5 | Does not mention `AGENTS.md` | Was the notebook opened from the repo folder? Start a new chat, then ask again |

### Lab 2A (approval mode: Ask first)

| Step | Typical issue | What to say |
|---|---|---|
| 1 | Accepts `try_cast(dpd AS INT)` | *"What happens next month if DLP sends 'n/a' or '-'? Do you want NULLs in a risk report?"* Explicit rule only |
| 1 | Approves without reading | *"Open the query it wants to run. Would you run it yourself?"* That is the point of Ask first |
| 2 | Genie Code jumps straight to editing | *"Stop. Ask for evidence first: row counts at each step."* |
| 2 | Uses `is_current` | Fine for this month. Ask: *"And if we re-run September?"* (as-of join) |
| 3 | The skill is not used | Skills folder not registered (Start Here, setting 3), or the chat is older than the registration → new chat |
| 3 | Optimized output differs | Usually the bucket boundaries or the disbursed flag. Ask Genie Code to diff the two versions with `EXCEPT ALL` |
| 4 | Genie Code offers UI steps instead of creating the job | The attendee creates the job in the Jobs UI with the settings Genie Code lists, then asks it to check the job against the prompt (see the guide) |
| 4 | Someone ran the job: *"No Finance control totals for <month> yet"* | Expected. An empty `snapshot_month` means the previous calendar month, and the synthetic data ends with November 2026. The guard stops a run before Finance has closed the month |

### Lab 2B

| Step | Typical issue | What to say |
|---|---|---|
| 1 | `@business_request.md` not found | Paste the text of the request instead |
| 2 | Agent stops | The browser tab was switched. Keep the tab in front; ask it to continue |
| 2 | It builds on `gold_loan_portfolio_monthly` instead of the metric view | *"Use @mv_loan_portfolio."* Explain: one definition for every tool |
| 3 | NPL ratio off by a little | It averaged ratios instead of using `MEASURE(npl_ratio)`. Ask for the query behind the counter |
| 5 | Publish dialog: which credentials? | Embedded for a fixed, approved audience; viewer credentials for *"managers see only their region"* (row filters apply) |

## Questions you will get (short answers; details in `04_advisory_answers.md`)

| Question | Short answer |
|---|---|
| *Does our data leave Databricks?* | Genie Code runs in your workspace under your permissions. Prompts and the needed context go to model endpoints run by Databricks, or by model partners under zero-data-retention terms; your data isn't used to train models offered to third parties; Geo residency controls apply |
| *How much will this cost?* | A free monthly allowance per user, then pay-as-you-go. Budgets per user and group with alerts. Habits matter: one chat per task, `@` references, skills |
| *Can it break production?* | Not beyond the user's permissions. Agents work in DEV; production changes go through Git, review and CI/CD as a service principal; Ask first near shared assets |
| *Can it read all our repos?* | It works from what you open, reference and retrieve, plus `AGENTS.md` on the path. Organize repos under a parent with a platform map. A clinic on your repos is a proposed follow-up |
| *Vietnamese?* | Prompts in Vietnamese work; keep identifiers exact; the answer language can be set in instructions |
| *Genie Code vs Genie One?* | Genie Code is for people who build (data teams); Genie One is the front door for business users. Same governed context |

## After the session

- [ ] Before people leave: ask them to delete any **Genie Code scheduled tasks** (full-page Genie Code → Schedules) and **dashboard schedules** they created. Both keep running monthly, and scheduled tasks use the attendee's Genie allowance. The Lab 2A jobs are paused and cost nothing.
- [ ] Collect the survey; share the deck and this repo link with the OCB host.
- [ ] Record the completion rates per lab (rough show of hands is fine).
- [ ] Send the follow-up proposal: platform mapping clinic, production guardrails session, two-week pilot.
- [ ] Optionally run `setup/99_teardown` (after attendees have had a week to revisit their work).
