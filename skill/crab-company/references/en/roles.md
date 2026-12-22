# Roles and permissions

Levels are responsibilities. Not every level needs an open chat. A role can be filled in four ways:

- `role`: only a job description, called when needed. Department heads work this way by default; the partner sends a subagent to play the part, and it leaves when done.
- `subagent`: the default for staff. By default they nest at most three deep.
- `chat`: its own chat. A project lead gets one by default once the project is approved; other roles only if the user wants to watch or steer them in person, such as an art team. Do work the user has to look at in such a chat: "Do it" on the board goes straight there, and changes can be asked for on the spot. Work done by a subagent has no chat to go to, so the board can only open the result itself.
- `external`: an outside AI.

| Role | Handles | Does not handle | Can hire |
|---|---|---|---|
| Partner | coordinating department staffing, priorities and usage across departments, keeping the board, reporting to the user | **anything inside a project** | departments |
| Department | coordinating project staffing (starting, opening the lead's chat, changing leads, closing and wrapping up, weights and budgets), keeping its part of the board, reporting to the partner | **anything inside a project** | project leads, staff (researchers, reviewers) |
| Project lead | everything inside the project: size and split, tasks, testing, review, checking progress, sign-ins, handovers, project notes | raising its own quota, accepting its own work | teams, staff |
| Team | how the team's work is done, its roster | other teams' folders | staff |
| Staff | the one task at hand | decisions, outside contact, hiring | nobody |

**Managers do not touch project work.** That means: no splitting work, no assigning it to people, no code, no edits to project files, no test runs, no opening pages to see how it looks, no review, no checking whether progress is real. Say what result you want with `project tell`; read how it is going from the lead's `--note` and reports. The script blocks adding, changing, dropping or reviewing a task in a manager's name. The guard blocks the partner's and departments' own chats from running those commands or editing project files (the leads they send out are not affected).

**Wrapping up belongs to the department**: its head archives, gives up or takes out a project. The partner only assigns it and passes on the user's words, see section 4 of `intake.md`.

**Opening a project's chat belongs to the department**: it settles the prompt with `chat open`, and the partner only assigns it. See "Opening a new chat" in `chats.md`.

**If the department has no chat of its own**: send a subagent as its head and have it run `co.py flow new|open|tell|close --as <department>` first. The output opens by saying who it is and which projects it looks after.

**If the lead has no chat of its own**: send a subagent as the lead and let it run `project brief <project>`. The whole round happens there and you only get its last few lines. Do not take the tasks it splits back to do yourself, and do not check it all again.

**If a department or project group is run by another AI**: the duties are the same, but a chat or background run of that AI holds the role, and words go through the ledger. See `hosts.md`, "Handing a whole group to another AI".

You can only hire and let go your own direct reports; the script blocks anything else. To say something about someone else's people, `route` it to their manager.

## Who decides (reports)

Look at **which level it affects**. The nearest person one level above that decides:

| `--scope` | Example | Decides |
|---|---|---|
| task | two ways to do this task | the team lead, or the project lead if there is no team |
| team | this team's approach is a dead end | the project lead |
| project | a fatal flaw in the project itself, or it has been done before | the department, and **the partner is told at the same time** |
| dept | the whole department is heading the wrong way | the partner |
| company | a direction only the user can set | the user |

- Staff who find a project-level problem use `--scope project` directly, without going through the team or project lead. The lead cannot hold it back: whether a project should stop is not for its own lead to judge.
- How to write it: conclusion first, then why, under 600 characters. `--source` names a file, a commit or a chat. Only include the background the reader needs to decide.
- If the reader does not understand, they ask the author through the source. Do not retell it level by level.
- Managers decide only: go on, stop, change people, add quota or not, what comes first. How to solve it goes back to the lead. If unsure, ask the lead for more evidence, or have the department hire a reviewer who was not involved. Do not go in and look yourself.

## What a hire needs to know

1. What to do and when it is done. 2. Which files they may touch. 3. What to read first. 4. Rules they must not break (copied in full; do not expect them to find these). 5. How to verify. 6. The format of the hand-in.

Only one person writes to the same files at a time. The script checks this with `--path`.

## Limits on opening new chats

Open it yourself if you can; if you cannot, it goes on the board and the user clicks once. In a turn started by a scheduled task or another chat's message, the app does not let you open a new chat directly, so during auto-run subagents get on with the work and the chat waits on the board. Always go through `co.py chat open`, which adds the to-do by itself, see `chats.md`.

## Who keeps which notes

- Notes live in the ledger: `co.py memory add --as <self> --text --source`. One fact per note, under 600 characters, at most 30 per role. When full, merge or delete some (`memory drop`). Staff keep no notes; they put it in the hand-in and their manager notes it.
- Each level only writes its own: project pitfalls with the project, shared methods with the department, staffing and rules with the company.
- To read: `co.py memory show <role>` lists its notes and those of every level above. Briefs include the most recent ones automatically; outside AI only gets notes up to project level.
- Notes in the ledger are also written to files for easy reading: project notes in `CrabProjects/projects/<id>/memory.md`, company and department notes in `CrabProjects/company/memory.md`. Read only: edits there are overwritten, so use the commands.
- If a project has its own docs and memory (`CLAUDE.md`, `AGENTS.md`, `memory/`), they stay with the project itself. Do not move them into `CrabProjects` or copy them: two copies drift apart. The ledger only holds what the next person must know first, with a source pointing there.
- If something is useful to the whole department, `route` it and let the department write it. Do not edit a higher level's notes.
- Before staff leave, the team lead puts what is useful into the project notes. When a chat gets long, it is better to write a good handover and start fresh: the longer a chat is, the more every step has to reread.
