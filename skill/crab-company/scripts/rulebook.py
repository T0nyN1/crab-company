# -*- coding: utf-8 -*-
"""rulebook.py: 规则本。部门记用户的风格取舍，派活时带上，验收时逐条核对；全公司记各部门都适用的经验，分三种（ABOUT）。

一条一句话，要对下面的所有项目都有参考价值；只管一个项目的不记。这里只算，不读写账本文件。
一条规则：{id, at 挂在哪, about 全公司的是哪一种, kinds 管哪几类成品（空的是都管；全公司的不写）, text, bad 反例, good 正例, show 样例图 [[文件, 说明]], said [{q 原话, src 出处, t}], from 依据是哪几个项目, state, t, by, on_t 什么时候起必须遵守}
"""
import difflib
import re

from lang import _, Words

STATES = Words({"new": "等你过目", "on": "必须遵守", "try": "参考", "off": "停用"})
ABOUT = Words({"pick": "项目偏好", "run": "推进方式", "all": "通用标准"})  # 全公司的分三种：选什么项目、怎么推进、任何成品都要做到的
MAX = 20       # 一个部门最多几条，多了没人看得过来
TWICE = 2      # 说过几次就必须遵守
STREAK = 3     # 连着几次没改，就问用户以后还要不要看
SEEN = 3       # 没有原话、只从项目清单看出来的偏好，至少要几个项目作依据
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


def about(r):
    """全公司的是哪一种；部门的不分，是空的。"""
    return (r.get("about") or "all") if r["at"] == "partner" else ""


def made(r):
    """管成品的，派活时带、验收时核对。项目偏好和推进方式不拿去核对成品。"""
    return about(r) in ("", "all")


def ways(r):
    return about(r) == "run"


def advice(r):
    return not made(r)


def names(k, text):
    """文字里写了 k 这个词。英文按整个词算。"""
    return bool(re.search(rf"\b{re.escape(k)}\b", text or "", re.I)) if k.isascii() else len(bare(k)) > 2 and bare(k) in bare(text)


def fits(r, makes):
    """makes：None 是没写交什么，全给；空的是不出成品，不用规则。"""
    return makes is None or bool(makes) and (not r["kinds"] or bool(set(r["kinds"]) & set(makes)))


def pick(s, chain, makes=None, states=("on", "try"), what=made):
    """chain 是这个岗位和它的各级上级。必须遵守的在前。what 只收哪些，默认是管成品的；None 是全要。"""
    return sorted((r for r in s["rules"].values() if r["at"] in chain and r["state"] in states and fits(r, makes) and (not what or what(r))), key=lambda r: (r["state"] != "on", r["kinds"], r["id"]))


def kinds(s, chain):
    """已经有的成品类型，记规则和派活都用同一套叫法。"""
    return list(dict.fromkeys(k for r in s["rules"].values() if r["at"] in chain and r["state"] != "off" for k in r["kinds"]))


def line(r, tag=True):
    eg = _("（不要：{}；要：{}）", r["bad"], r["good"]) if r["bad"] and r["good"] else _("（不要：{}）", r["bad"]) if r["bad"] else _("（例如：{}）", r["good"]) if r["good"] else ""
    return f"- {r['id']}" + (_("【{}】", _("、").join(r["kinds"] or [ABOUT[about(r)]])) if r["kinds"] or tag and about(r) else " ") + r["text"] + eg + (_("（样例图：{}）", _("、").join((f"{x} " if x else "") + f for f, x in r["show"])) if r.get("show") else "")


def block(rs):
    """写进简报的那一段。"""
    out, once = [], lambda r: line(r, False) + (_("（只提过一次，供参考）") if r["state"] == "try" and ways(r) else "")
    if on := [line(r, False) for r in rs if r["state"] == "on" and made(r)]:
        out += [_("用户的风格标准，必须遵守，具体做法按项目定。交活前自己逐条核对，验收时还会再查一遍："), *on]
    if maybe := [line(r, False) for r in rs if r["state"] == "try" and made(r)]:
        out += [_("用户提过一次的，拿不准时往这边取舍："), *maybe]
    if how := [once(r) for r in rs if ways(r)]:
        out += [_("用户习惯的推进方式，安排工作时照着办："), *how]
    if likes := [once(r) for r in rs if about(r) == "pick"]:
        out += [_("用户的项目偏好，推荐新项目和立项时参考："), *likes]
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
    """开始用。项目偏好只供参考，没有「必须遵守」这一说。"""
    r.update(state="try" if about(r) == "pick" else "on", on_t=t)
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
