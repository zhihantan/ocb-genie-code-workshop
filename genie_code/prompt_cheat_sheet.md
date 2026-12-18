# Genie Code cheat sheet (OCB workshop)

## Open and steer

| Do this | How |
|---|---|
| Open Genie Code | ✨ icon, top right of any page. Full page: home page → **✨ Code**, or **Maximize** in the panel |
| Inline in a cell | `Cmd + I` (Mac) / `Ctrl + I` (Windows), then **Enter** (not Shift+Enter) |
| Point to context | `@table`, `@notebook`, `@file`, `@cell`, `@skill-name` |
| New task → new chat | ➕ **New chat**. Long chats get slower and cost more |
| Approve each step yourself | ⋮ → ⚙ **Settings** → **Actions** → **Ask first** (default is **Auto-approve**) |
| Stop it | Red ■ button. Then add the missing detail and continue |
| Side question without derailing | `/btw <question>` |

## Slash commands

| Command | Use it for |
|---|---|
| `/findTables <topic>` | Find tables by meaning, from Unity Catalog metadata |
| `/findQueries <topic>` | Find existing queries on a topic |
| `/explain` | Explain the selected cell (add *"line by line"* or *"in 3 sentences"*) |
| `/fix` | Propose a fix for an error, shown as a diff |
| `/optimize` | Performance suggestions for SQL / PySpark |
| `/doc` | Add comments to the code, shown as a diff |
| `/prettify` | Format SQL |
| **Diagnose Error** button | Appears in the cell results when a cell fails; analyzes the error, including environment errors, and proposes a fix |

## Prompt patterns that work

| Pattern | Example |
|---|---|
| Goal + data + rule + output | *"Create `ft_ascore_casa` in my schema, one row per application since 2025-01-01, features over 1/3/6/12 months strictly before `application_date`. Run it and show the row count."* |
| Evidence before change | *"Before you change anything, show me with a query which rows cause this."* |
| Verification target | *"The result must match `ctl_portfolio_totals` for 2026-11. Prove it."* |
| Explain, don't run | *"Just explain this to me, don't run any code."* |
| Constrain the scope | *"Only edit section 5 of this notebook."* |
| Use the team's way | *"Follow @ocb-dashboard-standards."* · *"Use @ocb-reconciliation to validate."* |
| Remember for next time | *"Remember that our feature names follow f_<source>_<measure>_<agg>_<window>."* |

## Prompting in Vietnamese

Genie Code understands Vietnamese prompts. Keep table, column and code names **exactly** as in Unity Catalog.
If an answer in Vietnamese is less precise than you want, re-ask in English or add *"trả lời bằng tiếng Việt"* to control the reply language.

## Keep it fast and cost-efficient

- One chat per task; `@`-reference what you mean instead of *"find it"*; give the expected result up front.
- Keep the model on **Auto**. Use **Cost optimized** for small edits. Requests that pin a specific model are not covered by the free monthly allowance.
- Autocomplete and Quick Fix do not draw on the paid allowance.
