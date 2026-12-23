# -*- coding: utf-8 -*-
"""用户在对话里说过什么。只读这台电脑上的对话记录，只挑用户本人打的字。

别的对话发来的、后台通知、脚本塞进去的，记录里都另有标记，不算。读不到记录的（比如 Gemini）返回空，不猜。
"""
import contextlib
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

import ai

BLOCK = 1 << 20
NOISE = re.compile(r"<(system-reminder|side-sessions-event|task-notification|cross-session-message|local-command-\w+|command-\w+|bash-\w+|ide_\w+)\b[^>]*>(?:(?!<\1\b).)*?</\1\b[^>]*>", re.S)
PASTE = re.compile(r"<pasted_content\b[^>]*>.*?</pasted_content\b[^>]*>", re.S)
STARTER = re.compile(r"co\.py (project brief|flow tell|task brief|bind)\b")  # 开工用的整段提示词，不是答复


def app_home():
    """Claude 桌面版放资料的地方。"""
    h = Path.home()
    return {"darwin": h / "Library/Application Support/Claude", "win32": Path(os.environ.get("APPDATA") or h) / "Claude"}.get(sys.platform, h / ".config/Claude")


def record(sid):
    """这个对话的记录文件；找不到返回空。"""
    who, key = ai.maker(sid), str(sid or "").split(":")[-1]
    if not re.fullmatch(r"[\w-]+", key):
        return None
    if who == "codex":
        return next(iter(Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").glob(f"sessions/*/*/*/*{key}.jsonl")), None)
    if who != "claude":
        return None
    if key.startswith("local_"):  # 桌面版的编号，要换成记录文件用的那个
        mine = os.environ.get("CLAUDE_CODE_SESSION_ID") if sid == ai.session() else ""
        if not mine:
            with contextlib.suppress(OSError, ValueError, StopIteration, AttributeError):
                mine = json.loads(next(iter(app_home().glob(f"claude-code-sessions/*/*/{key}.json"))).read_text("utf-8")).get("cliSessionId")
        key = str(mine or "")
        if not re.fullmatch(r"[\w-]+", key):
            return None
    return next(iter(Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude").glob(f"projects/*/{key}.jsonl")), None)


def back(f, start=0):
    """从后往前一行一行给，读到 start 为止。"""
    pos, rest = f.seek(0, 2), b""
    while pos > start:
        n = min(BLOCK, pos - start)
        pos -= n
        f.seek(pos)
        first, *xs = (f.read(n) + rest).split(b"\n")
        rest = first
        yield from reversed(xs)
    yield rest


def human(line, who):
    """这一行要是用户打的字，返回 (时间, 话)，时间记到秒。"""
    if (b'"user_message"' if who == "codex" else b'"human"') not in line:
        return None
    try:
        d = json.loads(line)
        if who == "codex":
            p = d.get("payload") or {}
            text = p.get("message") if d.get("type") == "event_msg" and p.get("type") == "user_message" else ""
        else:
            x = d.get("attachment") or {} if d.get("type") == "attachment" else d  # AI 正忙的时候说的，记成附件
            if d.get("type") not in ("user", "attachment") or (x.get("origin") or {}).get("kind") != "human" or any(d.get(k) for k in ("isMeta", "isSidechain", "isCompactSummary", "hostSaysNotTyped")):
                return None
            c = x["prompt"] if x is not d else d["message"]["content"]
            text = c if isinstance(c, str) else "\n".join(y.get("text", "") for y in c if y.get("type") == "text")
        t = dt.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, KeyError, TypeError, AttributeError):
        return None
    text, n = text or "", 1
    while n:  # 一层套一层的，从里往外去掉
        text, n = NOISE.subn("", text)
    text = re.sub(r"\s+", " ", PASTE.sub("[…]", text)).strip()
    return (t, text) if text and not STARTER.search(text) else None


def by_script(f, who):
    """Codex 里由脚本叫起来的对话，里面的话不是用户说的。"""
    if who != "codex":
        return False
    f.seek(0)
    with contextlib.suppress(ValueError, AttributeError):
        p = json.loads(f.readline()).get("payload") or {}
        return p.get("source") == "exec" or isinstance(p.get("source"), dict)
    return False


def said(sid, since):
    """since 之后用户在这个对话里说过的：[(时间, 话)]，早的在前。"""
    path, who, out = record(sid), ai.maker(sid), []
    with contextlib.suppress(OSError):
        with open(path or os.devnull, "rb") as f:
            for line in () if by_script(f, who) else back(f):
                if x := human(line, who):
                    if x[0] <= since:
                        break
                    out.append(x)
    return out[::-1]


def latest(sid, path, start=0):
    """从 start 往后，用户最近说的那一句（没有就是空），和这次读到哪了。"""
    who = ai.maker(sid)
    with open(path, "rb") as f:
        if by_script(f, who):
            return None, start
        size = f.seek(0, 2)
        lines = back(f, start if start <= size else 0)
        half = next(lines)  # 最后一行可能还没写完，下次再读
        return next((x for x in (human(y, who) for y in lines) if x), None), size - len(half)
