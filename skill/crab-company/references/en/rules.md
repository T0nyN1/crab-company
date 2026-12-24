# The rule book

A department's book holds the user's taste, for every project in the department to draw on. It is used only there and is not passed on to other departments. The company-wide book holds experience that is useful in any department, and is kept by the partner.

## What a department records

Record something only if all three hold. When in doubt, leave it out:

1. **It is about taste**: art style, colour, type, composition, interface design, tone of writing, storytelling, naming, sound, camera work and pacing. Features, gameplay, numbers, factual corrections, bug fixes and credits are not recorded. Security and permission belong to `boundaries.md`.
2. **It would help any project in the department.** If it holds for one project only, do not record it, however strongly the user put it. That is the project's own requirement and goes into its tasks. The script refuses rules attached to a project and rules that name one. A test: strip away this project's theme and material and apply it to two other projects in the department. Record it only if it still guides a choice.
3. **It states the standard, not this one answer.**

| The user says | Record |
|---|---|
| Use Source Han Sans for the title | Title lettering should stand out, look good and suit the picture |
| This tooltip grabs too much attention, move it to the corner | Secondary information does not compete with the main picture |
| Make the hero's scarf red | Nothing: it concerns one project |
| Level three is too hard, halve the enemy's health | Nothing: it is not about taste |

## What the company records

Only what is useful in any department. There are three kinds; say which with `rule add --at partner --about`:

| `--about` | What it holds | Example | Where it is used |
|---|---|---|---|
| `pick`, project preferences | which types the projects fall into, what matters when choosing one, which types tend to be stopped | Prefers small tools that are useful right away | when suggesting or registering a project, for reference; printed in the `context` of the partner and departments |
| `run`, ways of working | whether to start with a sample, how many options to offer, when to ask the user, how to wrap up | Show a sample first, then finish it once the direction is agreed | followed by project leads when planning work; finished work is not checked against it |
| `all`, shared standards | what any piece of work in any department must meet | Public text is written in a formal register | written into every task brief and checked before delivery |

- A test: give it to a department that makes content and one that writes code. Record it for the company only if both can act on it. Rules for one kind of work, such as covers, captions or interfaces, stay with each department even if several have mentioned the same thing; the script refuses rules that name a kind of work.
- Project preferences can be drawn from the project list: `--projects <id,id,id>` takes the place of a quote, with at least 3 projects, not counting private ones. Describe the type, name no project, and do not guess why the user stopped something. They are for reference only and never become must-follow.
- When a department's recorder hears the user say how projects should be run, and it would hold in other departments too, it can record that for the company directly (`--at partner --about run`).

## Who writes them

The department's recorder: a subagent, called only when there is something new, gone when done. `tick begin` and a department's `context` say which department has unsorted comments and how many. Start a subagent for it and have it run `co.py rule read <department>`. The partner's chat has a recorder too: use `partner`. The command prints the user's own words, the existing rules and how to record them; for the company it also lists the projects. No recorder is called when there is nothing new, when the stop line is reached, or when the user has turned this off in Settings. Chats of private projects are not read; their lead records comments directly.

There is no need to wait for the recorder. When the user states a general preference in a chat, the project lead tells the department, and the department records it.

## How to write one

- `co.py rule add --as <recorder> --at <department> --makes <kind of work> --text "what matters and which way to lean" --bad "what falls short" --good "what meets it" --quote "exact words" --source <chat id or to-do id>`
- `--quote` must be something the user actually said. The script checks it against that chat and sends it back if it is not there; quote very short messages whole. For what the user answered or asked on the board, `--source` is the to-do id; for answers given in a chat, the chat id. The same sentence counts once. For rules collected from older files add `--draft`: they take effect only after the user has reviewed them on the board.
- Starting out, or with a pile of older material: put the rules in one JSON file and run `rule load <file> --as <partner or department>`. They come in together as one to-do for the user to review. If the user wants the whole set redone, add `--fresh`: for the books named in the file it removes the current rules first, except those the user wrote, adopted or turned off, and lists the ones that were already in use.
- A different occasion but the same standard counts as another mention (`rule hit`), not a new rule.
- One sentence each, clear about which way to lean even to someone without the background. "Mind the quality" says nothing. Word the bad and good examples as standards too, without a project's name, material or figures.
- For comments on visuals, attach the picture the user was looking at with `--show "caption@image"`.
- Reuse the existing names for kinds of work. The last line of `co.py rule list <department>` shows them. If the same sort of text has different requirements in different places, make two kinds, such as "video captions" and "fan posts".
- For rules that state the same standard use `rule merge <old> --into <new>`; reword those that are too specific with `rule set`; turn off outdated ones with `rule off --why`. Only the user can reword or turn off a rule the user wrote; a rule the user adopted goes back for review once reworded and takes effect when the user agrees again. Each department and the whole company can have at most 20 rules, including those waiting for review.

## When a rule counts

| State | How it gets there | For whoever does the work |
|---|---|---|
| Must follow | the user mentioned the same standard twice (`rule hit`), said it should always be so (`--always`), or adopted, added or edited it on the board | meet every one, in whatever way suits the project; work that has not been checked against it cannot go to the user or be accepted |
| For reference | said once | lean this way when in doubt; the review does not check it |
| To review | collected from older material | not sent out yet |
| Off | outdated, merged, or turned off by the user | not sent out, kept on record; it comes back only if the user mentions it again afterwards |

When the user has seen a rule marked "To review" and says in a chat that it is fine, that chat records it: `rule on <id> --quote "exact words" --source <chat id>`.

If two rules contradict each other, or it is unclear what the user meant, post a multiple-choice to-do instead of guessing. If two departments have much the same rule, first see whether it concerns one kind of work. If so, each keeps its own. If it holds for any work, `rule up <id>` asks the user whether to make it a shared standard of the whole company.

## Handing out and accepting work

1. Say what kind of work is being delivered: `task add … --makes "video captions,cover"`, or "none" if nothing is delivered. Work with pictures or video attached for the user is never "none". The brief then carries only the rules for those kinds.
2. Whoever did the work checks it against the rules before handing it in.
3. Someone who did not do the work looks at the result and records each rule: `co.py task check <task> --as <reviewer> --rule "R003 what you saw" --rule "R007 what you saw"`. For a rule that was broken, write `--bad "R004 what is wrong"`, and check again after the fix.
4. Work the user will look at needs a complete check before `task submit`; work a reviewer accepts needs one before `accept`. The script enforces this.

## Fewer confirmations

When the same kind of work passes three times in a row without a comment from the user, the script asks whether a reviewer should accept it from now on. Once the user agrees, that kind of work is no longer shown to them. Once a comment from the user is recorded as a rule, or a piece of work is sent back, the confirmation returns. Publishing, payments, sign-ins and personal information are never included and always follow `boundaries.md`.

The user can edit, turn off and add rules on the board's Memory page. Changes take effect right away. Work that has not been accepted is checked against the new version, even if it was checked before.
