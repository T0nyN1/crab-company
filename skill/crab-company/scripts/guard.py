#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guard.py: 公司守卫（PreToolUse 钩子），用了这个 skill 的对话里一直生效。

1. 公司账本（账本文件夹里的 json、jsonl）只能经 co.py 写。
2. 往网页或 App 里打字时：银行卡号、身份证号、社会安全号一律拦下，由本人填；
   手机号、邮箱要有一次性授权，而且先 grant use 报过网站；填一处扣一处。
姓名、地址没有固定格式，钩子也看不到页面网址，这两样靠 skill 里的规矩。这是护栏，不是沙箱。
"""
import contextlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import co  # noqa: E402
from lang import _  # noqa: E402

WRITERS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
LEDGER = re.compile(r"\b(state|sync|events)\.jsonl?\b")
PY_WRITE = re.compile(r"write_text|write_bytes|open\([^)\n]*[\"'][wax]|\.dump\(|os\.(remove|unlink|replace|rename)|unlink\(")
BASH_WRITE = re.compile(r"\bsed\s+-[a-zA-Z]*i|\bperl\s+-[a-zA-Z]*i|\b(rm|mv|cp|touch|truncate|tee|dd|ln)\b|\bgit\s+(checkout|reset|restore|clean|stash)\b|>")
TYPING = re.compile(r"^mcp__(Claude_Browser|claude-in-chrome|computer-use|Claude_Code_iOS_Simulator)__")


def deny(msg):
    print(_("🛡 公司守卫：") + msg, file=sys.stderr)
    sys.exit(2)


def luhn(d):
    t = 0
    for i, c in enumerate(reversed(d)):
        n = int(c) * (2 if i % 2 else 1)
        t += n - 9 if n > 9 else n
    return t % 10 == 0


def cn_id(d):
    w = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
    return "10X98765432"[sum(int(a) * b for a, b in zip(d[:17], w)) % 11] == d[17].upper()


def plain(text):
    """全角数字转半角，各种空格和横线统一，不可见字符去掉。"""
    t = "".join(c for c in unicodedata.normalize("NFKC", text) if unicodedata.category(c) != "Cf")
    return re.sub(r"[\u2010-\u2015\u2212\u30fc_·•]", "-", re.sub(r"[^\S\n]", " ", t))


# 各家银行卡的开头和位数。只看校验位的话，网站上的长编号会有一成被错当成卡号
CARD = re.compile(r"4\d{12}(\d{3}){0,2}|5[1-5]\d{14}|2[2-7]\d{14}|3[47]\d{13}|3(0[0-5]|[689]\d)\d{11}|35\d{14}|6\d{15,18}|955\d{13}(\d{3})?")
# 会往页面里填字的脚本。只是读页面、带着编号查接口的不算
FILLS = re.compile(r"\.(value|innerText|textContent|innerHTML)\s*=(?!=)|setRangeText|insertText|execCommand|\.set\b|setAttribute|dispatchEvent|\bfill\b")
SSN_WORD = re.compile(r"ssn|social.?security|社会安全", re.I)


def classify(text):
    """返回 (永远不能代填的, 要逐次授权的，每填一处算一个)。"""
    text = plain(text)
    never, once = set(), []
    for m in re.findall(r"(?<!\d)(?:\d[ .-]{0,3}){17}[\dXx](?!\d)", text):
        if cn_id(re.sub(r"[^\dXx]", "", m)):
            never.add(_("身份证号"))
    for m in re.findall(r"(?<!\d)(?:\d[ .-]{0,3}){12,18}\d(?!\d)", text):
        d = re.sub(r"\D", "", m)
        if CARD.fullmatch(d) and luhn(d) and not cn_id_like(d):
            never.add(_("银行卡号"))
    if re.search(r"(?<!\d)\d{3}[ .-]{1,3}\d{2}[ .-]{1,3}\d{4}(?!\d)", text) or (SSN_WORD.search(text) and re.search(r"(?<!\d)\d{9}(?!\d)", text)):
        never.add(_("社会安全号"))
    once += ["phone"] * len(re.findall(r"(?<!\d)(?:\+?86[ -]?)?1[3-9]\d[ -]?\d{4}[ -]?\d{4}(?!\d)", text))
    once += ["phone"] * len(re.findall(r"(?<!\d)(?:\+?1[ .-]?)?\(?[2-9]\d{2}\)?[ .-]{1,2}[2-9]\d{2}[ .-]\d{4}(?!\d)", text))
    once += ["email"] * len(re.findall(r"[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}", text))
    return never, once


def cn_id_like(d):
    return len(d) == 18 and cn_id(d)


def typed(tool, ti):
    """从一次工具调用里取出要查的字和它会不会被填进页面，包括批量调用里的每一步。"""
    out = []
    if tool.endswith(("browser_batch", "app_batch", "computer_batch")):
        for x in ti.get("actions") or []:
            inp = x.get("input") if isinstance(x.get("input"), dict) else x
            out += typed("__" + str(x.get("name") or x.get("action") or "app_type"), inp)
        return out
    if tool.endswith("form_input"):
        out.append((str(ti.get("value", "")), True))
    elif tool.endswith(("app_type", "__type", "write_clipboard")) or ti.get("action") in ("type", "text"):
        out.append((str(ti.get("text", "")), True))
    elif tool.endswith("javascript_tool"):
        t = str(ti.get("text", ""))
        out.append((t, bool(FILLS.search(t))))
    return out


def only_reads(cmd, there, home):
    """把账本抄到别处看，不算改。目的地说不准的（带变量、通配符）照拦。"""
    m = re.fullmatch(r"\s*cp(?:\s+-[a-zA-Z]+)*\s+[^\s;|<>]+\s+([^\s;|<>$*?`]+)\s*", cmd)
    if not m:
        return False
    to = (there / os.path.expanduser(m[1].strip("'\""))).resolve()
    return home not in [to, *to.parents] and to not in home.parents


def main():
    try:
        d = json.load(sys.stdin)
    except ValueError:
        return
    tool, ti = d.get("tool_name", ""), d.get("tool_input") or {}
    with contextlib.suppress(OSError, ValueError, LookupError, co.Stop):
        co.load()  # 拦下时说用户选的那种话
    home, root = co.HOME.resolve(), co.ROOT.resolve()
    if tool in WRITERS:
        p = Path(os.path.expanduser(ti.get("file_path") or ti.get("notebook_path") or "/"))
        p = (p if p.is_absolute() else Path(d.get("cwd") or ".") / p).resolve()
        if p.suffix in (".json", ".jsonl", ".bak") and home in p.parents and co.RUNS.resolve() not in p.parents:
            deny(_("公司账本只能用 co.py 改"))
    elif tool == "Bash":
        # 用 cat 写别的文件时，正文不算命令，里面提到账本不拦
        cmd = re.sub(r"(^\s*cat\b[^\n]*<<-?\s*(['\"]?)(\w+)\2[^\n]*\n).*?\n\s*\3(?=\n|$)", r"\1", ti.get("command") or "", flags=re.S | re.M)
        there = Path(d.get("cwd") or "/").resolve()
        said = lambda *ps: any(re.search(rf"(?<![\w-]){re.escape(p.name)}(?![\w-])", cmd) for p in ps)
        if home in [there, *there.parents] or said(home, co.HOME) and (root in [there, *there.parents] or said(root, co.ROOT)):
            if any(LEDGER.search(x) and BASH_WRITE.search(x) and not only_reads(x, there, home) for x in re.split(r"&&|\|\||;|\n", cmd)) or LEDGER.search(cmd) and PY_WRITE.search(cmd):
                deny(_("公司账本只能用 co.py 改"))
    elif TYPING.match(tool):
        out = typed(tool, ti)
        never, once = classify("\n".join(x for x, _ in out))[0], classify("\n".join(x for x, fills in out if fills))[1]
        if never:
            deny(_("、").join(sorted(never)) + _("只能用户本人填，授权了也不行"))
        if once:
            os.environ.setdefault("CO_NO_BOARD", "1")
            if d.get("session_id") and not co.session():
                os.environ["CLAUDE_CODE_SESSION_ID"] = d["session_id"]
            miss, uid = [], d.get("tool_use_id")
            with co.edit() as s:
                # 全局钩子和 skill 自带的钩子会为同一次操作各跑一遍，授权只扣一次
                if uid and uid in s.get("guarded", []):
                    return
                miss = [co.ONCE[k] for k in sorted(set(once)) if len(co.armed(s, k)) < once.count(k)]
                if not miss:
                    for k in once:
                        co.armed(s, k)[0]["armed"].remove(k)
                    if uid:
                        s["guarded"] = (s.get("guarded", []) + [uid])[-50:]
            if miss:
                deny(_("要填") + _("、").join(miss) + _("，没有这一次的授权。先问用户；同意后 co.py grant add，填之前再 grant use 报上网站。填一处算一次，用完作废"))


if __name__ == "__main__":
    main()
