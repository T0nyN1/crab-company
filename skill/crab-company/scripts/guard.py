#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guard.py: 公司守卫（PreToolUse 钩子），用了这个 skill 的对话里一直生效。

1. 公司账本（账本文件夹里的 json、jsonl）只能经 co.py 写。
2. 往网页或 App 里打字时：银行卡号、身份证号、社会安全号一律拦下，由本人填；
   手机号、邮箱要有一次性授权，而且先 grant use 报过网站；填一处扣一处。
3. 用户在对话里说过话、那里还挂着更早的待办时，捎一句提醒，不拦。
4. 合伙人和部门的对话不经手项目的活：不亲自派活、开工、交活、验收，不改项目的文件；项目收尾由部门办，合伙人只指派。派出去的子代理不受这条管。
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
import ai  # noqa: E402
import co  # noqa: E402
from lang import _  # noqa: E402

WRITERS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
LEDGER = re.compile(r"\b(state|sync|events)\.jsonl?\b")
PY_WRITE = re.compile(r"write_text|write_bytes|open\([^)\n]*[\"'][wax]|\.dump\(|os\.(remove|unlink|replace|rename)|unlink\(")
BASH_WRITE = re.compile(r"\bsed\s+-[a-zA-Z]*i|\bperl\s+-[a-zA-Z]*i|\b(rm|mv|cp|touch|truncate|tee|dd|ln)\b|\bgit\s+(checkout|reset|restore|clean|stash)\b|>")
TYPING = re.compile(r"^mcp__(Claude_Browser|claude-in-chrome|computer-use|Claude_Code_iOS_Simulator)__")


HANDS = re.compile(r"co\.py\s+(?:task\s+(?:add|set|start|submit|review|drop|merge)|run\s+(?:claude|codex|gemini))\b")
ENDING = re.compile(r"co\.py\s+project\s+(?:dissolve|close|restore)\b([^;&|\n]*)")
OPENING = re.compile(r"co\.py\s+chat\s+open\b([^;&|\n]*)")
SEEN = ".subagents-seen"  # 见过带编号的子代理，才知道这台电脑上分得清谁在动手


FORM = "exit"  # 怎么告诉 AI 拦下了：多数看退出码 2，Antigravity 要打印一段 JSON


def deny(msg):
    if FORM == "json":
        print(json.dumps({"decision": "deny", "reason": _("🛡 公司守卫：") + msg}, ensure_ascii=False))
        sys.exit(0)
    print(_("🛡 公司守卫：") + msg, file=sys.stderr)
    sys.exit(2)


# 别家的工具名换成 Claude 的叫法，后面只写一套规矩
SHELL = {"run_command", "run_shell_command", "shell", "exec_command", "local_shell"}
FILES = {"write_file", "edit_file", "replace"}
PATCH = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)$", re.M)
FILLER = re.compile(r"type|fill|input|form|set_value|clipboard|batch", re.I)
CODE = re.compile(r"(^|_)js$|javascript|evaluate|script", re.I)  # 用一段代码操作网页和电脑的
ACTS = re.compile(r"\b(type|fill|press|insert|paste|keyboard|set_?value)\w*\s*\(", re.I)


def same(d):
    """三家递进来的东西长得不一样，理成一种：{tool_name, tool_input, cwd, session_id, tool_use_id, paths}。"""
    global FORM
    if isinstance(d.get("toolCall"), dict):  # Antigravity
        FORM, c = "json", d["toolCall"]
        os.environ["CO_HOST"] = "gemini"
        d = {**d, "tool_name": c.get("name", ""), "tool_input": c.get("args") or {}, "tool_use_id": c.get("id"), "cwd": d.get("cwd") or next(iter(d.get("workspacePaths") or []), None)}
    tool, ti = d.get("tool_name") or "", d.get("tool_input") or {}
    if tool == "apply_patch":
        return {**d, "tool_name": "Edit", "paths": [x.strip() for x in PATCH.findall(str(ti.get("command") or ti.get("input") or ti.get("patch") or ""))]}
    if tool in SHELL:
        c = ti.get("command") or ti.get("CommandLine") or ti.get("cmd") or ""
        return {**d, "tool_name": "Bash", "tool_input": {"command": " ".join(map(str, c)) if isinstance(c, list) else c}, "cwd": ti.get("Cwd") or ti.get("workdir") or d.get("cwd")}
    if tool in FILES:
        return {**d, "tool_name": "Edit", "paths": [ti.get("Path") or ti.get("file_path") or ti.get("path") or "/"]}
    return {**d, "paths": [ti.get("file_path") or ti.get("notebook_path") or "/"]}


def words(x):
    """一次调用里所有的字，不管包了几层。"""
    if isinstance(x, dict):
        return [w for v in x.values() for w in words(v)]
    return [w for v in x for w in words(v)] if isinstance(x, list) else [str(x)] if isinstance(x, (str, int)) and not isinstance(x, bool) else []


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


def hands_off(s, d, tool, cmd):
    """合伙人和部门自己动手做项目的活，拦下来。"""
    if ai.host() in ("codex", "gemini"):
        return
    mark = co.HOME / SEEN
    if d.get("agent_id"):
        if not mark.exists():
            with contextlib.suppress(OSError):
                mark.touch()
        return
    if d.get("session_id") and not co.session():
        os.environ["CLAUDE_CODE_SESSION_ID"] = d["session_id"]
    if not mark.exists() or not co.only_boss(s):
        return
    how = _("合伙人和部门只管人事、看板和汇报。要它做什么，用 co.py project tell 交办，再照它打印的办法叫负责人")
    cmd = re.sub(r"'[^']*'|\"[^\"]*\"", " ", re.sub(r"[\"'][^\"'\n]*co\.py[\"']", "co.py", cmd)) if tool == "Bash" else ""
    for x in ENDING.findall(cmd) if co.only_partner(s) else []:
        p = next((s["projects"][w] for w in x.split() if w in s["projects"]), None)
        if "--look" not in x and not (p and co.closer(s, p) == "partner"):
            deny(_("收尾由部门的领导办，合伙人只指派。派一个子代理当{}的领导，给它项目编号和用户的原话，让它先跑 co.py flow close --as {}，照着办", _("「{}」", s["org"][co.closer(s, p)]["name"]) if p else _("那个部门"), co.closer(s, p) if p else _("<部门>")))
    for x in OPENING.findall(cmd) if co.only_partner(s) else []:
        ids = [w for w in re.sub(r"--\w+[= ]+(?!--)\S+", " ", x.replace("--all", " ")).split() if re.fullmatch(r"[\w${}][\w${}-]*", w)]
        far = {co.opener(s, w) if w in s["org"] else "" for w in ids} - {"partner", "user"}
        if far or "--all" in x:
            one = s["org"].get(next(iter(far))) if len(far) == 1 else None
            deny(_("给项目开新对话由部门的领导办，合伙人只指派。派一个子代理当{}的领导，给它项目编号和用户的原话，让它先跑 co.py flow open --as {}，照着办", _("「{}」", one["name"]) if one else _("那个部门"), one["id"] if one else _("<部门>")))
    if HANDS.search(cmd):
        deny(_("派活、开工、交活、验收由项目组自己跑。") + how)
    for x in d["paths"] if tool in WRITERS else []:
        f = Path(os.path.expanduser(x))
        f = (f if f.is_absolute() else Path(d.get("cwd") or ".") / f).resolve()
        for p in s["projects"].values():
            top = Path(p["dir"]).expanduser().resolve() if p["dir"] else None
            if top and top in f.parents and top not in co.ROOT.resolve().parents:
                deny(_("这是「{}」的文件，由项目组来改。", p["name"]) + how)


def remind(d, s):
    """用户刚在这个对话里说过话，又挂着更早的待办：捎一句给 AI。只提醒，不拦，也不影响放不放行。"""
    if not s or ai.host() != "claude" or d.get("agent_id"):
        return
    with contextlib.suppress(Exception):  # 提醒出错不能耽误正事
        if x := co.nudge(s, co.session() or d.get("session_id") or "", d.get("transcript_path")):
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": "🦀 " + x}}, ensure_ascii=False))


def main():
    try:
        d = json.load(sys.stdin)
    except ValueError:
        return
    d = same(d)
    s = None
    with contextlib.suppress(OSError, ValueError, LookupError, co.Stop):
        s = co.load()  # 拦下时说用户选的那种话
    check(d, s)
    remind(d, s)


def check(d, s):
    tool, ti = d.get("tool_name", ""), d.get("tool_input") or {}
    if s and s["org"] and (tool in WRITERS or tool == "Bash"):
        hands_off(s, d, tool, ti.get("command") or "")
    home, root = co.HOME.resolve(), co.ROOT.resolve()
    if tool in WRITERS:
        for x in d["paths"]:
            p = Path(os.path.expanduser(x))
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
    elif TYPING.match(tool) or ai.host() in ("codex", "gemini") and (FILLER.search(tool) or CODE.search(tool)):
        out = typed(tool, ti) if TYPING.match(tool) else [(x, not CODE.search(tool) or bool(FILLS.search(x) or ACTS.search(x))) for x in words(ti)]
        never, once = classify("\n".join(x for x, _ in out))[0], classify("\n".join(x for x, fills in out if fills))[1]
        if never:
            deny(_("、").join(sorted(never)) + _("只能用户本人填，授权了也不行"))
        if once:
            os.environ.setdefault("CO_NO_BOARD", "1")
            if d.get("session_id") and not co.session():
                os.environ["CODEX_THREAD_ID" if ai.host() == "codex" else "CLAUDE_CODE_SESSION_ID"] = d["session_id"]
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
