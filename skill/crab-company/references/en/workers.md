# In-house and outsourcing

The subagents of the AI that runs a project are **in-house**. The other AIs are **outsourcing**. If ChatGPT runs it, Claude is outsourcing, and the other way round. This page is about single tasks; to hand over a whole project group or department, see `hosts.md`.

Before hiring a provider for the first time, tell the user that project content will be sent to them. One without a command line tool cannot be hired; ask the user before installing it. To leave one out: `worker <name> off`.

| Who | Good for | How |
|---|---|---|
| In-house (`own`, also the default) | work that needs a lot of project background or changes the main flow | send a subagent |
| `claude` | large codebases, changes to the main flow, independent review | `co.py run claude <task>`. It can read and edit files but not run commands |
| `codex` (ChatGPT) | independent review, a second check script, step-by-step work | `co.py run codex <task>`. It can run commands inside a sandbox |
| `gemini` | research, long documents, watching videos | `co.py run gemini <task>`. Without the `agy` command line tool it only writes the brief: if the user allows it, control the computer and paste it into the app; otherwise ask the user to paste it |

- For work that stands alone and has a clear "done when", also name an outside AI: `--worker own --worker codex`. When in-house work reaches the stop line, the outside AI carries on.
- It can only change files if the task has `--path`; otherwise it is read-only.
- Have a different AI review: outsourcing checks in-house work, and in-house checks outsourced work.
- The script writes the brief: the task, its limits, earlier rejections and the rules. Before sending, it looks for phone numbers, email addresses, ID numbers and keys, and stops if it finds any.
- Attached skills go into the brief, and the outside AI reads the SKILL.md directly. If the brief can only be pasted, they are left out, because local files cannot be read.
- `--private` projects are never outsourced, and stay closed if another AI takes over as host.
- What comes back is a draft and still needs an independent review. The source says who made it.
- Parts a project keeps free of AI, such as art, are not outsourced either.
- Each AI uses the model from its own settings. If that fails, switch with `config codex_model <name>`; `claude_model` and `gemini_model` work the same way. `~/.codex/models_cache.json` lists what a ChatGPT account can use.
- If it fails to start, that does not count as a try. Two failures in a row switch it off and report it. Once fixed: `worker codex on`. If the error says the login expired, put it on the board for the user.
- Never use options that skip approvals.

## Adding a new AI
First check whether it has a command line, whether it can be limited to read-only, and whether content is used for training. Add its name, folder and command to `scripts/ai.py`, try it on a small read-only task, and add it to this table and to `hosts.md` once that works. Ask the user before installing software.

## Duet
It acts as the intel desk: it only sends leads and gets no work. How to connect it and what to do with a lead: `duet.md`.
