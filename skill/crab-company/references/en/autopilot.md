# Auto-run

## Principle
While there is quota and something to do, keep going and do not stop to ask. Only three things stop it: the stop line, no work left, or a next step that really needs the user (put it on the board and move on to something else).

A registered project keeps going by itself by default; the user is not asked separately. There are two layers:
- **While the lead's chat is open**, it works round after round. After it stops, it listens to the board with `co.py listen` and carries on as soon as the user answers. This needs no master switch.
- **When no chat is running**, a scheduled task takes the shift. The user turns this on with "Auto-run" in Settings (`setup.md`).

## A shift
1. `co.py get usage`. On exit code 6, look it up once the way it prints: Claude uses the desktop app's built-in `get_usage` tool, takes "Weekly · all models" and runs `co.py usage --used <percent> --resets <reset time>`; ChatGPT runs `co.py usage --check`. If you cannot look it up yourself, ask the user to run `/usage` and tell you. If you cannot get it, do not hand out work automatically.
2. `co.py tick begin`. On exit code 5, stop: auto-run is off or someone else is on shift. It lists the work for this round.
3. If it says that comments from the user have not been sorted into rules, send a recorder the way it prints (`rules.md`). Then `co.py sync`, and look at open reports. For the ones a department decides, send a subagent as the department and record `issue … --decision`.
4. **Call the leads** on the `co.py next` list, one per project, together where possible, the way the line under each entry says. The shift only calls people and shares out quota; it does not assign staff or look at the results.
   - The lead has no chat of its own: send a subagent as the lead and let it run `project brief <project> --task …`.
   - The lead has its own chat: send it a message asking it to run that.
   - Run by another AI: run the `co.py call <project>` it prints in the background. An AI that is on its own shift is not listed.
   - Not approved yet: hire a researcher (a subagent) and let it start and hand in the task itself.
5. A lead comes back with four lines: what got done, where it stopped, what waits for the user, what a manager must decide. Do not check the first two; see that the last two are posted. If it says it has nobody to review, call someone for it with the exact words it gives you.
6. When everyone on the list has been called and `tick begin` said old chats still need handing over, run `co.py chat next` once, see `chats.md`. Go back to step 1, and check usage in every round.
7. Wrap up: run `co.py nag`. If it prints something, send one PushNotification that sums it up in a sentence. Then `co.py tick end --note "what was done, where it stopped"`.

When the shift chat is past half its context, hand over and stop. The next one continues from the ledger, not from chat history.

## A round inside the project group
The lead follows `project brief`, and none of it leaves the group:
1. **Split**: turn handovers into tasks first, then answer with `project tell … --done`. Say what kind of work is delivered with `--makes`, so that the brief carries the rules the user has set.
2. **Do**: `task start <id>`, send a subagent as staff and let it run `task brief <id>` itself. When it returns: `task submit --summary --source --tokens <subagent usage>`. For tasks marked "outsourced", run the `co.py run …` it gives in the background.
3. **Review**: the lead reviews what staff did; what the lead did goes to the group's reviewer (if there is none, `hire --level staff`; a one-person project may hire one too). First check every rule with `task check` (`rules.md`). Then check it against "Done when", run the check command if there is one, then `task review <id> --as <reviewer> accept --evidence …`.
4. **Report**: progress goes into `project set --note`, questions for the user into `ask add`, anything beyond the project into `route`.

## Work the user asks for in person
If they tell the partner, the partner hands it over with `project tell` and calls the lead. If they tell the project's own chat, the lead registers it directly.
- In a project whose auto-run is off, **only what the user said to start gets done**. Tasks registered earlier that the user has not mentioned show "waits for the user's go-ahead" in `project brief`; do not do them along the way. When the user says "start T006", hand over those words, or use `project brief <project> --task T006`.
- To do what the user named in such a project: after `task add`, use `task start <id> --manual`, and `run codex <id> --manual` for outside AI. Without `--manual` it exits with 5. Review works as usual.

## Out of work
When a project is on auto-run and has no open tasks, `tick begin` gives its lead a task to work out the next step and split it up. Projects that are still ideas go to the department for a feasibility check. A handover without an answer also brings up this task: split it first, then answer each one.
- It counts as done only if tasks are registered, a to-do is posted, a report is sent, a rest is set (`project set --rest <days> --reason`), or the project is approved or closed. "I thought about it" is sent back. The script reviews it itself, no reviewer needed, and new tasks appear in the next round.
- Projects already waiting for the user or a manager are not asked again. An open to-do that asks the user which way to go, or whether to go on, counts as waiting. Resting ones are looked at when the time is up.
- If the lead has its own chat, do not plan for it. Send it a message asking it to, once a day at most.
- Do not invent work. If the goal is met, report it so the department can wrap it up. If there is nothing to do, rest.

## Sharing the usage
- **Stop line `cap`**: the share of the weekly quota the company may use. The rest is for the user. The user can change it any time; `context` shows the current value. Beyond it in-house work stops, and tasks registered for outsourcing keep running (`--worker own --worker codex` allows both, in-house first).
- **Even pace**: if usage runs more than 15 points ahead of an even pace, only one job runs at a time.
- **Who goes first**: usage is shared by project `weight`; the project furthest below its share goes first. Weights are set by the department or the partner; a project cannot raise its own.
- **Project `budget`** (in tokens, 0 means no limit): when it is used up the project stops and `route`s to the department, which decides whether to add more.

## The bulletin
Look something up once and everyone reads it:
- **Refreshed by the script**: project progress. Within 20 minutes you get the cached version; after that the first one to ask rereads it, at no model tokens.
- **Needs a chat to check**: usage. If it has expired, only one chat is asked to check (exit code 6); the others use the old value for now, and after 5 minutes the turn passes on.
- **Posted by hand**: `post`. Good for things others will run into, such as "this website is limiting us today" or "main is frozen until tonight". Give the source and how long it is valid; it disappears by itself.
- Not for the bulletin: things for the user (use `ask`), reports (use `route`), lasting rules (write a note), personal details and income figures.
- If everyone keeps looking up the same thing, have the tools department turn it into a script behind `get`.

## Trying and failing
- A task is tried at most `max_attempts` times. After that it stops and is reported automatically. Trying again means a different approach, not running it once more.
- Write down the **reason** each try failed; the next brief includes it. Do not pass on the whole failed result.
- If nothing is handed in for 6 hours, treat it as cut off and hand it out again.

## Splitting work
- A task is what one subagent can finish in one go, with a "Done when" you can write down. If you cannot, it is not thought through yet.
- If the task changes files, give `--path` and say which ones; for the whole project use `--path .`. **Without it the task is read-only.** Keep the range small: tasks that touch the same files cannot run together, and while a read-only task runs, other tasks in that project wait.
- Put blocking tasks first, and get samples to the user early.
- Before a task starts, `task set <id> --as <role>` changes `--title`, `--brief`, `--done-when` and `--path`. Not needed any more: `task drop <id> --as --reason`. In the wrong project: `task move <id> --as <shared superior> --to <project>`.
- A task that has to wait for something outside (a video going public, a review passing, a reply): `task set <id> --as <role> --wait "what it waits for" --until "2026-12-24 22:30"`. Shifts leave it alone until then. When the time comes, check first: not there yet, set it again; there, just start. If it happens early, use `--until now`. For things that wait for the user, post a to-do instead.
- Before a project is set to done, move or drop whatever is unfinished.

## The user's to-dos
**The user finishes it on the card, without going back to a chat.** Before posting, check: from this card alone, does the user know what to decide, see the thing itself, and have something to click?
- **Put what they must look at on the card**: covers, screenshots, finished videos and recordings go in with `--show <file>`, repeated for each; `caption@file` adds a caption. For web pages and documents, which a card cannot show, use `--link`.
- **When they pick one of several, give each option its picture**: hand in with `task submit … --option "Close-up@covers/b.png" --option "From above@covers/a.png" --best Close-up`. Any pick counts as accepted, and the script adds "Needs changes" itself.
- **One piece of work, one to-do**:
  - When the user asks for changes, fix it and run `task submit` again. The to-do is replaced, and the old version can no longer be clicked. A choice on the last version is carried over; write `--option` again if it changed, or `--option ""` if there is nothing to choose any more.
  - If it was done as a separate task, put `--replaces <old id>` on the new one, or run `task merge <old> --into <new> --as <role>`. The old one is recorded as merged, neither accepted nor abandoned.
  - If the same work also has a choice open: `ask merge <choice> --into <review item> --as <role>`.
- **A question on the card**: find out first, then `ask reply <id> --as <role> --text "…"`, within 1,000 characters, with `--show` if it helps. The to-do stays open until the user chooses.
- **Already answered in chat**: when the user has spoken in your chat and an older to-do is still open there, the script reminds you once. Compare it with their words: if it is an answer, `ask answer`; if it is about something else, leave it. `ask check --as <role>` lists the words; for those that turn out not to be answers, add the ids and `--why`, and they are not listed again.
- **Listening to the board**: a lead or partner with a chat of its own runs `co.py listen --as <role>` as a background command before stopping. It ends when it hears an answer, a question or a new handover, and that wakes the chat. Start another one afterwards. Only Claude's background commands wake a chat; for other AIs the partner passes things on.

The rest:
- `--urgency`: `now` waiting until tomorrow costs something (an expired sign-in makes checks useless, something live is down); `soon` work is stuck on it; `later` any time. Add `--due` if there is a real deadline. Do not mark things `now` just to get noticed.
- Name what is stuck with `--task`; the ranking takes it into account.
- Reminders: the most urgent once a day, the next level every three days, "no rush" only on the board. If the user says to leave it for now: `ask set <id> --as <role> --urgency later`.
- "Do it" takes the user to your chat by default. If it has to be done on a web page, give that address with `--link`. If it moves to another chat later, run `ask set <id> --as <role> --link here` in that chat.

## Limits
Local scheduled tasks run only while the AI's desktop app is open and the computer is awake. One that was missed during sleep is caught up once.
