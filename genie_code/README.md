# Genie Code customizations used in the workshop

Genie Code gets better when it knows the team's rules. The workshop uses all four ways to give it that context.
Each is a plain Markdown file that you can review in a merge request like any other code.

| Mechanism | File in this repo | Scope | Who sets it up | Used in |
|---|---|---|---|---|
| **Project instructions** | [`/AGENTS.md`](../AGENTS.md) | Every notebook and file in this folder tree. Genie Code walks up the folders and reads any `AGENTS.md` / `CLAUDE.md` it finds | The repo's team, with no admin rights | All labs |
| **Skills** | [`skills/ocb-reconciliation`](skills/ocb-reconciliation/SKILL.md), [`skills/ocb-dashboard-standards`](skills/ocb-dashboard-standards/SKILL.md) | Loaded only when relevant, or when you `@`-mention them | Each attendee registers the folder (below); admins can publish workspace-wide | Labs 2A and 2B |
| **Workspace instructions** | [`workspace_instructions_example.md`](workspace_instructions_example.md), a starter for OCB admins | Everyone in the workspace, every response | Workspace admins: `/Workspace/.assistant_workspace_instructions.md` | Wrap-up (production guardrails) |
| **User instructions and memory** | none: personal | Just you | You: Genie Code settings → User instructions (`.assistant_instructions.md`), or *"Remember that …"* | Optional |

## Register the workshop skills (attendees, 1 minute)

1. Open Genie Code → ⋮ **More** → 📚 **Customizations** → **Skills**.
2. **New** → **Add from workspace folder** (admins: under **Just for me**).
3. Select the **parent** folder `<your copy of the repo>/genie_code/skills`, not one of the skill folders inside it.
4. `ocb-reconciliation` and `ocb-dashboard-standards` now appear in your skills list. Start a **new chat** to use them.

To check, ask Genie Code: *"Which skills can you use in this chat?"*

## Promote a skill to the whole workspace (admins, after the workshop)

Copy the skill folder to `/Workspace/.assistant/skills/<skill-name>/`, or use **Customizations → Skills → New → For everyone in this workspace → Upload from computer**.
Keep the source in Git and review changes like code. When a skill is edited, attendees start a new chat to pick up the change.

## Writing good skills and instructions

- **Instructions** (`AGENTS.md`, workspace and user instructions): short, always-on rules. Workspace and user instruction files are capped at 20,000 characters. All instructions load with **every** message, so keep them lean.
- **Skills**: task-specific procedures with steps, examples and optional scripts, loaded only when the request matches the `description`. Write the description as *"Use when …"* with the words people actually type.
- Start from a real task the team does often. Test it on two or three real prompts, then tighten the wording where Genie Code went wrong.
- A skill that runs a script turns a long, multi-turn task into one short turn, which makes it **faster and cheaper** for everyone who uses it.
