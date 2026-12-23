# Showing progress from another tool

The board only reads progress from a source. Details open on the board's own project page, never in the other tool. Projects work without a source: the board shows the tasks the company handed out and the day the folder was last touched. If a project already tracks its progress in another tool, connect it and nobody has to write it down twice.

## Built in
- **Mishu** (github.com/T0nyN1/Mishu-skill): register the project with `--src mishu:G01`.

## Adding your own
Put a Python file in `CrabProjects/company/sources/` with a `read()` function that is **read-only** and returns a dictionary. `co.py sync` calls it. If it fails, it says which file and what error, and the other sources still work. The file runs directly on the user's computer, so only put in what you wrote or have read.

```python
# CrabProjects/company/sources/todo.py
from pathlib import Path


def read():
    out = {}
    for f in Path("~/projects").expanduser().glob("*/TODO.md"):
        lines = [x[6:] for x in f.read_text("utf-8").splitlines() if x.startswith("- [ ] ")]
        out["todo:" + f.parent.name] = {"next": lines[0] if lines else ""}
    return out
```

The key is "source:id". Match it when registering with `--src todo:cat`, or for an existing project with `project set cat --as <department> --src todo:cat`. All of these values are optional:

| Key | Meaning |
|---|---|
| `next` | the next step, one sentence |
| `next_s` | `wait` means it is waiting for the user's OK; it shows up under To-dos |
| `ver` | version, shown before the next step |
| `last` | the last day something moved, `2026-01-31` |
| `pct` or `steps` | percent done; or `{"done": 3, "all": 8}` |
| `bugs` | `{"P0": 1}`; a P0 marks the project "Serious problem" |
| `vers` | every version, oldest first: `[{"ver": "v1", "title": "what it is about", "start": "2026-01-02 09:00", "end": "2026-01-20 18:00", "flow": […]}]`, with `flow` written as below. The Progress tab lets the user pick a version; `ver` is the current one |
| `flow` | steps on the project page: `[{"name": "Stage", "steps": [{"l": "Step", "s": "done", "who": "", "do": "", "note": "", "lane": null, "t": ""}]}]`, where `s` is `done` `doing` `todo` `wait` `skip` |
| `ops` | things to look after once it is live: `[["Name", "warn", "one sentence"]]`, the second value is `warn` or `bad` |
| `fb` | open feedback: `[{"bug": true, "sev": "P0", "text": "…", "t": "2026-01-31"}]` |
