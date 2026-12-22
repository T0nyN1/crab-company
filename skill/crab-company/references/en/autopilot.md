# Auto-run

## Principle
While there is quota and something to do, keep going and do not stop to ask. Only three things stop it: the stop line, no work left, or a next step that really needs the user (put it on the board and move on to something else).

## A shift
1. `co.py get usage`. On exit code 6, look it up once the way it prints: Claude uses the desktop app's built-in `get_usage` tool, takes "Weekly · all models" and runs `co.py usage --used <percent> --resets <reset time>`; ChatGPT runs `co.py usage --check`. If you cannot look it up yourself, ask the user to run `/usage` and tell you. If you cannot get it, do not hand out work automatically.
2. `co.py tick begin`. On exit code 5, stop: auto-run is off or someone else is on shift. It lists the work for this round. Projects with nothing to do get a task called "work out the next step" (see "Out of work").
3. `co.py sync`, then look at open reports. For the ones a department decides, send a subagent to act as the department and record `issue … --decision`.
4. **Call the leads** on the `co.py next` list, one per project, together where possible. The shift only calls people and shares out quota. It does not assign staff and does not look at the results. Do what the line under each entry says:
   - The lead has no chat of its own: send a subagent as the lead and let it run `project brief <project> --task …`.
   - The lead has its own chat: send it a message asking it to run that.
   - Run by another AI: run the `co.py call <project>` it prints in the background. An AI that is on its own shift is not listed.
   - Not approved yet: hire a researcher (a subagent) and let it start and hand in the task itself.
5. A lead comes back with four lines: what got done, where it stopped, what waits for the user, what a manager must decide. Do not check the first two, the ledger has them; see that the last two are posted. If it says it has nobody to review, call someone for it with the exact words it gives you. Do not review it yourself.
6. When everyone on the list has been called and `tick begin` said old chats still need handing over, run `co.py chat next` once, see `chats.md`. Go back to step 1. Check usage in every round.
7. Wrap up: run `co.py nag`. If it prints something, send one PushNotification that sums it up in a sentence. Then `co.py tick end --note "what was done, where it stopped"`.

When the shift chat is past half its context, hand over and stop. The next one continues from the ledger, not from chat history.

## A round inside the project group
The lead follows `project brief`, and none of it leaves the group:
1. **Split**: turn handovers into tasks first, then answer with `project tell … --done`.
2. **Do**: `task start <id>`, send a subagent as staff and let it run `task brief <id>` itself (the goal, limits, earlier rejections and notes are all in there). When it returns: `task submit --summary --source --tokens <subagent usage>`. For tasks marked "outsourced", run the `co.py run …` it gives in the background, so you do not sit waiting.
3. **Review**: the lead reviews what staff did; what the lead did goes to the group's reviewer (if there is none, `hire --level staff`; a one-person project may hire one too). Check it against "Done when", run the check command if there is one, then `task review <id> --as <reviewer> accept --evidence …`.
4. **Report**: progress goes into `project set --note`, questions for the user into `ask add`, anything beyond the project into `route`.

## Work the user asks for in person
If they tell the partner, the partner hands it over with `project tell` and calls the lead. If they tell the project's own chat, the lead registers it directly.
- In a project without auto-run, **only what the user said to start gets done**. Tasks registered earlier that the user has not mentioned show "waits for the user's go-ahead" in `project brief`; do not do them along the way. When the user says "start T006", hand over those words, or use `project brief <project> --task T006`.
- Auto-run does not need to be on: after the lead's `task add`, use `task start <id> --manual`, and `run codex <id> --manual` for outside AI. Without `--manual` it exits with 5 because auto-run is off. Review works as usual, and nobody accepts their own work.

## Out of work
When a project is on auto-run and has no open tasks, `tick begin` gives its lead a task to work out the next step and split it up. Projects that are still ideas go to the department for a feasibility check.
- A handover without an answer also brings up this task: split it first, then answer each one.
- Only the ledger counts as a result: tasks registered, a to-do posted, a report sent, a rest period set, or the project approved or closed. One of the five is needed. "I thought about it" is sent back.
- The script reviews this task itself, no reviewer needed. After it is handed in, go back to step 1 and the new tasks appear.
- Projects already waiting for the user or a manager are not asked again. Resting ones (`project set --rest <days> --reason`) are looked at when the time is up.
- If the lead has its own chat, do not plan for it. Send it a message asking it to, once a day at most.
- Do not invent work. If the goal is met, report it and wrap up. If there is nothing to do, rest.

## Sharing the usage
- **Stop line `cap`**: the share of the weekly quota the company may use. The rest is for the user's other work. The user can change it any time; `context` shows the current value. Beyond it in-house work stops, and tasks registered for outsourcing keep running (`--worker own --worker codex` allows both, in-house first).
- **Even pace**: if usage runs more than 15 points ahead of an even pace, only one job runs at a time.
- **Who goes first**: usage is shared by project `weight`. The project furthest below its share gets the next job. Weights are set by the department or the partner; a project cannot raise its own.
- **Project `budget`** (in tokens, 0 means no limit): when it is used up the project stops and `route`s to the department, which decides whether to add more.

## The bulletin
Ten chats looking up the same thing cost ten times the tokens. The bulletin looks once and everyone reads:
- **Refreshed by the script**: project progress. Within 20 minutes you get the cached version; after that the first one to ask rereads it, at no model tokens.
- **Needs a chat to check**: usage. If it is fresh you get it. If it has expired, only one chat is asked to check (exit code 6); the others use the old value for now, and after 5 minutes the turn passes on.
- **Posted by hand**: `post`. Good for "this website is limiting us today", "main is frozen until tonight" or "that interface was renamed": things others will run into. Give the source and how long it is valid; it disappears by itself.
- Not for the bulletin: things for the user (use `ask`), reports (use `route`), lasting rules (write a note), personal details and income figures.
- If everyone keeps looking up the same thing, have the tools department turn it into a script behind `get`.

## Trying and failing
- A task is tried at most `max_attempts` times. After that it stops and is reported automatically. Trying again means a different approach, not running it once more.
- Write down why each try failed; the next brief includes it. Pass on the **reason**, not the whole failed result.
- If nothing is handed in for 6 hours, treat it as cut off and hand it out again.

## Splitting work
- Drop old tasks that no longer fit with `task drop <id> --as --reason`.
- Move a task that sits in the wrong project with `task move <id> --as <shared superior> --to <project>`. Before a project is set to done, move or drop whatever is unfinished.
- A task is what one subagent can finish in one go, with a "Done when" you can write down. If you cannot, it is not thought through yet.
- If the task changes files, give `--path` and say which ones; for the whole project use `--path .`. **Without it the task is read-only**, and the brief says that no files may change.
- Keep the range small: tasks that touch the same files cannot run together, and while a read-only task runs, other tasks in that project wait.
- Wrong or missing? Before a task starts, `task set <id> --as <role>` changes `--title`, `--brief`, `--done-when` and `--path`. No need to drop it and start over.
- Put blocking tasks first, and get samples to the user early.

## The user's to-dos
- `--urgency`: `now` waiting until tomorrow costs something (an expired sign-in makes checks useless, something live is down); `soon` work is stuck on it; `later` any time. Add `--due` if there is a real deadline. Do not mark things `now` just to get noticed.
- Name what is stuck with `--task`; the ranking takes it into account.
- Reminders: the most urgent once a day, the next level every three days, "no rush" only on the board. If the user says to leave it for now: `ask set <id> --as <role> --urgency later`.
- "Do it" takes the user to your chat by default. If it has to be done on a web page, give that address with `--link`. If it moves to another chat later, run `ask set <id> --as <role> --link here` in that chat.

## Limits
Local scheduled tasks run only while the AI's desktop app is open and the computer is awake. One that was missed during sleep is caught up once.
