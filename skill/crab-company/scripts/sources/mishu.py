# -*- coding: utf-8 -*-
"""从 Mishu（github.com/T0nyN1/Mishu-skill）读目标进度，只读。没装就什么都不返回。登记项目时写 --src mishu:G01。"""
import contextlib
import json
import os
import re
import sys
from pathlib import Path

import co
from lang import _


def goal_flow(f):
    """mishu 目标文件里的里程碑和行动。"""
    txt, out = f.read_text("utf-8"), []
    for m in re.finditer(r"^\s*- \{id: (M\d+), title: (.*?), weight:.*?status: (\w+)\}", txt, re.M):
        st = []
        for x in re.finditer(r"^- \[(.)\] T\d+ (.*)$", txt, re.M):
            bits = [b.strip() for b in x.group(2).split(" · ")]
            if m.group(1) in bits[1:]:
                due = next((b[4:] for b in bits if b.startswith("due:")), "")
                st.append({"l": bits[0], "s": {"x": "done", "-": "skip", " ": "todo"}.get(x.group(1), "doing"), "who": "", "do": "", "note": _("截止 {}", due) if due else "", "lane": None, "t": ""})
        out.append({"name": m.group(2), "steps": st or [{"l": m.group(2), "s": {"done": "done", "active": "doing"}.get(m.group(3), "todo"), "who": "", "do": "", "note": "", "lane": None, "t": ""}]})
    return out


def vault():
    """Mishu 的目标放在哪：环境变量，或者它自己的设置文件。"""
    f = Path(os.environ.get("MISHU_CONFIG") or "~/.config/mishu/config.json").expanduser()
    with contextlib.suppress(OSError, ValueError):
        return os.environ.get("MISHU_VAULT") or next((v for k, v in json.loads(f.read_text("utf-8")).items() if "vault" in k and isinstance(v, str)), "")
    return os.environ.get("MISHU_VAULT", "")


def read():
    f = Path("~/.claude/skills/mishu/scripts/mishu.py").expanduser()
    try:
        d = json.loads(co.sh([sys.executable, str(f), "status", "--json"]) or "[]")
    except ValueError:
        return {}
    out = {"mishu:" + g["gid"]: {"state": g["status"], "next": g.get("next", ""), "pct": round(g.get("progress", 0) * 100), "stale": g.get("stale_days")}
           for g in d}
    for x in (Path(vault()).expanduser() / "goals").glob("G*.md") if vault() else []:
        k = "mishu:" + x.name.split("-")[0]
        if k in out:
            with contextlib.suppress(OSError):
                out[k]["flow"] = goal_flow(x)
    return out
