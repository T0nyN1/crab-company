<p align="center"><img src="docs/images/en/banner.svg" alt="CRAB COMPANY: an outsourcing company for one person. You decide, it delivers." width="100%"></p>

<p align="center">
  <b>English</b> · <a href="README.zh-CN.md">简体中文</a>
  &nbsp;|&nbsp;
  <a href="#installation">Installation</a> · <a href="#features">Features</a> · <a href="#bring-your-own-skills">Skills</a> · <a href="#safety-boundaries">Safety</a> · <a href="#architecture">Architecture</a>
</p>

<p align="center">
  <a href="https://github.com/T0nyN1/crab-company/actions/workflows/test.yml"><img src="https://github.com/T0nyN1/crab-company/actions/workflows/test.yml/badge.svg" alt="Tests"></a>
  <img src="https://img.shields.io/badge/Claude_Code-skill-d97757" alt="Claude Code skill">
  <img src="https://img.shields.io/badge/python-3.9%2B-3776ab" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/dependencies-0-0f8a5f" alt="No third-party dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-4a1fd6" alt="MIT license"></a>
</p>

<h1 align="center">Outsource all your projects to one AI company</h1>

<p align="center">
The game in progress, the half-written script, the weekly video, next month's move.<br>
Crab Company takes them on side by side: feasibility, planning, staffing, execution, review and follow-up.<br>
<b>You are the client. You set the requirements, make the decisions and accept the results.</b>
</p>

<p align="center"><img src="docs/images/en/demo.webp" alt="Board demo: answering two to-dos and submitting them, then viewing progress, people, skills and dark mode" width="92%"></p>

|  | Step | Example |
|---|---|---|
| **01** | Describe what you want | "I want a small endless runner, three minutes a game" |
| **02** | Approve the project | The company checks what already exists, which resources are missing and who can judge the result, then asks for your decision |
| **03** | Accept the result | A lead splits the work, assigns it and has it reviewed. Only decisions that need you appear on the board |

## Who it is for

- ✅ You run several unrelated projects and find it hard to track where each one stands
- ✅ You have many Claude Code chats open and carry information between them yourself
- ✅ Your weekly quota is often left over or runs short, and you want it allocated by priority
- ✅ You want AI to do the work while payments, publishing and personal details stay under your control
- ❌ You have one project and one chat is enough. In that case, Claude Code alone is the better choice

## Installation

Requires [Claude Code](https://claude.com/claude-code) and Python 3.9 or later, on macOS or Linux.

```bash
git clone https://github.com/T0nyN1/crab-company.git
```
```bash
./crab-company/install.sh
```

Then type `/crab-company` in Claude Code. On first use it guides you through registering your existing projects, which then appear on the board.

**Try it without installing.** This command opens a fictional sample company. You can change anything, and the data is removed when you close it:

```bash
python3 crab-company/skill/crab-company/scripts/app.py --sample --lang en --open
```

## Features

<table>
<tr>
<td width="33%" valign="top"><b>🦀 One point of contact</b><br>The partner manages every department and project. You talk to the partner, and it assigns the right lead.</td>
<td width="33%" valign="top"><b>🔍 Feasibility first</b><br>If good solutions exist and there is nothing to add, the project is declined. Stop conditions are fixed before work starts.</td>
<td width="33%" valign="top"><b>👥 Teams that scale</b><br>A lead handles small projects alone. Larger ones get staff or teams, which are dissolved afterwards.</td>
</tr>
<tr>
<td valign="top"><b>🔁 Continuous progress</b><br>Work continues while there is quota and something to do. A project waiting for you does not hold up the others.</td>
<td valign="top"><b>📊 Quota by project</b><br>You set a stop line, such as 80% per week. Below it, quota is shared by project weight. The rest stays with you.</td>
<td valign="top"><b>🧾 Independent review</b><br>A different AI checks every task and records what it checked and found. After three failed reviews by default, it is escalated.</td>
</tr>
<tr>
<td valign="top"><b>🧩 Skills as plugins</b><br>Attach a skill to a department and all its projects follow it. New projects inherit it automatically.</td>
<td valign="top"><b>🤝 Several AI providers</b><br>Tasks can also go to ChatGPT (Codex) and Gemini. Projects marked private are never sent out.</td>
<td valign="top"><b>🌏 English and Chinese</b><br>The board, rules and commands switch together. A new language needs one table and one set of rules.</td>
</tr>
</table>

### One board for every project

See directly which items are waiting for you, which projects have stalled and which have serious problems. Every project has its own progress, people and history.

<p align="center">
  <img src="docs/images/en/projects.webp" alt="Projects page, grouped by whether they need you" width="49%">
  <img src="docs/images/en/people.webp" alt="People page, an expandable organisation tree in dark mode" width="49%">
</p>
<p align="center"><img src="docs/images/en/flow.webp" alt="Project page showing the state of each step" width="92%"></p>

### Bring your own skills

Skills you already have can become the company's working standards. Attach a proof-writing skill to the maths department, and every later project there follows it without further instructions.

- **Three levels**: the whole company, a department or a single project. The setting closest to the project applies, so one project can opt out.
- **Replace or disable at any time.** A replacement takes over the same places. A disabled skill keeps its places for later.
- **Included in every brief.** Claude loads the skill before starting, and ChatGPT reads the file first.
- Manage them on the board, or tell the partner: "The maths department should always use this skill."

<p align="center"><img src="docs/images/en/skills.webp" alt="Skills page: where each skill is attached and how many projects use it" width="92%"></p>

## Usage

| You say | The company |
|---|---|
| "What needs my attention today?" | Lists the most urgent items, each with options |
| "I want to make a…" | Investigates first, then asks whether to go ahead |
| "Open the board" | Opens the board app (macOS) or the browser |
| "Set the stop line to 60%" | Applies it immediately |
| "Games should always use this skill" | Applies it to every current and future Games project |
| "Stop this project" | Stops and archives it. No files are deleted, and it can be restored |

Existing projects stay where they are; you only register the folder. Existing chats can be brought in too: active ones carry on, projects already split into teams move in as they are, and old ones become advisors. Once an old chat has written its handover and it has been checked, you are reminded to delete it and free the space. All follow one title format, "Project · Role", so they are easy to find. If progress is already tracked in another tool, about a dozen lines of Python connect it to the board, as described in [sources.md](skill/crab-company/references/en/sources.md). [Mishu](https://github.com/T0nyN1/Mishu-skill) is supported out of the box.

## Safety boundaries

- **Payments, passwords, verification codes, bank cards and ID numbers are always entered by you.**
- **Personal details need your permission every time**, and each permission expires after one use. "Always fill it in for me" still applies only once.
- **Public actions need confirmation on the spot**: publishing, sending messages, permanent deletion and creating accounts, in the chat that performs them.
- **Auto-run is off by default** and works only when both the main switch and the project's switch are on.
- **Data stays on your computer.** The ledger is in `CrabProjects/company/`, and the board listens on the local address only. When a task is assigned to ChatGPT or Gemini, its content is sent to that provider.

Most of these are rules written for the AI and depend on the AI following them. A guard script adds protection: it blocks the AI from typing bank card and ID numbers into pages and apps, requires a one-time permission for phone numbers and email addresses, and prevents direct edits to the ledger.

> [!IMPORTANT]
> The guard works by matching formats and commands. **It cannot recognise names or addresses, it can be bypassed, and it does not replace a security sandbox.** By default it is active only in chats that use this skill. To cover every chat, add the setting described in [setup.md](skill/crab-company/references/en/setup.md).

## Architecture

<p align="center"><img src="docs/images/en/architecture.svg" alt="Architecture: you talk to the partner, the partner runs departments, each department has project leads and staff, and skills attach to departments. Every record goes through co.py into the ledger and appears on the board" width="100%"></p>

Levels represent responsibilities, not permanently open chats. Departments start when needed, and staff are subagents that end with their task, so idle roles use no quota. Permissions, decision ownership and the number of parallel tasks are computed by `co.py` rather than left to the AI's memory. The project uses only the Python standard library.

```
skill/crab-company/
├── SKILL.md            entry point: reads the ledger, prints the manual in your language
├── references/         rules for each role, one set each in en/ and zh/
└── scripts/
    ├── co.py           the only way to write to the ledger
    ├── board.py        generates the board
    ├── app.py          local board server, listens on 127.0.0.1 only
    ├── guard.py        guard script
    ├── lang.py         language switching
    ├── lang.en.json    English translation table
    ├── sources/        reads progress from other tools, extensible
    └── mac/            macOS board window
```

Your data is kept apart from the code, in one visible folder. It sits in your home folder by default, and you can choose another place on the first run:

```
CrabProjects/
├── company/            Ledger, board, bulletin, company and department memory
└── projects/<id>/      Description and staff, memory and handovers of each project
    └── work/           The project itself, or leave it where it already is
```

To back up, copy the folder. To move it, move the folder and run `co.py init --at <new place>`.

Code comments are in Chinese.

## Known limitations

- Developed and tried on macOS. Linux has only passed the automated tests, and the board opens in the browser there. Windows is not supported.
- Auto-run depends on scheduled tasks in the Claude desktop app, which requires the app to be open and the computer awake. Automatic usage checks also need the desktop app.
- The board app needs macOS and the Xcode command line tools. Otherwise, use the browser.
- Gemini cannot be called from the command line yet. Either allow the AI to control the computer or paste the brief manually.
- The "intel desk" collects leads from mail and Slack through Duet. Its rules are complete, but it has not been verified with a live connection.

## Development

Run all 90 tests, which takes a few seconds:

```bash
python3 tests/run.py
```

Open the board on a temporary copy of your ledger, without affecting real data:

```bash
python3 skill/crab-company/scripts/app.py --demo
```

To add a language, copy `lang.en.json`, replace the translations, and translate the rules in `references/en/`.

## License

[MIT](LICENSE) © 2026 Yi Ni
