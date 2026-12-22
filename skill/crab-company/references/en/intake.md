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
`project approve --as <department>`. A to-do "Let the company keep working on it by itself?" appears, and it runs by itself only after the user says so. Then hand the user's own words to the lead with `project tell`; the lead splits the work and writes the first tasks, not the department. The project folder should at least say what it is, where it stands, who may change which files, and the rules.

## 4. Close
Anyone can suggest it with `route --scope project`; the department decides: `project dissolve --as <department> --reason --source`.
- Check the reason against the stop condition written at approval.
- Closing means stopping and archiving. **No files and no chats are deleted.** Only the user deletes those.
- There is no need to wait for the user. The board shows "Archive it / Keep it and try again". If the user keeps it, the project, team, tasks and auto-run switch all come back, but old tasks wait: the lead first works out what to do differently.
