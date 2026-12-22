<p align="center"><img src="docs/images/icon.webp" alt="" width="96"></p>

# 螃蟹公司 crab-company

[简体中文](README.md) · **English**

**An outsourcing company for one person.** You are the client: say what you want, set the direction, accept the result. Everything in between is theirs: research, scoping, planning, staffing, doing the work, checking it and chasing progress. It takes on many projects at once, and each one has its own lead.

> The board and the rule files are in Chinese only for now. Claude will still talk to you in your own language.

<p align="center"><img src="docs/images/home-light.webp" alt="Board overview" width="80%"></p>

It is a [Claude Code](https://claude.com/claude-code) skill. Python standard library only, and all data stays on your computer.

## Who does what

| You | The company |
|---|---|
| Say what you want | Checks whether it has been done and whether the resources are there, then takes it on |
| Pick one of the options | Splits the work, assigns it and does it; nobody reviews their own work |
| Approve, or ask for changes | Redoes it with your reason attached; after three tries it is escalated |
| Pay, sign in, enter ID details, approve anything public | Stops at that step and moves on to another project |
| Set the weekly quota cap | Shares it between projects by weight |

## A project from start to finish
1. **Register.** What it is, what result you want, which folder.
2. **Feasibility.** Has it been done, are the resources there, who can judge the result, when should it stop. No gap means no project.
3. **Kick-off.** One lead per project. Small ones are done alone, larger ones get staff or teams.
4. **Work.** With auto on, the lead plans the next step after each finished one.
5. **Wrap up.** Finished projects are archived. If the stop condition is met, the project is closed and you are told. No files are deleted, and you can bring it back.

One board shows every project. While one is waiting for you, the others keep moving. Existing projects stay in their folders. Tasks can also go to ChatGPT and Gemini, except from projects marked private.

## Install
Claude Code, Python 3.9+, macOS or Linux. Windows is not supported.

```bash
git clone https://github.com/T0nyN1/crab-company.git
```
```bash
./crab-company/install.sh
```

Then type `/crab-company` in Claude Code. The first run walks you through adding your existing projects.

To look around first, without installing:

```bash
python3 crab-company/skill/crab-company/scripts/app.py --sample --open
```

## What it will not do
- Payments, passwords, one-time codes, bank cards and ID numbers are always typed by you.
- Filling in personal details needs your approval every single time.
- Publishing, messaging, permanent deletion and creating accounts need your approval in the session that does it.
- Automatic running is off until you turn on both the main switch and the project's own switch.

Most of this is rules the AI follows. A guard hook backs them up: it blocks card and ID numbers from being typed into pages, and requires a one-time grant for phone numbers and email addresses. By default it only runs in sessions that use this skill. It matches formats and command text, cannot recognise names or addresses, and can be worked around: **it is not a security sandbox**.

## How it compares
Several open source projects let AI run a company. [Paperclip](https://github.com/paperclipai/paperclip) is the most complete one. It helps you run one company with AI staff, organised around company goals. This one makes you the client of a company that runs your pile of unrelated projects, each with its own goal, feasibility check and lead.

Paperclip is a standalone platform with teammates, many kinds of agents and dollar budgets. This is just a skill: no server to run, and the cap is a share of your weekly subscription quota. If you want a full platform, use Paperclip.

## License
[MIT](LICENSE) © 2026 Yi Ni
