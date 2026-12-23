# First run

Ask one thing at a time, and skip what you can work out. The user should see their own board within ten minutes. Everything else can wait.

## 1. Create the ledger
- Say what this is in one sentence: the company manages people and projects, the user only says yes or no, and the ledger exists only on this computer.
- Everything the company keeps goes into one folder, `CrabProjects`, in the user's home folder by default. Ask once whether to keep it there; for another place add `--at <that folder>`. Avoid folders that sync to the cloud.
- Ask what to call them: `co.py init --lang en --name "Name"`. If they would rather not say, leave out `--name`. Then run `co.py manual` once; it holds the everyday rules.
- To see what it looks like first: run `python3 <skill folder>/scripts/app.py --sample --lang en` in the background and open the address it prints, a made-up company.

## 2. Register existing projects
1. Ask which folders the projects live in. `co.py find <folder>` lists what is there and when it was last touched. It looks only at folder names and dates, not at contents.
2. Sort them by name and give the user a draft: which departments to create, where each project goes and its state (`idea`, `active`, `live`, `paused`, `done`). Write "not sure" where you are not sure and let the user correct it.
3. Write it into the ledger once the user agrees:
   - Departments: `co.py hire --as partner --id game --name Games --level dept --kind role --brief "what it covers"`. The IDs `game`, `software`, `research`, `media`, `life` and `tools` come with icons; other IDs use the first letter of the name.
   - Projects: `co.py project add --as game --id cat --name Name --goal "the goal in one sentence" --dir ~/projects/cat --state active`. For anything about money, résumés, school, health or family add `--private`, so its content never goes to outside AI. If you forget, add it later with `project set`.
   - Projects that already have a folder **stay where they are**; point `--dir` at it. For a new project without a folder use `--here`, and it is created in `CrabProjects/projects/<id>/work/`.
4. A registered project keeps going by itself. Ask which ones should not for now: `project set <project> --as <department> --auto off --quote "their words"`. One or two departments and three to five projects are enough to start. No need to register everything at once.
5. `co.py skill find` shows the skills installed on this computer. If one clearly fits a department, ask whether to attach it (`skills.md`).
6. If these projects already have chats, ask whether to bring them in: active ones carry on, projects already split into teams move in as they are, and old ones become advisors until their handover is written and checked, then the user is asked to delete them ("Taking in the user's existing chats" in `chats.md`).

## 3. Look at the board
`co.py sync`, then `co.py app`. Tell the user: picks are only collected until they click "Submit". Light and dark, language, the stop line and auto-run are in Settings.

It is ready to use now. Bring up the rest **only when the user asks or after a few days of use**. For each one, say what it changes and wait for an OK.

## Scheduled shifts (off by default)
Projects already keep going by themselves: round after round while the lead's chat is open, then listening to the board. This layer also wakes the company on a schedule when no chat is running.
1. Agree on the stop line first: what share of the weekly quota the company may use. The default is 80; the rest stays with the user.
2. Create a local scheduled task that runs every 2 hours, with the user's projects folder as its working directory and this prompt:
   > First run `python3 ~/.claude/skills/crab-company/scripts/co.py context`. If it says "Auto-run: off", stop at once and do nothing. Only if it is on, invoke the crab-company skill, do one shift as described under "A shift" in `references/en/autopilot.md`, and stop. If a command exits with code 5, stop and do not look for other work. Never publish, pay, sign in, fill in personal details or delete permanently; put those on the board.
3. Ask the user to open that task's settings and choose a permission mode, or it will stall on a prompt when nobody is around.
4. Ask which projects should not run by themselves for now and have "Auto-run" turned off on their pages. Then the user turns on auto-run in Settings.
5. Look at the records after each of the first three shifts. If quota, reviews and to-dos all look right, there is no need to keep checking.

Scheduled tasks run only while the AI's desktop app is open and the computer is awake. In the path above, use the folder you read this skill from.

## Making the guard cover every chat
For ChatGPT and Gemini, see "The guard" in `hosts.md`. In Claude, by default the guard works only in chats that loaded this skill. It blocks payments, ID numbers and direct edits to the ledger. To cover every chat, **add one entry** to `hooks.PreToolUse` in `~/.claude/settings.json` and leave the existing ones alone:
```json
{"matcher": "Edit|Write|MultiEdit|NotebookEdit|Bash|mcp__Claude_Browser__.*|mcp__claude-in-chrome__.*|mcp__computer-use__.*|mcp__Claude_Code_iOS_Simulator__.*",
 "hooks": [{"type": "command", "timeout": 10, "command": "g=~/.claude/skills/crab-company/scripts/guard.py; [ ! -f $g ] || python3 $g"}]}
```
- It adds about 40 milliseconds to each action. To turn it off, delete the entry.
- The command first checks that the script exists. Keep that check: when python cannot find a file it also exits with 2, which means "block", and every chat would be stuck.

## Outsourcing, the intel desk, switching AI
Hiring another AI: `workers.md`. Running the company in ChatGPT, Gemini or another AI, or handing it a whole department or project: install it there (`./install.sh`); the ledger stays the same, see `hosts.md`. Picking up leads from mail and Slack: `duet.md`. None of these is required.

## New computer, backup, moving, stopping
- Everything is in `CrabProjects`: `company/` holds the ledger, the board and the company's memory, `projects/<id>/` holds each project's description, memory and handovers. The location is stored in `~/.config/crab-company/home`.
- Backup: copy the whole folder. Projects kept elsewhere are not in it and need their own backup. It contains the user's projects and to-dos, so never commit it to a public repository.
- Moving or a new computer: move the whole folder first, then `co.py init --at <the folder that contains it>`. Old locations written in the ledger are updated too.
- Earlier versions used `~/.crab-company`, which keeps working as it is. To move it, run `co.py init --at ~`: it is copied and the old one stays. To copy in a ledger from elsewhere, use `--from <ledger folder>`; this only works where there is no ledger yet.
- The board app is in `CrabProjects` too. Drag it to the Dock if you use it often.
- To stop using it: delete the link `~/.claude/skills/crab-company`, the board app, and the hook and scheduled task added above. Whether to delete `CrabProjects` is up to the user.
