# From idea to closing

## 1. Register
**The department head starts projects.** When the user tells the partner, the partner asks the three things below, then sends a subagent as the department head (or a message, if the department has its own chat) and has it run `co.py flow new --as <department>` first and take it from there.

**Requests made with “Add” on the board** (`M…`, with a type and a description): the user's words are the request. Follow the type, do not ask back what you can work out, and put anything you cannot do without on the board as a choice with `ask add`. The partner hires new departments. When it is set up, run `co.py heard <id> --note "what was set up, and under which department"`; only then does the request leave the board.

A **tool team** is a project too, registered and approved the same way. It keeps doing one kind of job for other projects, such as uploading every video. Say in `--goal` whom it serves and with what; for feasibility, check whether an existing tool could do it instead; as the stop condition, say how long it may go unused before it is closed. When other projects have that kind of work, the tool team's own department hands it over with `project tell`; other departments go through the partner. No project does its own version.

Ask the user three things: **what it is, what result they want, which folder it goes in**. Skip what you can work out. `flow new` prints the user's project preferences and ways of working. Compare against them when suggesting a project or writing the feasibility check, and if a project does not match, say why it is still worth doing. Never use a preference to hold back something the user has asked for.
`project add --as <department> --id --name --goal --dir`. If it has no folder yet, use `--here` instead of `--dir` to create it inside `CrabProjects`. For money, résumés, school or personal records add `--private`, so the content stays away from outside AI. If you forgot: `project set <id> --as <department> --private`; to allow it again the user has to say so: `--share --quote "their words"`.

Registering attaches the skills of the company and the department automatically. If there are none, see whether `skill find` has a match (`skills.md`).

**Icon and cover** are found automatically: at the top level of the project folder and in `release`, `public`, `assets`, `static`, `build` and `docs`, a file name with icon, logo or favicon becomes the icon, one with cover, banner or poster becomes the cover, and the latest wins. Without an icon the board uses letters (Chinese characters on the Chinese board). No two projects share a colour or an icon. To change them: `project set <id> --as <project or above> --icon <picture> --cover <picture>`. The icon can also be one or two characters or an emoji (Chinese characters on the Chinese board only), and the cover a colour (`#2f6be4`); `auto` goes back to looking for one, `none` uses no picture. The originals are not touched; the board keeps a small copy.

## 2. Feasibility (the department hires a researcher and does not look into it itself; all five are needed for approval)

| Item | Question | If it fails |
|---|---|---|
| `--novelty` | Has it been done, how far, where is the gap? Search for the latest and write the search date | No gap: turn it down with `dissolve` |
| `--resources` | Are computing power, data, accounts and permissions there? | No: `--need "one sentence"` asks the user to pick "I can provide it / Put it on hold / I cannot provide it, close it" |
| `--judge` | **Who judges the result**: `machine` a program; `reviewer` an independent reviewer; `user` only the user can tell | See below |
| `--stop` | When do we stop? **Written before any results exist, never changed afterwards** | |
| `--size` | `solo` the lead alone; `split` plus a few staff; `teams` split into teams | When unsure pick the smaller one, it can grow |

Record them with `project check <id> --as <department>`, in several goes if you like.

**Who judges decides how far it can run by itself:**
- `machine` (Lean proofs, tests, certificates that can be recomputed): let it try.
- `reviewer`: the one who does it and the one who checks it are different. For important conclusions get another AI to verify independently; give it the specification, not the answer.
- `user` (art style, game feel): **make one small sample first and go on only after the user accepts it**.

For mixed projects set it per task with `task add --judge`.

## 3. Approve
1. `project approve --as <department>`. From then on it keeps going by itself. If the user does not want that: `project set <project> --as <department> --auto off --quote "their words"`.
2. `chat open <project> --as <department>` opens the lead's chat (skip it if the user does not want one). Until it is open a subagent acts as the lead, so the work does not wait.
3. Hand the user's own words to the lead with `project tell`. The lead splits the work and writes the first tasks, not the department.

When work on a new version starts, the lead runs `project set <project> --as <project> --ver v2 --ver-title "what this version is about"`. The board then shows progress version by version, and what earlier versions finished stays there.

The project folder should at least say what it is, where it stands, who may change which files, and the rules.

## 4. Close and wrap up
**The department head does this; the partner only assigns it.** The partner sends a subagent as the department head (or a message, if the department has its own chat), passes on the project id and the user's exact words, has it run `co.py flow close --as <department>` first, and gets one line back. Projects in different departments go to different heads. These commands are blocked for any other role. The department head goes through:

1. **Stop**: anyone can suggest it with `route --scope project`; the department decides: `project dissolve --as <department> --reason --source`. Check the reason against the stop condition written at approval. This only stops the work and touches no files; no need to wait for the user.
2. **Look**: `project close <id> --as <department> --look`. It changes nothing and lists how big the folder is, whether it can be moved, and what an archive would include and leave out.
3. **Ask**: if the user did not say how to wrap it up, boil what you saw down to a choice: which folder, how big, and whether finished videos or installers are among the things left out. A department that cannot reach the user writes the question and hands it to the partner.
4. **Do**: run `project close` the way the user chose, then look at the pack and the Trash.
5. **Report**: one line with where the pack is, its size, whether the original folder is in the Trash, and anything stuck.

The user decides what happens to the files. If it was stopped without the user's words, the board shows four choices; use `--how` for the one you suggest:

| The user picks | When | What the script does |
|---|---|---|
| Archive `pack` | It is finished and the source may be needed again | Removes the project team; packs the folder into `CrabProjects/archive/` and reads it back to check it is complete; moves the original folder to the Trash. Only one line stays, at the bottom of the projects page |
| Give up `drop` | It is definitely not wanted | Removes the project team; moves the local folder to the Trash; leaves no card on the board; its chats count as deletable at once, with no handover |
| Take out `keep` | The user will run it themselves, or the files are still in use | It leaves the board. Files and chats stay as they are |
| Keep going | Worth another try | The project, team, tasks and auto-run switch all come back. The lead first works out what to do differently |

- If the user has told you how to wrap it up, do it in one step: `project dissolve <id> --as <department> --reason … --how pack|drop|keep --quote "their words"`. For a project already closed but not wrapped up: `project close <id> --as <department> --how … --quote …`.
- **"We are not doing this any more" does not mean "delete it".** If the user did not say whether to archive or give up, ask, and name the folder and its size. For several at once, list them; each one has to be named.
- Check the `--look` list before packing: big files that git ignores (rendered video, models) are left out. Name the ones to keep with `--keep-file <relative path>`. A commit history over 100 MB is reduced to a list; use `--keep-file .git` to keep all of it. A folder without git is packed whole: once the user agrees, leave out big things such as rendered frames and old drafts with `--skip-file <relative path>`.
- Check before moving: does another project use material from this folder? Does it have scheduled tasks? If so, ask the user to stop them. Anything already published stays online, and nothing is taken down for the user.
- The script only ever moves things to the Trash. **Emptying the Trash is always the user's job.** If the folder holds another project or the company ledger, or has worktrees elsewhere, the script leaves it alone; follow its message first.
- Needed again: `project restore <id> --as <department> --quote "their words"`. An archived one is unpacked where it was; for one that was given up, ask the user to put it back from the Trash first.
