# Chats: naming, opening, handing over, taking in old ones

Titles are for people, ids are for machines. Searching the sidebar for a project name shows every chat of that project. Chats reach each other by `local_…` id, not by title, because titles change and can repeat.

## How titles are set

`co.py` derives the title from the role. Never write one by hand.

| Who | Title |
|---|---|
| Partner, department | `Company · Partner`, `Company · Games` |
| Project lead | `Pixel Cat Run · Lead` |
| Team | `Pixel Cat Run · Art team` |
| Staff | `Pixel Cat Run · Art team · Tree roots` |
| One chat per version | add `--tag v7`: `Pixel Cat Run · Lead · v7` |
| Replaced | `Pixel Cat Run · Art team (former 1)`, higher numbers are more recent |
| Staff who did one job and left | `Pixel Cat Run · Art team · Tree roots (finished)` |
| Scheduled task | `Company · Duty`, `Tools · Comment patrol`, set when the task is created |

A title with nothing in brackets belongs to whoever is in charge now. A chat bound to a role sees its proper title every time it runs `context`. If they differ, fix it (`set_session_title`).

## Opening a new chat

1. `co.py chat open <role> --as <self or manager> [--handover handover file] [--tag v7] [--text first task]`. It prints the title, the short name and the full prompt, which already covers naming, taking over the role, who to contact and what to read first.
2. If you can open it: `start_session` with the title, short name and prompt copied exactly. If you cannot (see "Limits on opening new chats" in `roles.md`), or the user prefers to: give the user the whole prompt to paste into a new chat.
3. The new chat sets its title and runs `bind --ticket`, and is then on duty. A ticket works once, within 24 hours.

## Finding a chat and passing messages

- `co.py chat list <project, role or old title>` shows the current chat, the former ones and their ids.
- Send messages with `SendMessage` to the current chat's id. **Give no work and send no messages** to former or finished chats: one reply makes them reread their whole history.

## Looking up the past

Go in this order and stop when you find it: memory and handover files in the ledger → `search_session_transcripts` with keywords (add `include_archived` for archived chats) → `list_events` for the last part of that chat. If it will be needed again, write it to memory.

## Taking in the user's existing chats

**Delete none of them.** A deleted chat cannot be recovered, and this skill cannot read it either. Bring old chats in like this:

1. `list_sessions` with a large `limit` and `include_archived` on. The result is long and gets saved to a file. Do not read all of it: run `co.py chat scan <file>`, which condenses it into a short table and guesses the owners.
2. Sort them into four kinds, and show the user before changing anything:
   - **Current**: still in use, with a short enough history. `co.py bind --id <role> --session <id> --was "old title"`. It keeps working in that role.
   - **Former**: earlier chats of the same role. `co.py chat past <role> --as <manager> --session <id> --was "old title"`, oldest first. Add `--tag v6` if it belongs to a version.
   - **Finished**: staff chats that did one job. Same command, with `--job "Tree roots"`.
   - **Left out**: one chat per scheduled run, `btw` side chats, quick experiments. Do not register these.
3. Rename each one to the title the command prints. If the user set the title themselves, the app asks them first. Renaming does not affect the content, and the old title stays in the ledger and can still be searched.
4. One sidebar section per project. If one is missing, ask the user before creating it.
5. If a chat is long and old but the work goes on, do not bind it as current. Write a handover from its last part, register it as former, then use `chat open` for a new one.
6. Former, finished and left-out chats can be archived to clear the sidebar. Archived chats can be restored and searched. **List them and archive only after the user agrees.** If a chat worked in its own worktree, archiving cleans up that worktree, and files ignored by Git are lost, so check for anything worth keeping first.
