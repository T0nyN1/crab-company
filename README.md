<p align="center"><img src="docs/images/en/banner.svg" alt="CRAB COMPANY: an outsourcing company for one person. You decide, it delivers." width="100%"></p>

<p align="center">
  <b>English</b> · <a href="README.zh-CN.md">简体中文</a>
  &nbsp;|&nbsp;
  <a href="#installation">Installation</a> · <a href="#supported-ais">Supported AIs</a> · <a href="#features">Features</a> · <a href="#bring-your-own-skills">Skills</a> · <a href="#levels-and-responsibilities">Responsibilities</a> · <a href="#safety-boundaries">Safety</a> · <a href="#architecture">Architecture</a>
</p>

<p align="center">
  <a href="https://github.com/T0nyN1/crab-company/actions/workflows/test.yml"><img src="https://github.com/T0nyN1/crab-company/actions/workflows/test.yml/badge.svg" alt="Tests on Linux"></a>
  <a href="#supported-ais"><img src="https://img.shields.io/badge/works_with-Claude_%7C_ChatGPT_%7C_Gemini_%7C_any_AI-d97757" alt="Works with Claude, ChatGPT, Gemini and other AIs"></a>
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

<p align="center"><b>Any AI can run the company.</b> Open it with the one you already use, and the others become contractors it can hire.</p>

<p align="center"><img src="docs/images/en/demo.webp" alt="Board demo: enlarging and choosing a cover, asking a question on a to-do, submitting the answers, browsing the project cards, viewing progress by version, then people, skills and dark mode" width="92%"></p>

|  | Step | Example |
|---|---|---|
| **01** | Describe what you want | "I want a small endless runner, three minutes a game" |
| **02** | Approve the project | The company checks what already exists, which resources are missing and who can judge the result, then asks for your decision |
| **03** | Accept the result | A lead splits the work, assigns it and has it reviewed. Only decisions that need you appear on the board |

## Who it is for

- ✅ You run several unrelated projects and find it hard to track where each one stands
- ✅ You have many AI chats open and carry information between them yourself
- ✅ You subscribe to more than one AI and want them to work together rather than separately
- ✅ Your weekly quota is often left over or runs short, and you want it allocated by priority
- ✅ You want AI to do the work while payments, publishing and personal details stay under your control
- ❌ You have one project and one chat is enough. In that case, your AI alone is the better choice

## Installation

Requires an AI that can run commands on your computer (see [Supported AIs](#supported-ais)) and Python 3.9 or later, on macOS or Linux.

```bash
git clone https://github.com/T0nyN1/crab-company.git
```
```bash
./crab-company/install.sh
```

The installer detects which AIs are on your computer and installs for each of them. You can also name one, such as `./crab-company/install.sh codex`. On first use the company guides you through registering your existing projects, which then appear on the board.

Besides `/crab-company`, the common flows have commands of their own (in Codex, type `$` instead of `/`):

| Command | What it does |
|---|---|
| `/crab-today` | Shows what needs your attention today |
| `/crab-new` | Starts a new project |
| `/crab-tell` | Hands a request to a project group |
| `/crab-close` | Wraps up a project: archive it, give it up or take it out of the company |
| `/crab-shift` | Runs one round of automatic work now |

After updating the code, run the installer again to get any new commands.

**Try it without installing.** This command opens a fictional sample company. You can change anything. Press Ctrl+C or close the terminal window, and the data is removed:

```bash
python3 crab-company/skill/crab-company/scripts/app.py --sample --lang en --open
```

## Supported AIs

| Your AI | Open it with | Verified |
|---|---|---|
| Claude (Claude Code) | `/crab-company` | In real use in the desktop app: setting up the company, assigning tasks, independent review, the guard blocking actions |
| ChatGPT (Codex) | `$crab-company` | Run end to end on the command line: setting up the company, assigning a task, independent review |
| Gemini (Antigravity) | `/crab-company` | Adapted from the official documentation, not yet run |
| Any other AI | "Use crab-company" | Shared method: it needs to read skills from `~/.agents/skills` and run Python on your computer. Not verified one by one |

- **Whichever AI runs the company is the host.** Its subagents do the work by default, and the other AIs are contractors for the tasks that suit them.
- **A whole department or project group can be run by another AI.** For example, ChatGPT runs the software department and Claude runs the rest. Both work at the same time, each doing and reviewing its own work on its own quota, and all progress and reports arrive on one board.
- **Switch at any time.** All AIs share one ledger. Open it with one today and another tomorrow, and you see the same company and the same progress.
- **Quotas are counted separately.** When the host reaches the stop line it rests, and the other AIs carry on with the tasks you allowed to be outsourced.

[hosts.md](skill/crab-company/references/en/hosts.md) covers how the tools differ, which permissions to allow on first use and how to install the guard.

## Features

<table>
<tr>
<td width="33%" valign="top"><b>🦀 One point of contact</b><br>The partner manages every department and project. You talk to the partner, and it assigns the right lead. The partner and departments only handle staffing, the board and reporting; doing, testing and reviewing the work stays inside each project group.</td>
<td width="33%" valign="top"><b>🔍 Feasibility first</b><br>If good solutions exist and there is nothing to add, the project is declined. Stop conditions are fixed before work starts.</td>
<td width="33%" valign="top"><b>👥 Teams that scale</b><br>A lead handles small projects alone. Larger ones get staff or teams, which are dissolved afterwards.</td>
</tr>
<tr>
<td valign="top"><b>🔁 Continuous progress</b><br>Every project keeps going by default and pauses only for your decisions or at the stop line. A project waiting for you does not hold up the others.</td>
<td valign="top"><b>📊 Quota by project</b><br>You set a stop line, such as 80% per week. Below it, quota is shared by project weight. The rest stays with you.</td>
<td valign="top"><b>🧾 Independent review</b><br>A different AI checks every task and records what it checked and found. After three failed reviews by default, it is escalated.</td>
</tr>
<tr>
<td valign="top"><b>🧩 Skills as plugins</b><br>Attach a skill to a department and all its projects follow it. New projects inherit it automatically.</td>
<td valign="top"><b>🤝 AIs that work together</b><br>Claude, ChatGPT and Gemini can each run the company, take single tasks, or run a whole department or project group. Projects marked private are never sent out.</td>
<td valign="top"><b>🌏 English and Chinese</b><br>The board, rules and commands switch together. A new language needs one table and one set of rules.</td>
</tr>
<tr>
<td valign="top"><b>🖼 Projects at a glance</b><br>The board uses the icon and cover already in each project folder. You can also choose a picture, an emoji or a colour.</td>
<td valign="top"><b>✍️ Finish it on the card</b><br>Covers, screenshots and videos appear on the to-do itself. Choose, answer or ask a question there, and the reply appears on the same card.</td>
<td valign="top"><b>🗂 Reorganise at any time</b><br>Move a project to another department. Its team, chats and tasks move with it, and it follows the skills of the new department.</td>
</tr>
</table>

### One board for every project

See directly which items are waiting for you, which projects have stalled and which have serious problems. Every project has its own icon and cover, progress, people and history. A number in the corner of its card counts what is waiting for you, and progress can be viewed version by version with every finished step kept in the flow. To add a project, a tool team or a department, click "Add" and describe what you need; the partner sets it up.

<p align="center"><img src="docs/images/en/projects.webp" alt="Projects page: one card with a cover and an icon for each project, grouped by whether they need you" width="92%"></p>
<p align="center">
  <img src="docs/images/en/asks.webp" alt="To-do page: two candidate covers shown on the card, ready to choose, answer or ask about" width="49%">
  <img src="docs/images/en/people.webp" alt="People page, an expandable organisation tree in dark mode" width="49%">
</p>
<p align="center"><img src="docs/images/en/flow.webp" alt="Project page with a version picker, showing the state of each step" width="92%"></p>

### Bring your own skills

Skills you already have can become the company's working standards. Attach a proof-writing skill to the maths department, and every later project there follows it without further instructions.

- **Three levels**: the whole company, a department or a single project. The setting closest to the project applies, so one project can opt out.
- **Replace or disable at any time.** A replacement takes over the same places. A disabled skill keeps its places for later.
- **Included in every brief.** Whichever AI does the work, it reads the skill before starting.
- Manage them on the board, or tell the partner: "The maths department should always use this skill."

<p align="center"><img src="docs/images/en/skills.webp" alt="Skills page: where each skill is attached and how many projects use it" width="92%"></p>

### It learns your taste

From your comments in the company's chats and on the board, it works out your taste in art style, type, colour, interface and tone of writing. Each department keeps its own book, and every project in the department draws on it, so you correct and confirm less.

- **Standards, not one-off answers.** You say "use Source Han Sans for the title"; it records "title lettering should stand out, look good and suit the picture". Requests that concern a single project are not recorded.
- **Departments and the company learn different things.** Departments record taste, such as art style and tone of writing. The company records only what is useful everywhere, such as the types of project you prefer and how you like work to proceed, and refers to it when suggesting or starting a project.
- **Every rule has a source.** It keeps your own words or lists the projects it is based on, with a bad and a good example where useful. Mention the same standard twice, or say it should always be so, and the rule must be followed. Something you said once is kept for reference.
- **Checked one by one.** Rules are written into the task brief. Before delivery, an AI that did not do the work checks each one. If the check is missing for a must-follow rule, the script refuses to accept the work. The results are filled in by an AI, so something can still slip through.
- **Fewer confirmations over time.** When the same kind of work passes three times in a row without changes, the company asks whether another AI, the reviewer, should accept it from then on. Publishing still needs your approval, and you still make payments yourself.
- **You are in control.** View, edit, turn off and add rules on the Memory page. A department's rules apply only there, and you are asked before one becomes a standard for the whole company.

<p align="center"><img src="docs/images/en/rules.webp" alt="The Memory page: an overview of every department, one dot per rule, above the chosen department's rules and how often you mentioned them" width="92%"></p>

## Usage

| You say | The company |
|---|---|
| "What needs my attention today?" | Lists the most urgent items, each with options |
| "I want to make a…" | Investigates first, then asks whether to go ahead |
| "Open the board" | Opens the board app (macOS) or the browser |
| "Set the stop line to 60%" | Applies it immediately |
| "Games should always use this skill" | Applies it to every current and future Games project |
| "Move these projects to Content" | Moves their teams, chats and tasks along, and follows the rules of that department from then on |
| "Use this picture as the project's cover" | Updates the board. The original picture is not changed |
| "Stop this project" | Stops it, then you decide: archive a packed copy of the source, give it up and move the folder to the Trash, or take it out of the company with its files untouched |

Existing projects stay where they are; you only register the folder. Existing chats can be brought in too: active ones carry on, projects already split into teams move in as they are, and old ones become advisors. Once an old chat has written its handover and it has been checked, you are reminded to delete it and free the space. All follow one title format, "Project · Role", so they are easy to find. If progress is already tracked in another tool, about a dozen lines of Python connect it to the board, as described in [sources.md](skill/crab-company/references/en/sources.md). [Mishu](https://github.com/T0nyN1/Mishu-skill) is supported out of the box.

## Levels and responsibilities

The company consists of management and project groups. Management handles staffing, the board and reporting, and does not take part in the work inside a project. Execution, testing and review belong to the project group. The same division applies whichever AI runs the company.

<p align="center"><img src="docs/images/en/roles.svg" alt="Levels and responsibilities: you have the final say; the partner and the departments form the management; project leads, teams and staff form the project group. Work is handed down level by level, and issues are decided one level up" width="100%"></p>

| Level | Responsible for | May decide | May not |
|---|---|---|---|
| **You** | Setting requirements and direction, accepting results | Everything, with the final say. Only you decide the stop line, auto-run, which AI is in charge, and what happens to the files of a stopped project | — |
| **Partner** | Coordinating departments and priorities, maintaining the main board, reporting to you | Creating and closing departments, moving projects between them, setting each project's share of the quota | Take part in project work; approve projects, open project chats or close projects on behalf of a department |
| **Department** | Staffing and progress of its projects, reporting to the partner | Approving projects, appointing and replacing leads and opening their chats, setting project budgets, stopping projects | Take part in project work |
| **Project lead** | All work in the project: splitting, assigning, testing, review and handover | Methods and division of work, forming teams, hiring staff | Raise the project's quota, change its status, or review their own work |
| **Team** | Its share of the work; formed only in large projects | Its own methods, hiring and dismissing its staff | Edit files that belong to another team |
| **Staff** | One assigned task, ending with that task | Nothing. Issues must be reported | Hire, make decisions, or contact anyone outside |

- **Staffing**: each level may hire and dismiss only its direct reports.
- **Reporting**: an issue is decided by the nearest manager one level above what it affects. If it affects a whole project, the department decides and the partner is informed at the same time.
- **To-dos**: the company completes whatever it can by itself. Anything it has no permission to do is placed on the board for you, with the steps written out.

`co.py` refuses staffing across levels, project work by management, and reviews of one's own work. The remaining rules depend on the AI following them. The full rules are in [roles.md](skill/crab-company/references/en/roles.md).

## Safety boundaries

- **Payments, passwords, verification codes, bank cards and ID numbers are always entered by you.**
- **Personal details need your permission every time**, and each permission expires after one use. "Always fill it in for me" still applies only once.
- **Public actions need confirmation on the spot**: publishing, sending messages, permanent deletion and creating accounts, in the chat that performs them.
- **Scheduled shifts are off by default.** A project keeps going while its lead's chat is open. Working on a schedule when no chat is running requires you to turn on the main auto-run switch. Each project can also be switched off on its own.
- **Data stays on your computer.** The ledger is in `CrabProjects/company/`, and the board listens on the local address only. Your conversation goes to the provider of the AI that runs the company. When a task is outsourced to another AI, its content is sent to that provider too.
- **Chat records are read for two purposes: checking to-dos and forming rules.** The script reads the local records of the chats that hold a role in the company. It extracts only what you typed and passes it to the AI that runs the company. If the meaning is unclear, that AI looks at the messages around it. Words used as the source of a rule or as the answer to a to-do are kept in the ledger. Rules are written into task briefs and go along when a task is outsourced; the words they are based on do not. Chats of private projects are not read when forming rules, and you can turn this off in Settings.
- **Secrets are hidden before they reach the ledger.** When it quotes you, records text or takes in outsourced results, the script first hides passwords, keys and ID numbers. It goes by format, can miss some, and leaves links and file paths entered on their own unchanged, so avoid pasting keys into a chat.

Most of these are rules written for the AI and depend on the AI following them. A guard script adds protection: it blocks the AI from typing bank card and ID numbers into pages and apps, requires a one-time permission for phone numbers and email addresses, and prevents direct edits to the ledger.

> [!IMPORTANT]
> The guard works by matching formats and commands. **It cannot recognise names or addresses, it can be bypassed, and it does not replace a security sandbox.** In Claude it is active by default only in chats that use this skill; to cover every chat, add the setting described in [setup.md](skill/crab-company/references/en/setup.md). **In other AIs the guard has to be installed by hand**, as described in [hosts.md](skill/crab-company/references/en/hosts.md).

## Architecture

<p align="center"><img src="docs/images/en/architecture.svg" alt="Architecture: you talk to the partner, the partner runs departments, each department has project leads and staff, and skills attach to departments. Every record goes through co.py into the ledger and appears on the board" width="100%"></p>

Levels represent responsibilities, not permanently open chats. Departments start when needed, and staff are subagents that end with their task, so idle roles use no quota. Permissions, decision ownership and the number of parallel tasks are computed by `co.py` rather than left to the AI's memory. The project uses only the Python standard library.

```
skill/crab-today, crab-new, crab-tell, crab-close, crab-shift    direct commands, built from the rules below
skill/crab-company/
├── SKILL.md            entry point: reads the ledger, prints the manual in your language
├── references/         rules for each role, one set each in en/ and zh/
└── scripts/
    ├── co.py           the only way to write to the ledger
    ├── ai.py           what differs between AIs: detection, quota, hiring
    ├── board.py        generates the board
    ├── words.py        reads what you typed in local chat records, to check to-dos and form rules
    ├── rulebook.py     matches rules to work, finds duplicates, tracks checks
    ├── looks.py        project icons and covers: finding, resizing, defaults
    ├── wrapup.py       wrapping up a project: pack the source, move to the Trash, restore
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
- AIs differ in the tools they offer and in how far they have been verified; see [Supported AIs](#supported-ais). The guard has not yet been seen blocking an action in ChatGPT, and Gemini has not been run. In some AIs you open new chats and change titles yourself.
- Auto-run depends on scheduled tasks in the AI's desktop app, which requires the app to be open and the computer awake. It has been tried in Claude and is not yet verified in other AIs.
- Usage can be looked up automatically in Claude (desktop app) and ChatGPT. For other AIs you provide it.
- The board app needs macOS and the Xcode command line tools. Otherwise, use the browser.
- Hiring another AI needs its command line tool, signed in once by you. Hiring ChatGPT is verified; hiring Claude and Gemini is not yet. Without the Gemini command line tool, either allow the AI to control the computer or paste the brief manually.
- Handing a whole project group to another AI: with ChatGPT in charge, this has been verified end to end in the sample company, from receiving a request to doing the work and independent review. Claude and Gemini in charge are not yet verified. Gemini cannot be started in the background, so its chat has to stay open.
- The "intel desk" collects leads from mail and Slack through Duet. Its rules are complete, but it has not been verified with a live connection.

## Development

Run all the tests, which takes about twenty seconds:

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
