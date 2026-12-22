# Running the company in another AI

Whoever runs the company is the host. The host's subagents do the work and are called **in-house**; the other AIs are **outsourcing**, hired with `co.py run` (`workers.md`). There is one ledger: open it with ChatGPT today and Claude tomorrow, and it is the same company.

There is also one set of rules, and its tool names are Claude's. If you are not Claude, translate them with this table. "Ask the user" means you have no such tool: say exactly what to click, and never pretend it was done.

| In the rules | ChatGPT (Codex) | Gemini (Antigravity) | Any other AI |
|---|---|---|---|
| subagent, the Agent tool | `spawn_agent` | `invoke_subagent` | use one if you have it; otherwise do the work yourself and review it in a new chat. If a subagent cannot start another one: the lead does the tasks one by one itself, and asks the chat above to call a reviewer with the exact words it gives; that chat only calls people and does not look at the content |
| open this skill | `$crab-company` | `/crab-company` | say "use crab-company" |
| `start_session`, open a chat | `create_thread` in the desktop app; on the command line ask the user, who copies the prompt from the to-do with "Copy prompt" | ask the user, same way | ask the user, same way |
| `SendMessage` to another chat | `send_message_to_thread`; on the command line `codex queue` | ask the user to pass it on | ask the user to pass it on |
| `set_session_title` | ask the user | ask the user | ask the user |
| `list_sessions` | not available; the user gives the ids, register each with `chat past` | same | same |
| `list_events`, `search_session_transcripts` | the file in `~/.codex/sessions/` whose name contains the chat id | not available; the old chat writes its own handover | not available; the old chat writes its own handover |
| `delete_session` | the user deletes it | the user deletes it | the user deletes it |
| `get_usage` | `co.py usage --check`, the script looks it up | `/usage`, or `agy usage` if the command line tool is installed | its own quota page |
| scheduled task | scheduled tasks in the desktop app, on a local folder | `/automation`; it starts paused, so ask the user to turn it on | none: keep auto-run off |

- Chat ids: ChatGPT's are stored as `codex:id`. Drop the `codex:` when you use one. Gemini may not provide an id; then do not bind a role, and carry on from `project.md` and the memory.
- Each AI can only message its own chats. If an old chat belongs to another AI, hand it over there; `chat next` reminds you.
- Quotas are counted separately under one stop line. When the host reaches it, only outsourced work goes out; when an outsourced AI reaches it, it gets no more work.

## Allow first
The first time, these will ask for approval or simply fail. Explain why each is needed, change settings only after the user agrees, and never use options that skip approvals.

- **Writing the ledger**: by default ChatGPT can only write in the folder that is open. If `CrabProjects` is elsewhere, `co.py` says it cannot write. Either open the chat in the folder that contains `CrabProjects`, or add this to `~/.codex/config.toml`:
  ```toml
  [sandbox_workspace_write]
  writable_roots = ["/full/path/CrabProjects"]
  ```
- **Network**: looking up quota and hiring another AI need it. Allow it for that one command when asked.
- **Signing in**: the user has to sign in once to each command line tool. If an error says the login expired, put it on the board as something only the user can do.

## The guard
In Claude the guard comes with the skill. Other AIs have no such mechanism, so without it everything depends on you following the rules. **Tell the user this.** Install it once they agree:

ChatGPT, in `~/.codex/hooks.json`. The user then has to review and trust it in `/hooks`; until then it does nothing, and it needs trusting again after an update:
```json
{"hooks": {"PreToolUse": [{"matcher": "Bash|apply_patch|mcp__.*", "hooks": [{"type": "command", "timeout": 10,
  "command": "CO_HOST=codex python3 ~/.agents/skills/crab-company/scripts/guard.py"}]}]}}
```
Gemini, in `~/.gemini/config/hooks.json`:
```json
{"hooks": {"PreToolUse": [{"matcher": "run_command|write_file|edit_file|browser_.*|mcp_.*", "hooks": [{"type": "command", "timeout": 10,
  "command": "CO_HOST=gemini python3 ~/.gemini/config/skills/crab-company/scripts/guard.py"}]}]}}
```
- If the file already has hooks, add this one and leave the others alone.
- In both, a hook that fails lets the action through, and some tools do not go through hooks. It is a guardrail, not a sandbox.

## Private projects
A `--private` project is done only in the AI that marked it. If another AI runs the company, it does not see the tasks, briefs or memory. The project's name and goal are in the ledger, though, and whoever runs the company can see them. If even the name must stay away from an AI, do not open the company with it.

## An AI that is not on this list
Any AI that reads skill folders and can run `python3` on this computer can be the host. `./install.sh agents` installs into the shared `~/.agents/skills`. The script cannot tell which AI it is and says "This AI". Its quota cannot be read, so work goes one task at a time with the user present, and auto-run stays off.
