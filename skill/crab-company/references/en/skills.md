# Skills the company uses

Any skill the user has installed can be attached to the company and becomes the way that part of the work is done. Attach a proof-writing skill to the maths department, and every project that department starts will follow it.

## Where to attach
There are three places, and the lower ones follow the higher ones: **whole company → department → project**. The one closest to the project wins, so a single project can opt out of what its department uses.

| To do this | Command |
|---|---|
| See what is installed on this computer | `skill find [word]` |
| Attach to your own level | `skill use <name> --as <role> --what "one line: what it is for"` |
| Attach to a level below you | add `--at <department or project id>`; for the whole company use `--as partner` |
| Stop using it here | `skill stop <name> --as <role> [--at …]`. If a higher level still uses it, this place becomes an exception |
| Replace it | `skill swap <old> <new> --as <role> [--at …]`. The new one goes wherever the old one was |
| Switch it off everywhere, and on again | `skill off <name>` `skill on <name>`. Where it was attached is remembered |
| See what a project will use | `skill list <id>` |

Who may change it: the partner for the whole company, a department for itself and its projects, a lead for its own project. The user can also click it on the board, on the Skills page or a project's page.

## When it takes effect
- **New projects**: `project add` attaches them automatically. Nobody has to say it again.
- **Handing out work**: the brief lists "Skills to use" and where they are. A subagent loads them before it starts; if that fails it reads the file directly.
- **Leads with their own chat**: running `context` there shows which ones to use.
- After a change, the next task handed out follows it. Work in progress is not affected.

## When rules clash
The company's safety rules (`boundaries.md`) come first, then the project's own `CLAUDE.md` and `AGENTS.md`, then the skill. If two skills disagree, the one closer to the project wins. If that does not settle it, report it instead of picking one yourself.
If a skill has steps that pay, publish, install software or fill in personal details, still ask the user first. Attaching a skill is not permission.

## What to attach
- Attach to a department only what it uses again and again. If one project uses it, attach it to that project.
- Attach to the whole company only what every task really needs. Each one is one more thing every task has to read.
- If nothing fits a new project, work the normal way. When a department has repeated the same method three times or more, you may suggest turning it into a skill. The user decides.
- Installing a new skill needs the user's OK: say where it comes from and what it does, and read it through before installing.
- If the user removes a skill, the board says it is no longer on this computer. Tasks skip it, work the normal way and mention it in the report.
