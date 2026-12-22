# From idea to closing

## 1. Register
Three things are enough: **what it is, what result the user wants, which folder it goes in**. Skip what you can work out.
`project add --as <department> --id --name --goal --dir`. If it has no folder yet, use `--here` instead of `--dir` to create it inside `CrabProjects`. For money, résumés, school or personal records add `--private`, so the content stays away from outside AI. If you forgot: `project set <id> --as <department> --private`. To allow it again the user has to say so: `--share --quote "their words"`.

Registering attaches the skills of the company and the department automatically. If there are none, see whether `skill find` has a match (`skills.md`).

**Icon and cover on the board.** By default the company looks for existing pictures in the project folder: at the top level and in `release`, `public`, `assets`, `static`, `build` and `docs`. A file name with icon, logo or favicon becomes the icon; one with cover, banner or poster becomes the cover; the latest wins. If there is none, the board uses letters in its own language: on the English board, the initials of the project name, or of the project id if the name is not in English; on the Chinese board, the first Chinese character in the name, or in the goal if the name has none. Each project has a different colour. No two icons are the same, and one picture serves only one project. If it picked the wrong one, or the user wants another: `project set <id> --as <project or above> --icon <picture> --cover <picture>`. The icon can also be one or two characters or an emoji (Chinese characters are used on the Chinese board only), and the cover a colour (`#2f6be4`); `auto` goes back to looking for one, `none` uses no picture. The originals are not touched; the board keeps a small copy.

## 2. Feasibility (the department hires a researcher and does not look into it itself; all five are needed for approval)

| Item | Question | If it fails |
|---|---|---|
| `--novelty` | Has it been done, how far, where is the gap? Search for the latest and write the search date | No gap: turn it down with `dissolve` |
| `--resources` | Are computing power, data, accounts and permissions there? | No: `--need "one sentence"` asks the user to pick "I can provide it / Put it on hold / I cannot provide it, close it" |
| `--judge` | **Who judges the result**: `machine` a program can check it; `reviewer` an independent reviewer; `user` only the user can tell | See below |
| `--stop` | When do we stop? **Written before any results exist, never changed afterwards** | |
| `--size` | `solo` the lead alone; `split` plus a few staff; `teams` split into teams | When unsure pick the smaller one, it can grow |

**Who judges decides how far it can run by itself:**
- `machine` (Lean proofs, tests, certificates that can be recomputed): let it try, the machine catches mistakes.
- `reviewer`: the one who does it and the one who checks it are different. For important conclusions get another AI to verify independently; give it the specification, not the answer.
- `user` (art style, game feel): **make one small sample first and go on only after the user accepts it**. Producing in bulk before that wastes the quota.

For mixed projects set it per task with `task add --judge`.

## 3. Approve
`project approve --as <department>`, then `chat open <project> --as <department>` to open the lead's chat (skip it if the user does not want one; until it is open a subagent acts as the lead, so the work does not wait). A to-do "Let the company keep working on it by itself?" appears, and it runs by itself only after the user says so. Then hand the user's own words to the lead with `project tell`; the lead splits the work and writes the first tasks, not the department. The project folder should at least say what it is, where it stands, who may change which files, and the rules.

## 4. Close and wrap up
**The department head does this; the partner only assigns it.** The partner sends a subagent as the department head (or a message, if the department has its own chat), passes on the project id and the user's exact words, has it run `co.py flow close --as <department>` first (it opens by saying who it is, then prints this section), and gets one line back. Projects in different departments go to different heads. The script and the guard block these commands for any other role. The department head goes through:

1. **Stop**: anyone can suggest it with `route --scope project`; the department decides: `project dissolve --as <department> --reason --source`. Check the reason against the stop condition written at approval. This only stops the work and touches no files, so there is no need to wait for the user.
2. **Look**: `project close <id> --as <department> --look`. It changes nothing and lists how big the folder is, whether it can be moved, and what an archive would include and leave out.
3. **Ask**: if the user did not say how to wrap it up, boil step 2 down to a choice: which folder, how big, and whether finished videos or installers are among the things left out. A department that cannot reach the user writes the question and hands it to the partner.
4. **Do**: run `project close` the way the user chose, then look at the pack and the Trash.
5. **Report**: one line with where the pack is, its size, whether the original folder is in the Trash, and anything stuck.

The user decides what happens to the files. If it was stopped without the user's words, the board shows four choices; use `--how` for the one you suggest:

| The user picks | When | What the script does |
|---|---|---|
| Archive `pack` | It is finished and the source may be needed again | Removes the project team; packs the folder into `CrabProjects/archive/` and reads it back to check it is complete; moves the original folder to the Trash. Only one line stays, at the bottom of the projects page |
| Give up `drop` | It is definitely not wanted | Removes the project team; moves the local folder to the Trash; leaves no card on the board; its chats count as deletable at once, with no handover |
| Take out `keep` | The user will run it themselves, or the files are still in use | It leaves the board. Files and chats stay as they are |
| Keep going | Worth another try | The project, team, tasks and auto-run switch all come back. The lead first works out what to do differently |

- If the user has told you how to wrap it up, do it in one step: `project dissolve <id> --as <department> --reason … --how pack|drop|keep --quote "their words"`. For a project closed earlier and never wrapped up: `project close <id> --as <department> --how … --quote …`.
- **"We are not doing this any more" does not mean "delete it".** If the user did not say whether to archive or give up, ask, and name the folder and its size. For several at once, list them; each one has to be named.
- Check the `--look` list before packing: big files that git ignores (rendered video, models) are left out. Name the ones to keep with `--keep-file <relative path>`. A commit history over 100 MB is reduced to a list; use `--keep-file .git` to keep all of it. In a folder without git nothing tells results from source, so everything is packed: look for the big things first, such as rendered frames and old drafts, and once the user agrees leave them out with `--skip-file <relative path>`.
- Check before moving: does another project use material from this folder? Does it have scheduled tasks? If so, ask the user to stop them. Anything already published stays online, and nothing is taken down for the user.
- The script only ever moves things to the Trash. **Emptying the Trash is always the user's job.** If the folder holds another project or the company ledger, or has worktrees elsewhere, the script leaves it alone; follow its message first.
- Needed again: `project restore <id> --as <department> --quote "their words"`. An archived one is unpacked where it was; for one that was given up, ask the user to put it back from the Trash first.
