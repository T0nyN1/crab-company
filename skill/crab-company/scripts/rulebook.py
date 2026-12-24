# -*- coding: utf-8 -*-
"""rulebook.py: 规则本。从用户的意见里归纳出的风格取舍，一条一句话；派活时带上，验收时逐条核对。

规则挂在部门或全公司（合伙人）上，要对下面的所有项目都有参考价值；只管一个项目的不记。这里只算，不读写账本文件。
一条规则：{id, at 挂在哪, kinds 管哪几类成品（空的是都管）, text, bad 反例, good 正例, show 样例图 [[文件, 说明]], said [{q 原话, src 出处, t}], state, t, by, on_t 什么时候起必须遵守}
"""
import difflib
import re

from lang import _, Words

STATES = Words({"new": "等你过目", "on": "必须遵守", "try": "参考", "off": "停用"})
MAX = 20       # 一个部门最多几条，多了没人看得过来
TWICE = 2      # 说过几次就必须遵守
STREAK = 3     # 连着几次没改，就问用户以后还要不要看
NONE = ("无", "none", "-")


def split(x):
    """「视频字幕，封面」→ ["视频字幕", "封面"]。写「无」的是空的：这件活不出成品。"""
    xs = [y.strip() for y in re.split(r"[,，、;；]", x or "") if y.strip()]
    return [y for y in dict.fromkeys(xs) if y.lower() not in NONE]


def bare(x):
    return re.sub(r"[\W_]+", "", x or "").lower()


def quoted(quote, text):
    """text 里真有这句。三个字以内的，要整句都一样才算，不然随便哪句都对得上。"""
    a, b = bare(quote), bare(text)
    return bool(a) and (a in b if len(a) > 3 else a == b)


def fits(r, makes):
    """makes：None 是没写交什么，全给；空的是不出成品，不用规则。"""
    return makes is None or bool(makes) and (not r["kinds"] or bool(set(r["kinds"]) & set(makes)))


def pick(s, chain, makes=None, states=("on", "try")):
    """chain 是这个岗位和它的各级上级。必须遵守的在前。"""
    return sorted((r for r in s["rules"].values() if r["at"] in chain and r["state"] in states and fits(r, makes)), key=lambda r: (r["state"] != "on", r["kinds"], r["id"]))


def kinds(s, chain):
    """已经有的成品类型，记规则和派活都用同一套叫法。"""
    return list(dict.fromkeys(k for r in s["rules"].values() if r["at"] in chain and r["state"] != "off" for k in r["kinds"]))


def line(r):
    eg = _("（不要：{}；要：{}）", r["bad"], r["good"]) if r["bad"] and r["good"] else _("（不要：{}）", r["bad"]) if r["bad"] else _("（例如：{}）", r["good"]) if r["good"] else ""
    return f"- {r['id']}" + (_("【{}】", _("、").join(r["kinds"])) if r["kinds"] else " ") + r["text"] + eg + (_("（样例图：{}）", _("、").join((f"{x} " if x else "") + f for f, x in r["show"])) if r.get("show") else "")


def block(rs):
    """写进简报的那一段。"""
    out = []
    if on := [line(r) for r in rs if r["state"] == "on"]:
        out += [_("用户的风格标准，必须遵守，具体做法按项目定。交活前自己逐条核对，验收时还会再查一遍："), *on]
    if maybe := [line(r) for r in rs if r["state"] == "try"]:
        out += [_("用户提过一次的，拿不准时往这边取舍："), *maybe]
    return "\n".join(out)


def like(a, b):
    a, b = bare(a), bare(b)
    return difflib.SequenceMatcher(None, a, b).ratio() if a and b else 0


def near(s, text, at, other=False):
    """说的多半是同一件事的那条。other：在别的部门里找。"""
    xs = [(like(text, r["text"]), r) for r in s["rules"].values() if r["state"] != "off" and (r["at"] not in at if other else r["at"] in at)]
    best = max(xs, key=lambda x: x[0], default=(0, None))
    return best[1] if best[0] >= (0.55 if other else 0.7) else None


def full(s, at, states=("on",)):
    return sum(r["at"] == at and r["state"] in states for r in s["rules"].values()) >= MAX


def turn_on(r, t):
    r.update(state="on", on_t=t)
    for k in ("off_t", "off_by", "into", "why"):
        r.pop(k, None)


# ---------- 放手：同一类成品连着几次没改，用户同意以后就不用再看 ----------

def spot(s, dept, kind):
    return s["trust"].setdefault(f"{dept}|{kind}", {"n": 0, "on": False, "tasks": []})


def trusted(s, dept, makes):
    return bool(makes) and all(s["trust"].get(f"{dept}|{k}", {}).get("on") for k in makes)


def passed(s, dept, makes, task):
    """用户没改就通过了：记一次。返回刚好够数、该问用户的类型。"""
    ask = []
    for k in makes:
        x = spot(s, dept, k)
        x["n"] += 1
        x["tasks"] = (x["tasks"] + [task])[-STREAK:]
        if x["n"] >= STREAK and not x["on"]:
            ask.append(k)
    return ask


def doubt(s, dept, makes):
    """用户又提了意见：重新数，放过手的也收回来。makes 空着是每一类都算。返回收回了哪几类。"""
    makes = makes or [k.split("|", 1)[1] for k in s["trust"] if k.split("|", 1)[0] == dept]
    back = [k for k in makes if s["trust"].get(f"{dept}|{k}", {}).get("on")]
    for k in makes:
        if f"{dept}|{k}" in s["trust"]:
            s["trust"][f"{dept}|{k}"].update(n=0, on=False, tasks=[])
    return back
