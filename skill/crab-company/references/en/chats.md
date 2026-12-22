# Chats: naming, opening, handing over, taking in old ones

Titles are for people, ids are for machines. Searching the sidebar for a project name shows every chat of that project. Chats reach each other by `local_…` id, not by title, because titles change and can repeat.

## How titles are set

`co.py` derives the title from the role. Never write one by hand.

| Who | Title |
|---|---|
| Partner, department | `Company · Partner`, `Company · Games` |
| Project lead, team, staff | `Pixel Cat Run · Lead`, `Pixel Cat Run · Art team`, `Pixel Cat Run · Art team · Tree roots` |
| One chat per version | add `--tag v7`: `Pixel Cat Run · Lead · v7` |
| Replaced, now an advisor | `Pixel Cat Run · Art team (advisor 1)`, higher numbers are more recent; staff who did one job and left get no number |
| Handover checked, can be deleted | `Pixel Cat Run · Art team (can be deleted 1)`. Search "can be deleted" to see them all |
| Scheduled task | `Company · Duty`, `Tools · Comment patrol`, set when the task is created |

A title with nothing in brackets belongs to whoever is in charge now. A chat bound to a role sees its proper title in `context`. If they differ, fix it (`set_session_title`).

## Opening a new chat
When the user says "write me the prompt", "take over this project" or "take over all projects", this is the way. Use only the prompt the script writes; do not write your own or save it to another file.

**The direct manager does it**: the partner opens chats for departments, departments for project leads, leads for teams and staff. Opening one on someone else's behalf is blocked. When the user asks the partner, the partner sorts the projects by department and sends one subagent per department as its head (or a message, if the department has its own chat) with the project ids and the user's own words, and has it run `co.py flow open --as <department>` first. However many departments take part, the board shows a single to-do.

1. When replacing a chat, first run `co.py chat handover <role> --as <manager>`, send the printed text to the current chat, and wait for its handover.
2. `co.py chat open <role…> --as <direct manager>` (or yourself, when replacing your own chat) takes several roles at once; `--all` means one for every project that has started and has no chat of its own. For a single role you can add `[--handover handover file] [--tag v7] [--text first task]`. It writes the title and the full prompt, and adds **one** to-do to the board, with a line per chat and the buttons "Open" and "Copy prompt".
3. If you can open it, do: `start_session` with the title, short name and folder copied exactly, and the whole prompt from `chat prompt <role>` unchanged. If you have no such tool and the user has allowed computer control, open it on the computer. If the user said they will open it, leave it to them. A subagent sent as a department head without these tools brings the role ids back, and the partner opens them this way.
4. If you cannot (refused or no permission), do not look for a way around: the to-do is already there, so tell the user to click it and move on to other work. In a turn started by a scheduled task or another chat's message, the app does not let you open a new chat; let subagents get on with the work meanwhile.
5. The new chat sets its title and runs `bind --ticket`. It is then on duty, and its line on the to-do disappears. A ticket works once; to call it off, run `chat cancel <role…> --as`.

## Sidebar sections

One section per project. The company's section holds only the partner, the departments and projects still being researched. The user does the moving: the script gathers the chats to move into **one** to-do that says which chat goes into which section, so do not add another. Only Claude's app has sections; skip this part in other AIs.

| The project | What to do about its section |
|---|---|
| Still being researched | Its chat stays in the company's section. No to-do |
| Approved after research | To-do: create a section with the project's name and move the lead's chat into it |
| Taken over from before | To-do: move the chat into the section that holds the old chats. Look up its name with `list_sessions` and record it with `project set <project> --as <role> --section name`. Once the old chats' handovers are checked, a separate to-do asks the user to delete them: **delete only the old chats and keep the section** |
| Moved in with its whole team | It already has its own section. Nothing to do |

The lead's chat and the chats of the project's teams are equals, all at the top level of the section. A staff member's chat stays under its team. A chat opened from another chat is nested under it, so when taking up the post, run `detach_session` as printed to move it to the top level.

## Finding a chat and passing messages

- `co.py chat list <project, role or old title>` shows the current chat, the advisors, their ids and how far each handover is.
- Send messages with `SendMessage` to the current chat's id. **Advisors get no work.** Ask one only when its history does not have the answer, ask everything at once, and write the answers to memory: each reply makes it reread its whole history.

## Looking up the past

Go in this order and stop when you find it: memory and handover files in the ledger → `search_session_transcripts` with keywords (add `include_archived` for archived chats) → `list_events` for the last part of that chat → ask the advisor. If it will be needed again, write it to memory.

## Handover: from advisor to deletable
Every replaced chat becomes an advisor first. Keep running `co.py chat next`; each run tells you what to do now:

1. **Ask it to write.** It prints a text; send it with `SendMessage` to the old chat, which writes the handover itself. One at a time (raise with `-n`), so the quota does not spike.
2. **It hands in.** When done, it runs `chat handed` and messages you. If it does not answer twice, a subagent reads its history and writes the handover instead.
3. **Someone else checks.** A subagent that was not involved first sees whether the handover alone answers where things stand, what comes next, the rules, how to test and what is unfinished, then compares it with the old chat. If it holds up, `chat settle`. If not, `chat redo` with what is missing, and the old chat is asked to add it.
4. **Rename.** The title changes to "can be deleted", and the board gets **one** to-do that collects all of them. If the app refuses a rename (the user set that title), give the old title in the to-do.
5. **The user deletes.** Only the user decides this. They delete in the sidebar, or say "delete them": list the names, and once they agree use `delete_session` (up to 25 at a time; the app asks once more). Never pass `force_worktree_cleanup`: anything it skips still has uncommitted changes, so deal with those first.
6. **Close it out.** Confirm with `get_session` that the chat is gone, then run `chat gone`. The handover file and the record stay.

- During a shift this comes after project work and stops at the stop line. With auto-run off, the same steps apply when the user says "carry on with the handovers".
- For chats the user wants to keep: `chat keep <id> on`. They stay advisors and never reach step 4.
- A chat that moves to another post and keeps working is not an advisor. Bind it to the new post: no handover, never marked deletable.

## Taking in the user's existing chats

1. `list_sessions` with a large `limit` and `include_archived` on. The result gets saved to a file. Do not read all of it: run `co.py chat scan <file>`, which condenses it into a short table with a guess at the owner and what to do:
   - **Whole team moves in**: projects already organised as "Project · Team". The lead, the teams and staff active in the last few days go on duty as they are. Earlier staff stay as advisors, and **none are deleted**. Teams missing from the ledger are added.
   - **Current**: used within the last week, carries on.
   - **Advisor, deletable after handover**: the rest, handled as above.
   - **Left out**: one chat per scheduled run, `btw` side chats. Nothing to hand over: look at two or three, and if their results are stored elsewhere, list them for the user to delete.
2. Show the user the table. Fix wrong guesses with `--to chat=role`, `--now` for current, `--past` for advisor, `--skip` to leave out. Ask about the ones with no clear owner.
3. Once the user agrees, run the same command with `--apply --quote "their words"` to register everything at once. Rename each chat to the title after the arrow (`set_session_title`; if the user set the title, the app asks them first). Old titles stay in the ledger and can still be searched.
4. Registering also records which section each project was in. For what goes where, see "Sidebar sections".
5. Run `chat next` until every advisor reaches "can be deleted". No need to ask the user in between.
