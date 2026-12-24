# The rule book

When the user comments on finished work, write it down once and follow it from then on. Each department has its own book. It is used only there and is not passed on to other departments. The company-wide book is kept by the partner, and every department follows it.

How it differs from notes: a **rule** says how the user wants the work to turn out (wording, visuals, sound, gameplay, controls). **Notes** hold project facts and known pitfalls. Security and permission belong to `boundaries.md` and are never recorded as rules.

## Who writes them

The department's recorder: a subagent, called only when there is something new, gone when done. `tick begin` and a department's `context` say which department has unsorted comments and how many. Start a subagent for it and have it run `co.py rule read <department>`. The partner's chat has a recorder too: use `partner`. The command prints the user's own words, the existing rules and how to record them. No recorder is called when there is nothing new, when the stop line is reached, or when the user has turned this off in Settings. Chats of private projects are not read; their lead records comments directly.

There is no need to wait for the recorder. When the user points out a problem in a chat, the project lead can record a rule for that project right away (`--at <project>`), or tell the department.

## How to write one

- `co.py rule add --as <recorder> --at <department> --makes <kind of work> --text "what to do" --bad "bad example" --good "good example" --quote "exact words" --source <chat id or to-do id>`
- `--quote` must be something the user actually said. The script checks it against that chat and sends it back if it is not there; quote very short messages whole. For what the user answered or asked on the board, `--source` is the to-do id; for answers given in a chat, the chat id. The same sentence counts once. For rules collected from older files add `--draft`: they take effect only after the user has reviewed them on the board.
- Starting out, or with a pile of older material: put the rules in one JSON file and run `rule load <file> --as <partner or department>`. They come in together as one to-do for the user to review.
- Record only what will matter again for the next piece of the same kind. One-off fixes, over once corrected (a button off centre, one missing word), are not rules; turn off any that got in.
- One rule covers one thing, in a sentence that someone without the background can check point by point. "Mind the quality" or "sound more professional" cannot be checked: give a bad and a good example.
- For comments on visuals, attach the picture the user was looking at with `--show "caption@image"`.
- Reuse the existing names for kinds of work. The last line of `co.py rule list <department>` shows them. If the same sort of text has different requirements in different places, make two kinds, such as "video captions" and "fan posts".
- For rules that say the same thing use `rule merge <old> --into <new>`; for outdated ones `rule off --why`; to reword, `rule set`. Only the user can reword or turn off a rule the user wrote; a rule the user adopted goes back for review once reworded and takes effect when the user agrees again. A department, a project and the whole company can each have at most 40 rules, including those waiting for review.

## When a rule counts

| State | How it gets there | For whoever does the work |
|---|---|---|
| Must follow | the user said it twice (`rule hit`), said it should always be so (`--always`), or adopted, added or edited it on the board | follow every one; work that has not been checked against it cannot go to the user or be accepted |
| For reference | said once | follow it when in doubt; the review does not check it |
| To review | collected from older material | not sent out yet |
| Off | outdated, merged, or turned off by the user | not sent out, kept on record; it comes back only if the user mentions it again afterwards |

When the user has seen a rule marked "To review" and says in a chat that it is fine, that chat records it: `rule on <id> --quote "exact words" --source <chat id>`.

If two rules contradict each other, or it is unclear what the user meant, post a multiple-choice to-do instead of guessing. If two departments have much the same rule, `rule up <id>` asks the user whether the whole company should follow it.

## Handing out and accepting work

1. Say what kind of work is being delivered: `task add … --makes "video captions,cover"`, or "none" if nothing is delivered. Work with pictures or video attached for the user is never "none". The brief then carries only the rules for those kinds.
2. Whoever did the work checks it against the rules before handing it in.
3. Someone who did not do the work looks at the result and records each rule: `co.py task check <task> --as <reviewer> --rule "R003 what you saw" --rule "R007 what you saw"`. For a rule that was broken, write `--bad "R004 what is wrong"`, and check again after the fix.
4. Work the user will look at needs a complete check before `task submit`; work a reviewer accepts needs one before `accept`. The script enforces this.

## Fewer confirmations

When the same kind of work passes three times in a row without a comment from the user, the script asks whether a reviewer should accept it from now on. Once the user agrees, that kind of work is no longer shown to them. Once a comment from the user is recorded as a rule, or a piece of work is sent back, the confirmation returns. Publishing, payments, sign-ins and personal information are never included and always follow `boundaries.md`.

The user can edit, turn off and add rules on the board's Memory page. Changes take effect right away. Work that has not been accepted is checked against the new version, even if it was checked before.
