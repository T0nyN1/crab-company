# -*- coding: utf-8 -*-
"""公司跑在哪家 AI 里，别家怎么请来当外包。加一家新的，主要改这个文件。

正在跑公司的那家叫主人，活由它的子代理做（账本里记 own）；别家都是外包，用各自的命令行请。
"""
import contextlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from lang import Words, _

SKILL = "crab-company"
NAMES = {"claude": "Claude", "codex": "ChatGPT", "gemini": "Gemini"}
LINKS = {"claude": ".claude/skills", "codex": ".agents/skills", "gemini": ".gemini/config/skills"}  # 各家从哪个文件夹找 skill；.agents 是通用的
TOOLS = {"claude": "claude", "codex": "codex", "gemini": "agy"}  # 当外包时用的命令行
MARKS = {"codex": ("CODEX_THREAD_ID",), "gemini": ("ANTIGRAVITY_CONVERSATION_ID", "GEMINI_CLI"), "claude": ("CLAUDE_CODE_HOST_SESSION_ID", "CLAUDE_CODE_SESSION_ID", "CLAUDECODE")}
GOOD = Words({"claude": "读大段代码、改主流程、独立复核", "codex": "独立复核、写检查程序、照步骤做的活", "gemini": "查资料、读长文件、看视频"})
METER = Words({"claude": "调一次 get_usage，取每周那一行，再 co.py usage --used <百分比> --resets <重置时间>",
               "codex": "co.py usage --check（要联网，被沙箱拦下就请用户放行）",
               "gemini": "看 agy usage 或对话里的 /usage，取每周那一行，再 co.py usage --used <百分比> --resets <重置时间>",
               "other": "看这个 AI 自己的额度页，再 co.py usage --used <百分比> --resets <重置时间>；查不到就别开自动运行"})


def host():
    """正在调脚本的是哪家。看板自己调的时候看不出来，返回空。"""
    if v := os.environ.get("CO_HOST"):
        return v
    seen = [k for k, names in MARKS.items() if any(os.environ.get(x) for x in names)]
    if len(seen) == 1:
        return seen[0]
    p = Path(sys.argv[0] or ".").expanduser().absolute().as_posix()
    way = next((k for k, v in LINKS.items() if f"/{v}/{SKILL}/" in p), "")
    if way == "codex" and not seen:
        return "other"  # 通用文件夹，又不是 Codex：别的 AI
    return way if way and (not seen or way in seen) else seen[0] if seen else ""


def name(k):
    return NAMES.get(k) or _("这个 AI")


def base(k=""):
    """这个 skill 在哪，写进提示词里给别的对话用；k 是给哪家看，不写就是自己这家。先用装好的链接；没装就用脚本真正在的地方。"""
    p, home = Path(sys.argv[0] or ".").expanduser().absolute(), Path.home()
    if f"/skills/{SKILL}/scripts/" in p.as_posix() and k in ("", host()):
        d = p.parents[1]
    else:
        spots = [LINKS[k or host()]] if (k or host()) in LINKS else [*LINKS.values()]
        d = next((home / x / SKILL for x in spots if (home / x / SKILL).exists()), Path(__file__).resolve().parents[1])
    return f"~/{d.relative_to(home).as_posix()}" if home in d.parents else str(d)


def cli(k=""):
    return f"python3 {base(k)}/scripts/co.py"


# ---------- 对话 ----------

def session():
    """这个对话的编号。Claude 的照原样，别家的前面加上是哪家。"""
    h, e = host(), os.environ.get
    if h in ("codex", "gemini"):
        v = e(MARKS[h][0])
        return f"{h}:{v}" if v else ""
    return e("CLAUDE_CODE_HOST_SESSION_ID") or e("CLAUDE_CODE_SESSION_ID") or ""


SIDEBAR = ("claude",)  # App 的侧边栏能分区的


def maker(sid):
    """这个对话是哪家的。"""
    k = str(sid or "").split(":")[0]
    return k if k in NAMES and ":" in str(sid) else "claude"


# ---------- 请外包 ----------

def tool(who):
    """这家的命令行在哪；没装返回空。"""
    return shutil.which(TOOLS.get(who, "")) or ""


def command(who, folder, write, last, model, seconds, text):
    """请外包干活的命令。返回 (命令, 从标准输入给的话, 回话是不是打印出来的)。都不用跳过审批的参数。"""
    exe = tool(who) or TOOLS[who]
    pick = lambda flag: [flag, model] if model else []
    if who == "codex":
        return [exe, "exec", "-s", "workspace-write" if write else "read-only", "-C", folder, *pick("-m"), "--skip-git-repo-check", "--color", "never", "-o", str(last), "-"], text, False
    if who == "claude":  # 不给命令行和外接工具：只能看文件，写了 --path 的才能改
        return [exe, "-p", "--output-format", "text", "--no-session-persistence", "--strict-mcp-config", *pick("--model"), "--permission-mode", "acceptEdits" if write else "default",
                "--tools", "Read,Grep,Glob" + (",Edit,Write" if write else "")], text, True
    return [exe, "-p", text, "--output-format", "text", *pick("--model"), "--mode", "accept-edits" if write else "plan", "--print-timeout", f"{seconds}s"], "", True


def can_lead(who):
    """能不能从别家的对话里把它叫起来，当一个组的负责人。要能跑命令，又不用人在旁边点同意。"""
    return who in ("codex", "claude") and bool(tool(who))


def lead(who, folder, more, last, model, thread, text):
    """请另一家来当负责人的命令。返回的和 command 一样。能跑命令，只能写项目文件夹和公司的文件夹；要额外批准的一律不成，不跳过审批。"""
    exe = tool(who) or TOOLS[who]
    pick = lambda flag: [flag, model] if model else []
    if who == "codex":
        return [exe, "exec", "-s", "workspace-write", "-C", folder, "--add-dir", more, *pick("-m"), "--skip-git-repo-check", "--color", "never", "-o", str(last), *(["resume", thread] if thread else []), "-"], text, False
    return [exe, "-p", "--output-format", "text", *pick("--model"), "--permission-mode", "acceptEdits", "--add-dir", more, "--allowedTools", f"Bash({cli('claude')}:*)"], text, True


def busy(who, thread, minutes=10):
    """那边的对话是不是正用着：记录刚写过就算。两头同时往一个对话里写会乱。"""
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    return who == "codex" and bool(thread) and any(time.time() - f.stat().st_mtime < minutes * 60 for f in home.glob(f"sessions/*/*/*/*{thread}.jsonl"))


def ask_codex(seconds=20):
    """问 Codex 还剩多少额度，走它自己的接口，只读。返回 {used, resets（时间戳）, hours（一轮几小时）}；问不到返回空。"""
    if not tool("codex"):
        return None
    try:
        p = subprocess.Popen([tool("codex"), "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
    except OSError:
        return None
    clock = threading.Timer(seconds, p.kill)
    clock.start()

    def send(o):
        p.stdin.write(json.dumps(o) + "\n")
        p.stdin.flush()
    try:
        send({"id": 1, "method": "initialize", "params": {"clientInfo": {"name": SKILL, "title": SKILL, "version": "1"}}})
        for x in p.stdout:
            d = json.loads(x)
            if d.get("id") == 1:
                send({"method": "initialized"})
                send({"id": 2, "method": "account/rateLimits/read"})
            elif d.get("id") == 2:
                r = d["result"]["rateLimits"]
                w = max((r[k] for k in ("primary", "secondary") if r.get(k)), key=lambda v: v.get("windowDurationMins") or 0)
                return {"used": w["usedPercent"], "resets": w["resetsAt"], "hours": round((w.get("windowDurationMins") or 10080) / 60)}
    except (OSError, ValueError, KeyError, TypeError):
        return None
    finally:
        clock.cancel()
        p.kill()
        p.wait()
        for f in (p.stdin, p.stdout):
            with contextlib.suppress(OSError):  # 它要是一启动就退了，没送出去的话会在关的时候再报一次错
                f.close()
    return None
