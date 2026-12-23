# 让看板读到别的工具里的进度

看板只从来源读进度，详情都在看板自己的项目页里看，不会跳到别的工具。没有接来源的项目也能用：看板显示公司派的活，和文件夹最近哪天动过。项目已经在别的工具里记进度的，接一下就不用记两遍。

## 自带的
- **Mishu**（github.com/T0nyN1/Mishu-skill）：登记项目时写 `--src mishu:G01`。

## 自己加一个
在 `CrabProjects/company/sources/` 放一个 Python 文件，里面写一个 `read()`，**只读**，返回一个字典。`co.py sync` 会调用它，跑不起来会说是哪个文件、什么错，不影响别的来源。这个文件会在用户电脑上直接运行，只放自己写的或看过的。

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

键是「来源:编号」，登记项目时用 `--src todo:cat` 对上，已经登记的用 `project set cat --as <部门> --src todo:cat`。值里这几样都可以不写：

| 键 | 是什么 |
|---|---|
| `next` | 下一步，一句话 |
| `next_s` | 写 `wait` 表示停在等用户确认，会进待办页 |
| `ver` | 版本号，显示在下一步前面 |
| `last` | 最近一次有进展的日期，`2026-01-31` |
| `pct` 或 `steps` | 做了百分之几；或 `{"done": 3, "all": 8}` |
| `bugs` | `{"P0": 1}`，有 P0 会标成「有严重问题」 |
| `vers` | 各个版本，早的在前：`[{"ver": "v1", "title": "做什么", "start": "2026-01-02 09:00", "end": "2026-01-20 18:00", "flow": […]}]`，`flow` 和下面的写法一样。进度页能选版本，`ver` 是现在这一版 |
| `flow` | 详情页的步骤：`[{"name": "阶段", "steps": [{"l": "步骤", "s": "done", "who": "", "do": "", "note": "", "lane": null, "t": ""}]}]`，`s` 用 `done` `doing` `todo` `wait` `skip` |
| `ops` | 上线以后一直要管的事：`[["名称", "warn", "一句话"]]`，第二格用 `warn` 或 `bad` |
| `fb` | 没解决的反馈：`[{"bug": true, "sev": "P0", "text": "…", "t": "2026-01-31"}]` |
