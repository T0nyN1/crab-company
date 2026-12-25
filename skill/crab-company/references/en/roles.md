# Roles and permissions

Levels are responsibilities. Not every level needs an open chat.

| Role | Responsible for | May decide | May not | Can hire |
|---|---|---|---|---|
| Partner | coordinating department staffing and priorities, keeping the main board, reporting to the user | creating and closing departments, moving projects between them, each project's weight | touch project work; start projects, open project chats or wrap up on behalf of a department | departments |
| Department | staffing and the board for its own projects, reporting to the partner | starting and stopping projects, opening the lead's chat, changing leads, weights and budgets | touch project work | project leads, staff (researchers, reviewers, recorders) |
| Project lead | everything inside the project: splitting and assigning work, testing, review, sign-ins, handovers, project notes | size, division of work and methods | raise its own quota, accept its own work | teams, staff |
| Team | the team's work, its roster | how the team works | touch other teams' folders | staff |
| Staff | the one task at hand | nothing; issues get reported | decide, contact anyone outside, hire | nobody |

- **Touching project work** means: splitting it, assigning it to people, writing code, editing project files, running tests, opening pages to see how it looks, reviewing, checking whether progress is real. Managers only say what result they want with `project tell`, and read how it is going from the lead's `--note` and reports. The script and the guard block the rest.
- You can only hire and let go your own direct reports; anything else is blocked. To change only a name or duties, use `org set` instead of letting them go and hiring again. To say something about someone else's people, `route` it to their manager.
- If a department or project group is run by another AI, the duties stay the same and words go through the ledger. See `hosts.md`, "Handing a whole group to another AI".

## How a role is filled

- `role`: only a job description, called when needed; the default for departments. When there is something to do, the partner sends a subagent to play the part, has it run `co.py flow new|open|tell|close --as <department>` first, and it leaves when done.
- `subagent`: the default for staff. By default they nest at most three deep.
- `chat`: its own chat. A project lead gets one by default once the project is approved; other roles only if the user wants to watch or steer them in person, such as an art team. Work the user has to look at is done in such a chat: "Do it" on the board goes straight there, and changes can be made on the spot. A subagent has no chat to go to, so the board can only open the result itself.
- `external`: an outside AI.

While a lead has no chat of its own, send a subagent as the lead and let it run `project brief <project>`. The whole round happens there and you only get its last few lines. Do not do its work for it, and do not check it all again.

## Who decides (reports)

Look at **which level it affects**. The nearest person one level above that decides:

| `--scope` | Example | Decides |
|---|---|---|
| task | two ways to do this task | the team lead, or the project lead if there is no team |
| team | this team's approach is a dead end | the project lead |
| project | the project has a fatal flaw, or it has been done before | the department, and **the partner is told at the same time** |
| dept | the whole department is heading the wrong way | the partner |
| company | a direction only the user can set | the user |

- Staff who find a project-level problem use `--scope project` directly, without going through the team or project lead, and the lead cannot hold it back.
- How to write it: conclusion first, then why, under 600 characters, with only the background needed to decide. `--source` names a file, a commit or a chat. If the reader does not understand, they ask the author through the source; do not retell it level by level.
- `company` becomes a to-do for the user. Use it only for a direction the user has to set, and write it for the user to read. A fault in a tool or script does not count: report it to the partner with `dept`.
- Managers decide only: go on, stop, change people, add quota or not, what comes first. How to solve it goes back to the lead. If unsure, ask the lead for more evidence, or have the department hire a reviewer who was not involved.

## What a hire needs to know

What to do and when it is done; which files they may touch; what to read first; rules they must not break (copied in full, do not expect them to find these); how to verify; the format of the hand-in.

Only one person writes to the same files at a time. The script blocks overlaps based on `--path`.

## Who keeps which notes

- Notes live in the ledger: `co.py memory add --as <self> --text --source`. One fact per note, under 600 characters, at most 30 per role. When full, merge or delete some (`memory drop`). Staff keep no notes; they put it in the hand-in and their manager notes it.
- Each level only writes its own: project pitfalls with the project, shared methods with the department, staffing and rules with the company. If something is useful to the whole department, `route` it and let the department write it.
- To read: `co.py memory show <role>` lists its notes and those of every level above. Briefs include them automatically; outside AI only gets notes up to project level.
- The user's taste, where it would help the whole department, is not a note, and neither is experience that is useful in any department, such as preferred types of project or ways of working. Record both as rules, see `rules.md`.
- Notes are also written to files (`CrabProjects/projects/<id>/memory.md`, `CrabProjects/company/memory.md`). Read only: edits there are overwritten.
- If a project has its own docs and memory (`CLAUDE.md`, `AGENTS.md`, `memory/`), they stay with the project itself; do not move or copy them. The ledger only holds what the next person must know first, with a source pointing there.
- Before staff leave, their manager puts what is useful into the project notes. When a chat gets long, it is better to write a good handover and start fresh: the longer a chat is, the more every step has to reread.
