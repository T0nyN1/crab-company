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
from lang import _

BLOCK = 1 << 20
NOISE = re.compile(r"<(system-reminder|side-sessions-event|task-notification|cross-session-message|local-command-\w+|command-\w+|bash-\w+|ide_\w+)\b[^>]*>(?:(?!<\1\b).)*?</\1\b[^>]*>", re.S)
PASTE = re.compile(r"<pasted_content\b[^>]*>.*?</pasted_content\b[^>]*>", re.S)
STARTER = re.compile(r"co\.py (project brief|flow tell|task brief|bind)\b")  # 开工用的整段提示词，不是答复

# 一看样子就是密钥的。前后只认英文字母和数字：密钥常常紧挨着汉字
KEY = re.compile(r"""-----BEGIN[ A-Z]*PRIVATE\ KEY-----(?:(?=[A-Za-z0-9+/=\s:,\\-]{0,200}?[A-Za-z0-9+/=]{24})[A-Za-z0-9+/=\s:,\\-]{24,20000}?-----END[ A-Z]*PRIVATE\ KEY-----
  | (?:(?:\s|\\n)*[A-Za-z0-9+/=]{20,})+(?:\s+[A-Za-z0-9+/]{1,64}={1,2})?)
 | https://hooks\.slack\.com/[a-z]+/[A-Za-z0-9/_-]{20,} | (?<=/api/webhooks/)\d+/[A-Za-z0-9_-]{20,}
 | (?<![A-Za-z0-9_-])(?:sk-(?=[A-Za-z0-9_-]*[A-Za-z0-9]{16})(?=[A-Za-z0-9_-]*\d)[A-Za-z0-9_-]{20,} | [spr]k_(?:live|test)_[A-Za-z0-9]{16,}
  | gh[a-z]_[A-Za-z0-9]{30,} | github_pat_[A-Za-z0-9_]{30,} | glpat-[A-Za-z0-9_-]{20,} | xox[a-z]-[A-Za-z0-9-]{16,} | (?:hf|npm)_[A-Za-z0-9]{30,} | pypi-[A-Za-z0-9_-]{50,}
  | GOCSPX-[A-Za-z0-9_-]{20,} | shp[a-z]{2}_[A-Za-z0-9]{30,} | whsec_[A-Za-z0-9+/=]{24,} | (?:AKIA|ASIA)[0-9A-Z]{16}(?![A-Za-z0-9]) | AIza[A-Za-z0-9_-]{30,}
  | ya29\.[A-Za-z0-9_.-]{20,} | 1//0[A-Za-z0-9_-]{20,} | SG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,} | \d{8,10}:[A-Za-z0-9_-]{35}(?![A-Za-z0-9_-])
  | eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}(?:\.[A-Za-z0-9_-]*)?)""", re.X)
COOKIE = re.compile(r"""(cookie["']?\s*(?:是|：|:|=)\s*["']?)([\w.-]+=[^;\s]+(?:;\s*[\w.-]+=[^;\s]+)*)""", re.I)
LOGIN = re.compile(r"(://[\w.%+~-]{1,200}:)([\x21-\x2e\x30-\x3f\x41-\x7e]{3,200})(?=@)")  # 网址里的 用户:密码@
# 前面写明了是密码、令牌的，看后面那串像不像一句平常话
NAMED = re.compile(r"""(密码|口令|密钥|秘钥|令牌|授权码|验证码|pass(?:word|wd|code|phrase)|pwd|api[ _-]?key|(?:secret[ _-]?)?access[ _-]?key|(?:secret|private)[ _-]?key|secret|token|SESSDATA|bili_jct|authorization|bearer)
 (["'”’」]?\s*(?:(?:就是|分别是|[改换设][成为]了?|是|为|\bis\b)\s*[：:]?|：|:|=|＝|→|(?=[“‘「『【（]))\s*(?:(?:bearer|basic)\s+)?["'“‘「『【（]?|\s+|(?<=[^\x00-\x7f]))([\x21-\x7e]{4,})""", re.X | re.I)
LOOSE = re.compile(r"(?<![A-Za-z0-9_/.@#%-])[A-Za-z0-9_+=-]{24,}(?![A-Za-z0-9_/]|\.[A-Za-z]{2,4}\b)")
HEX = re.compile(r"(?<![A-Za-z0-9_/.@#%-])[0-9a-fA-F]{32,}(?![A-Za-z0-9_/]|\.[A-Za-z]{2,4}\b)")
SLASHED = re.compile(r"(?<![A-Za-z0-9_/.@#%~+-])[A-Za-z0-9/+]{40}(?![A-Za-z0-9_/.+-])")
ID_NO = re.compile(r"(?<!\d)[1-9]\d{5}(?:19|20)\d\d(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)")


def messy(x, talk=False):
    """没有规律的一长串：大小写和数字来回换。文件名、编号不会这样。"""
    kind = lambda c: "d" if c.isdigit() else "u" if c.isupper() else "l" if c.islower() else ""
    ks = [k for k in map(kind, x) if k]
    turns = sum(a != b for a, b in zip(ks, ks[1:]))
    n = len(re.findall(r"\d+", x))
    return len(set(ks)) == 3 and turns >= (.35 if talk else .4 if n > 2 else .55) * len(ks) and n > (0 if talk else 1)


def in_url(m):
    """这一串在网址里面：链接改了就打不开。"""
    return "://" in re.search(r"[\x21-\x7e]*\Z", m.string[max(0, m.start() - 300):m.start()])[0]


def plain(m, talk):
    """写着「密码」，后面其实是平常话：token 的用量、放在哪个文件、编号、the password is yours。"""
    name, sep, x = m[1].lower(), m[2], m[3].rstrip(".,;:!?)/\"'")
    key, word = re.match("token|secret|密钥|秘钥|令牌|api|access|private", name), re.match("密码|口令|验证码|pass|pwd", name)
    if sum(c.isalnum() for c in x) < 3 or re.match(r"(?:~|\.{1,2})?/[\w.-]*(?:/|\Z)|~|https?:|\$\{?[A-Z_a-z]+\}?\Z|<|\{\w*\}", x):
        return True
    if re.match(r"[A-Za-z_.]+\(", x) or re.fullmatch(r"[A-Za-z_]+(?:\.[A-Za-z_]+)+", x):  # 代码：os.getenv(…)、config.api_key
        return True
    if re.match("token|令牌", name) and re.fullmatch(r"[\d.,]+[kKmMwW%]?(?:[-~–][\d.,]+[kKmMwW%]?)?", x):  # 用量
        return True
    if key and (re.fullmatch(r"id_[a-z]+\d*(?:\.pub)?|[A-Z]{1,2}-?\d{1,5}|(?:HMAC|SHA|AES|RSA|MD|HS|RS|ES|ED|EC|OAuth)[-\w]{0,12}", x) or x.isalpha() and len(x) < 20 and not talk) or x.lower() in ("bearer", "basic", "none", "null", "true", "false", "undefined", "required", "optional", "string"):
        return True
    if in_url(m):
        return len(x) < 16
    if not sep.strip():  # 中间没写「是」或冒号：要像密码才算
        if not re.search(r"\d", x) or re.match(r"v?\d+[-/:.~–]\d|\d{1,4}(?:s|ms|min|h|d)\Z|[A-Z]{1,2}-?\d{1,5}\Z", x) or re.search(r"\.[a-z]\w{1,3}\Z", x):
            return True
        return (not word or name < "z") and (len(x) < 8 or x.isdigit())
    return not talk and x.isalpha() and (x.islower() and not word or bool(re.search(r"(是|为|\bis)\s*$", sep)))


def keys(x, talk=False):
    """密码、密钥换成一句「遮住了」。talk 是从对话里摘出来的原话：那里连长串的十六进制也遮，提交号用不着。"""
    gone = _("[密钥已遮住]")
    x = KEY.sub(gone, x)
    x = COOKIE.sub(lambda m: m[1] + gone, x)
    x = LOGIN.sub(lambda m: m[0] if m[2].startswith(("$", "<", "[", "{")) else m[1] + gone, x)
    x = NAMED.sub(lambda m: m[0] if gone.startswith(m[3]) or m[3].startswith(gone[:4]) or plain(m, talk) else m[1] + m[2] + gone, x)
    x = LOOSE.sub(lambda m: gone if messy(m[0], talk) and not in_url(m) else m[0], x)
    x = SLASHED.sub(lambda m: gone if messy(m[0], True) and not in_url(m) else m[0], x)
    return HEX.sub(lambda m: m[0] if in_url(m) else gone, x) if talk else x


def spot(x):
    """密钥在哪：只给它前面几个字，不给它本身。"""
    y = keys(x)
    n = next((i for i, (a, b) in enumerate(zip(x, y)) if a != b), min(len(x), len(y)))
    return "" if x == y else x[max(0, n - 12):n].strip() or _("开头")


def id_no(x):
    """真的证件号最后一位对得上；18 位的帖子编号对不上。"""
    return "10X98765432"[sum(int(c) * n for c, n in zip(x, (7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2))) % 11] == x[-1].upper()


def mask(x, talk=False):
    """往外写之前过一遍：密码、密钥、证件号都遮住。一串东西里有文字就挨个遮。"""
    if isinstance(x, dict):
        return {k: mask(v, talk) for k, v in x.items()}
    if isinstance(x, list):
        return [mask(v, talk) for v in x]
    if not isinstance(x, str):
        return x
    return ID_NO.sub(lambda m: _("[密钥已遮住]") if id_no(m[0]) else m[0], keys(x, talk))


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
    text = mask(re.sub(r"\s+", " ", PASTE.sub("[…]", text)).strip(), True)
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
    with contextlib.suppress(OSError, ValueError):
        if path and path.stat().st_mtime < dt.datetime.fromisoformat(since).timestamp() - 60:  # 那以后文件没动过，不用打开
            return []
    with contextlib.suppress(OSError):
        with open(path or os.devnull, "rb") as f:
            for line in () if by_script(f, who) else back(f):
                if x := human(line, who):
                    if x[0] <= since:
                        break
                    out.append(x)
    return out[::-1]


def uttered(sid, match):
    """用户在这个对话里说过这句的时间，最近的在前。要一个读一个，找到就能停。"""
    path, who = record(sid), ai.maker(sid)
    with contextlib.suppress(OSError):
        with open(path or os.devnull, "rb") as f:
            if not by_script(f, who):
                yield from (x[0] for x in (human(y, who) for y in back(f)) if x and match(x[1]))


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
