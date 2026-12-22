# -*- coding: utf-8 -*-
"""lang.py: 命令和看板说哪种话。

原文是中文，直接写在代码里，外面包一层 _()。别的语言各是一份对照表 lang.<代号>.json，左边中文，右边译文。
加一种语言：抄一份 lang.en.json 改右边，再加一个 references/<代号>/。表里没有的句子照原文显示。
"""
import json
import re
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
now = "zh"


@lru_cache(maxsize=None)
def table(k):
    f = HERE / f"lang.{k}.json"
    return json.loads(f.read_text("utf-8")) if f.exists() else {}


def langs():
    """有哪些语言：{代号: 它自己的叫法}。"""
    return {"zh": "中文", **{k: table(k).get("_name", k) for k in sorted(f.name.split(".")[1] for f in HERE.glob("lang.*.json"))}}


def use(k):
    global now
    now = k if k in langs() else "zh"


def room(n):
    """字数上限。拼写文字一个词要好几个字母，放宽到三倍。"""
    return n if now == "zh" else n * 3


def _(zh, *a):
    """按现在的语言说这一句。{} 按顺序填；译文可以写 {0} {1} 换顺序，写 {0|day|days} 按第 0 个数选单复数。"""
    t = zh if now == "zh" else table(now).get(zh, zh)
    if a and "|" in t:
        t = re.sub(r"\{(\d)\|([^|{}]*)\|([^|{}]*)\}", lambda m: m[2] if a[int(m[1])] == 1 else m[3], t)
    return t.format(*a) if a else t


class Words(dict):
    """值是给人看的字的字典，取出来就是现在的语言。"""

    def __getitem__(self, k):
        v = super().__getitem__(k)
        return tuple(map(_, v)) if isinstance(v, tuple) else _(v)

    def get(self, k, d=None):
        return self[k] if k in self else d

    def items(self):
        return [(k, self[k]) for k in self]

    def values(self):
        return [self[k] for k in self]
