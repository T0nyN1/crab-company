<p align="center"><img src="docs/images/en/banner.svg" alt="CRAB COMPANY: an outsourcing company for one person. You sign off, it does the work." width="100%"></p>

<p align="center">
  <a href="README.md">简体中文</a> · <b>English</b>
  &nbsp;|&nbsp;
  <a href="#install">Install</a> · <a href="#whats-inside">What's inside</a> · <a href="#plug-in-your-own-skills">Skills</a> · <a href="#what-it-will-not-do">Safety</a> · <a href="#how-it-is-built">How it is built</a>
</p>

<p align="center">
  <a href="https://github.com/T0nyN1/crab-company/actions/workflows/test.yml"><img src="https://github.com/T0nyN1/crab-company/actions/workflows/test.yml/badge.svg" alt="Tests"></a>
  <img src="https://img.shields.io/badge/Claude_Code-skill-d97757" alt="Claude Code skill">
  <img src="https://img.shields.io/badge/python-3.9%2B-3776ab" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/dependencies-0-0f8a5f" alt="No third-party dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-4a1fd6" alt="MIT license"></a>
</p>

<h1 align="center">Hand off the whole pile of projects</h1>

<p align="center">
The game you want to make, the half-written script, the weekly video, next month's move.<br>
Crab Company takes them all on at once: feasibility, scoping, staffing, doing the work, checking it, chasing progress.<br>
<b>You are the client. Say what you want, make the calls, accept the result.</b>
</p>

<p align="center"><img src="docs/images/en/demo.webp" alt="Board demo: answering two to-dos and submitting, then progress, people, skills and dark mode" width="92%"></p>

|  | Step | For example |
|---|---|---|
| **01** | Say what you want | "I want a small endless runner, three minutes a game" |
| **02** | Decide | The company checks whether it exists, what is missing and who can judge the result, then asks whether to go ahead |
| **03** | Go do something else | A lead splits the work, hands it out and has it reviewed. Only what needs you lands on the board |

## This is for you if

- ✅ You have several unrelated projects going and keep losing track of where each one stands
- ✅ You have a pile of Claude Code chats and you are the one passing messages between them
- ✅ Your weekly quota is always left over or always short, and you want it shared by priority
- ✅ You are happy to let AI do the work, but payments, publishing and personal details stay with you
- ❌ You have one project and one chat is enough. Just use Claude Code

## Install

You need [Claude Code](https://claude.com/claude-code) and Python 3.9 or later, on macOS or Linux.

```bash
git clone https://github.com/T0nyN1/crab-company.git
```
```bash
./crab-company/install.sh
```

Then type `/crab-company` in Claude Code. The first run walks you through adding your existing projects, so the board has something to show right away.

**Look around without installing.** This opens a made-up company. Click anything; it disappears when you close it:

```bash
python3 crab-company/skill/crab-company/scripts/app.py --sample --lang en --open
```

## What's inside

<table>
<tr>
<td width="33%" valign="top"><b>🦀 One partner</b><br>Runs every department and project for you. You talk to the partner, and it finds the right person.</td>
<td width="33%" valign="top"><b>🔍 Research before starting</b><br>No gap, no project. When to stop is written down before work begins and never changed.</td>
<td width="33%" valign="top"><b>👥 Teams that fit</b><br>A lead does small projects alone. Bigger ones get staff or teams, who leave when done.</td>
</tr>
<tr>
<td valign="top"><b>🔁 Keeps going</b><br>With quota and work left, it carries on. While one project waits for you, the others keep moving.</td>
<td valign="top"><b>📊 Quota shared by project</b><br>You set a stop line, say 80% a week. Below it, projects share by weight. The rest is yours.</td>
<td valign="top"><b>🧾 Nobody marks their own work</b><br>Someone else checks every task and writes down what ran and what it showed. Three misses and it is reported.</td>
</tr>
<tr>
<td valign="top"><b>🧩 Skills as plugins</b><br>Attach one to a department and all its projects follow it, new ones included.</td>
<td valign="top"><b>🤝 Not just Claude</b><br>Tasks can go to ChatGPT (Codex) and Gemini too. Projects marked private never leave.</td>
<td valign="top"><b>🌏 English and Chinese</b><br>The board, the rules and the commands switch together. Another language is one more table.</td>
</tr>
</table>

### One board for every project

See at a glance what is waiting for you, what has stalled and what is in trouble. Each project opens into its own progress, people and history.

<p align="center">
  <img src="docs/images/en/projects.webp" alt="Projects, grouped by whether they need you" width="49%">
  <img src="docs/images/en/people.webp" alt="People, an expandable tree in dark mode" width="49%">
</p>
<p align="center"><img src="docs/images/en/flow.webp" alt="A project page showing where each step stands" width="92%"></p>

### Plug in your own skills

The skills you already have become the way the company works. Attach a proof-writing skill to the maths department, and every project it starts follows that skill without being told again.

- **Three places to attach**: the whole company, a department or one project. The closest one wins, so a single project can opt out.
- **Swap or stop any time.** The new skill goes wherever the old one was. A skill you switch off remembers its places.
- **Written into every brief.** Claude loads it before starting, and ChatGPT reads the file first.
- Click it on the board, or just say "the maths department should always use this skill".

<p align="center"><img src="docs/images/en/skills.webp" alt="Skills page: where each skill is attached and how many projects use it" width="92%"></p>

## Day to day

| You say | It does |
|---|---|
| "What needs me today?" | Picks the most urgent few, each with options |
| "I want to make a…" | Looks into it, then asks whether to go ahead |
| "Open the board" | Opens the board app on your desktop (macOS) or in the browser |
| "Set the stop line to 60%" | Takes effect at once |
| "Games should always use this skill" | Attaches it for current and future projects |
| "Drop this project" | Stops and archives it. No files are deleted, and you can bring it back |

Existing projects stay where they are; you only register the folder. If you track progress in another tool, a dozen lines of Python put it on the board, see [sources.md](skill/crab-company/references/en/sources.md). [Mishu](https://github.com/T0nyN1/Mishu-skill) works out of the box.

## What it will not do

- **Payments, passwords, verification codes, bank cards and ID numbers are always entered by you.**
- **Personal details need your OK every single time**, and it is void after one use. "Always fill it in for me" still counts once.
- **Anything public needs your OK on the spot**: publishing, messaging, permanent deletion and opening accounts, in the chat that does it.
- **Auto-run is off by default.** It runs only when both the main switch and the project's own switch are on.
- **Your data stays on your computer.** The ledger is one folder, `~/.crab-company/`, and the board only listens locally. When a task goes to ChatGPT or Gemini, that task's content is sent to that provider.

Most of this is rules the AI follows by itself. A guard script backs them up: it blocks bank card and ID numbers from being typed into pages and apps, requires a one-time permission for phone numbers and email addresses, and blocks direct edits to the ledger.

> [!IMPORTANT]
> The guard matches formats and commands. **It cannot recognise names or addresses, it can be worked around, and it is not a security sandbox.** By default it only works in chats that use this skill. To cover every chat, add the setting described in [setup.md](skill/crab-company/references/en/setup.md).

## How it is built

```mermaid
flowchart LR
  U(("You")) <--> B["Board"]
  U <--> P["Partner"]
  P --> D["Department"] --> L["Project lead"] --> S["Teams, staff"]
  D -.->|review| S
  K[["Your skills"]] -.->|attach| D
  B & P & D & L & S -->|only through| C["co.py"] --> F[("Ledger<br/>~/.crab-company/")]
```

Levels are responsibilities, not open chats. Departments come when called, and staff are subagents that leave when done, so nothing sits there using quota. Permissions, who decides and how many jobs can run now are worked out by `co.py`, not remembered by the AI. Python standard library only, nothing else to install.

```
skill/crab-company/
├── SKILL.md          entry: reads the ledger, prints the manual in your language
├── references/       the rules for each role, one set each in en/ and zh/
└── scripts/
    ├── co.py         the only tool that writes the ledger
    ├── board.py      draws the board    app.py  serves it on 127.0.0.1 only
    ├── lang.py       language switch    lang.en.json  the English table
    ├── guard.py      the guard hook
    ├── sources/      read progress from other tools, add your own
    └── mac/          the macOS board window
```

The code comments are in Chinese.

## Current limits

- Built and tried on macOS. On Linux only the automated tests have run; the board opens in the browser. Windows does not work.
- Auto-run relies on scheduled tasks in the Claude desktop app, so the app has to be open and the computer awake. Checking usage automatically also needs the desktop app.
- The board app needs macOS and the Xcode command line tools. Without them, use the browser.
- Gemini has no command line connection. Either allow it to use your computer or paste the brief yourself.
- The rules for the "intel desk", which picks up leads from mail and Slack through Duet, are written but have not been connected for real yet.

## Working on it

Run the tests (90, a few seconds):

```bash
python3 tests/run.py
```

Open the board on a temporary copy of your ledger and click anything:

```bash
python3 skill/crab-company/scripts/app.py --demo
```

To add a language, copy `lang.en.json`, change the right-hand side, and translate the rules in `references/en/`.

## License

[MIT](LICENSE) © 2026 Yi Ni
