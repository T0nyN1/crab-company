# AIs you can hand work to

If the command line tool is installed you can call it directly. If it means controlling the computer, the user has to agree first. Before the first task goes to a provider, tell the user that project content will be sent to them. If one is not installed: `worker codex off`.

| Who | Good for | How |
|---|---|---|
| Claude subagent | work that needs a lot of project background or changes the main flow | the Agent tool |
| `codex` (ChatGPT) | independent verification, a second check script, step-by-step work, carrying on after Claude hits the stop line | `co.py run codex <task>`. It can only change files if the task has `--path`; otherwise it is read-only |
| `gemini` | research, long documents, watching videos | desktop app only. `co.py run gemini <task>` writes the brief. If the user allows it, open the app with computer-use and paste it in; otherwise ask the user to paste it |

- The script writes the brief: the task, its limits, earlier rejections and the rules. Before sending, it looks for phone numbers, email addresses, ID numbers and keys, and stops if it finds any.
- Attached skills go into the brief: Claude subagents load them with the Skill tool, Codex reads the SKILL.md directly. Gemini cannot read local files, so they are left out.
- `--private` projects never go to outside AI.
- What comes back is a draft and still needs an independent review. The source says who made it.
- Parts a project keeps free of AI, such as art, do not go to outside AI either.
- Codex uses the model from its own settings. If that fails, switch with `config codex_model <name>`; `~/.codex/models_cache.json` lists what the account can use.
- If it fails to start, that does not count as a try. Two failures in a row switch it off and report it. Once fixed: `worker codex on`.
- Codex always runs in sandbox mode. Never use options that skip approvals.

## Adding a new AI
First check whether it has a command line, whether it can be limited to read-only, and whether content is used for training. Add an entry to `workers` and `cmd_run` in `co.py`, try it on a small read-only task, and add it to this table once that works. Ask the user before installing software.

## Duet
It acts as the intel desk: it only sends leads and gets no work. How to connect it and what to do with a lead: `duet.md`.
