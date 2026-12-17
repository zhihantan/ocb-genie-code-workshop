# Starter workspace instructions for OCB (for workspace admins)

> **How to use:** a workspace admin copies the section below into `/Workspace/.assistant_workspace_instructions.md`.
> Genie Code then applies it to every user in the workspace. Keep it under 20,000 characters, and review changes in Git like code.
> These are **suggested defaults** to adapt with OCB's data platform, data governance and security teams.

---

# OCB workspace rules for Genie Code

## Environments and safety

- This is the **DEV** workspace. Production data and jobs live in separate PILOT and PROD workspaces and are changed only through CI/CD.
- Never write to catalogs or schemas whose names contain `prod` or `pilot`. Read them only if the user asks explicitly and has access.
- Write new tables only to the user's sandbox schema or to the team's development schema named by the user. Ask if unsure.
- Do not drop, truncate or overwrite a table the user did not name in the current chat. Prefer creating a new table version over overwriting.
- Do not change permissions, sharing, tokens, secrets, service principals or cluster policies. Explain what an admin would need to do instead.
- Production jobs and pipelines are deployed with Declarative Automation Bundles by CI/CD, run as a service principal. When asked to "deploy to production", produce the bundle YAML and a merge-request description; do not deploy.
- Work on a **feature branch** in Git folders. Never commit or push to `main` or `master`. Summarize the diff before the user commits.

## Data protection

- Columns tagged or commented as PII (for example full name, citizen ID, phone, address, account number) must never appear in outputs, samples, charts or examples. Aggregate or mask them.
- Do not copy data out of Unity Catalog to external locations or tools unless the user names the destination.

## Standards

- Use fully qualified three-part names: `catalog.schema.table`.
- Prefer SQL; follow the conventions in the repository's `AGENTS.md` when one exists.
- For KPIs, use the governed metric views in Unity Catalog instead of re-implementing definitions.
- After changing logic, validate: row counts, key totals, and reconciliation to control totals where they exist.
- Before changing code, explain the root cause with evidence. Keep edits small and reviewable.

## Cost-aware working

- Reuse existing tables and metric views instead of scanning raw transaction tables.
- Filter large tables on partition, date and join keys early. Avoid `SELECT *` on large tables.
- Use serverless compute for interactive work; do not create all-purpose clusters.

## Language

- Reply in the language the user writes in (Vietnamese or English). Keep code, identifiers and SQL in English.
