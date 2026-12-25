# -*- coding: utf-8 -*-
"""公司账本的测试。每个用例用自己的临时目录，不碰真账本。"""
import ast
import datetime as dt
import io
import json
import os
import re
import shutil
import struct
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
import zipfile
import zlib
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock
from urllib.parse import quote, unquote

SCRIPTS = Path(__file__).resolve().parents[1] / "skill/crab-company/scripts"
sys.path.insert(0, str(SCRIPTS))
import ai  # noqa: E402
import app  # noqa: E402
import board  # noqa: E402
import co  # noqa: E402
import lang  # noqa: E402
import looks  # noqa: E402
import sample  # noqa: E402
import words  # noqa: E402
import rulebook  # noqa: E402
import wrapup  # noqa: E402
from sources import mishu  # noqa: E402

NOW = "2026-12-21T17:00:00"
RESET = "2026-12-26T17:00:00"


REAL_ASK = ai.ask_codex


class Base(unittest.TestCase):
    def html(self):
        return board.render(co.load(), {}, co.read_events(99), co.usage_plan(co.load()))

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        h = Path(self.tmp.name)
        for k, v in {"ROOT": h, "HOME": h, "STATE": h / "state.json", "SYNC": h / "sync.json", "EVENTS": h / "events.jsonl",
                     "BOARD": h / "board/index.html", "RUNS": h / "runs", "BULLETIN": h / "public/bulletin.md"}.items():
            p = mock.patch.object(co, k, v); p.start(); self.addCleanup(p.stop)
        p = mock.patch.object(ai, "ask_codex", lambda *a: None); p.start(); self.addCleanup(p.stop)      # 测试不去问真的额度
        p = mock.patch.object(ai, "tool", lambda k: shutil.which(ai.TOOLS.get(k, "")) or ("/x/codex" if k == "codex" else "")); p.start(); self.addCleanup(p.stop)
        p = mock.patch.object(wrapup, "trash", self.trash); p.start(); self.addCleanup(p.stop)                  # 测试不碰真的废纸篓
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "CODEX", "ANTIGRAVITY", "GEMINI", "CO_"))}
        p = mock.patch.dict(os.environ, {**env, "CO_NOW": NOW, "CO_HOME": str(h), "CO_SKILLS": str(h / "skills")}, clear=True); p.start(); self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)

    def trash(self, p):
        self.assertIn(Path(self.tmp.name).resolve(), Path(p).resolve().parents)
        (co.ROOT / "bin").mkdir(exist_ok=True); os.rename(p, co.ROOT / "bin" / Path(p).name)

    def place(self, i):
        """给项目一个自己的文件夹，里面有一个文件。"""
        d = Path(self.tmp.name, "work", i); d.mkdir(parents=True); (d / "a.txt").write_text("x"); return d

    def run_(self, *a, code=0):
        o, e = io.StringIO(), io.StringIO()
        with redirect_stdout(o), redirect_stderr(e):
            r = co.main([str(x) for x in a])
        self.assertEqual(r, code, f"{a}\n{o.getvalue()}{e.getvalue()}")
        self.assertNotIn("看板没画出来", e.getvalue(), a)  # 平时只提醒一句、不连累账本，测试里不能放过
        return o.getvalue() + e.getvalue()

    def skills(self, *names):
        """假装这台电脑上装着这几个 skill。"""
        for n in names:
            d = co.HOME / "skills" / n
            d.mkdir(parents=True, exist_ok=True)
            (d / "SKILL.md").write_text(f"---\nname: {n}\ndescription: {n} 的说明\n---\n", "utf-8")

    def uses(self, i):
        return sorted(k["id"] for k in co.skills_for(co.load(), i))

    def as_session(self, s):
        os.environ["CLAUDE_CODE_HOST_SESSION_ID"] = s

    def firm(self, size="split", auto=True, **ids):
        """搭一个部门，几个能派活的项目。"""
        self.run_("hire", "--as", "partner", "--id", "game", "--name", "游戏部", "--level", "dept", "--kind", "role", "--brief", "x")
        for i, w in (ids or {"p1": 1}).items():
            self.run_("project", "add", "--as", "game", "--id", i, "--name", i, "--goal", "g", "--dir", self.tmp.name, "--state", "active")
            self.run_("project", "set", i, "--as", "game", "--size", size, "--weight", w)
            if not auto:
                self.run_("project", "set", i, "--as", "game", "--auto", "off", "--quote", "先不用")
        self.run_("usage", "--used", 15, "--resets", RESET)

    def qa(self, p="p1"):
        """组里另招一个人来验收。"""
        self.run_("hire", "--as", p, "--id", f"{p}-qa", "--name", "审查员", "--level", "staff", "--brief", "验收")
        return f"{p}-qa"

    def task(self, p="p1", path="a", **kw):
        a = ["task", "add", "--as", p, "--project", p, "--title", "活", "--brief", "b", "--done-when", "d"]
        if path:
            a += ["--path", f"/w/{p}/{path}"]
        for k, v in kw.items():
            for x in v if isinstance(v, list) else [v]:
                a += ["--" + k, x]
        return self.run_(*a).split("\n")[0]


class Org(Base):
    def test_only_direct_reports(self):
        self.firm("teams")
        self.run_("hire", "--as", "p1", "--id", "art", "--name", "美术组", "--level", "team", "--brief", "x")
        self.run_("hire", "--as", "art", "--id", "a1", "--name", "员工", "--level", "staff", "--brief", "x")
        self.run_("dismiss", "--as", "partner", "--id", "a1", "--reason", "r", code=4)   # 越级辞人
        self.run_("hire", "--as", "partner", "--id", "z", "--name", "z", "--level", "staff", "--brief", "x", code=4)
        self.run_("hire", "--as", "a1", "--id", "z", "--name", "z", "--level", "staff", "--brief", "x", code=4)
        self.run_("dismiss", "--as", "art", "--id", "a1", "--reason", "r")

    def test_rename_and_new_duties_keep_everything_else(self):
        self.firm("teams"); self.run_("hire", "--as", "partner", "--id", "video", "--name", "视频部", "--level", "dept", "--kind", "role", "--brief", "x")
        self.run_("hire", "--as", "p1", "--id", "art", "--name", "美术组", "--level", "team", "--brief", "画图"); self.run_("hire", "--as", "art", "--id", "a1", "--name", "员工", "--level", "staff", "--brief", "x")
        self.run_("memory", "add", "--as", "game", "--text", "记着", "--source", "s")
        with co.edit() as s:
            s["org"]["game"]["session"], s["org"]["art"]["session"], s["org"]["a1"]["session"] = "local_g", "local_art", "local_a1"
        was = co.load(); out = self.run_("org", "set", "game", "--as", "partner", "--name", "游戏和视频部", "--brief", "做游戏，也做视频"); s = co.load()
        self.assertTrue(all(x in out for x in ("local_g", "公司·游戏和视频部", "context")) and "local_art" not in out, out)                                                    # 只有名字真变了的对话要改标题
        self.assertEqual((s["org"]["game"]["name"], s["org"]["game"]["brief"]), ("游戏和视频部", "做游戏，也做视频"))
        for x in (was, s):
            x["org"]["game"].update(name="", brief="")
        self.assertEqual([s[k] for k in ("org", "projects", "tasks", "memory", "skills") if k in s], [was[k] for k in ("org", "projects", "tasks", "memory", "skills") if k in was])       # 别的都没动
        self.assertIn("「游戏部」名字改成「游戏和视频部」，职责改成：做游戏，也做视频", [e["what"] for e in co.read_events(5)])
        out = self.run_("org", "set", "art", "--as", "p1", "--name", "画面组"); self.assertTrue("local_art" in out and "local_a1" in out and "local_g" not in out, out)       # 手下的标题里带着组名，一起改
        self.assertEqual(co.load()["org"]["art"]["brief"], "画图")
        self.run_("org", "set", "art", "--as", "partner", "--name", "x", code=4); self.run_("org", "set", "game", "--as", "game", "--brief", "什么都管", code=4)             # 越级不行，也不能给自己加职责
        for bad in (("p1", "--as", "game", "--name", "x"), ("art", "--as", "p1"), ("art", "--as", "p1", "--name", "画面组"), ("art", "--as", "p1", "--name", " ")):
            self.run_("org", "set", *bad, code=2)
        self.run_("dismiss", "--as", "partner", "--id", "video", "--reason", "r"); self.run_("org", "set", "video", "--as", "partner", "--name", "x", code=2)

    def test_size_limits_hiring(self):
        self.firm("solo"); self.qa()                                                                   # 一个人做的项目，只能再招一个来验收
        self.run_("hire", "--as", "p1", "--id", "s", "--name", "s", "--level", "staff", "--brief", "x", code=2)
        self.run_("project", "set", "p1", "--as", "p1", "--size", "split", "--reason", "忙不过来")
        self.run_("hire", "--as", "p1", "--id", "s", "--name", "s", "--level", "staff", "--brief", "x")
        self.run_("hire", "--as", "p1", "--id", "t", "--name", "t", "--level", "team", "--brief", "x", code=2)

    def test_chat_needs_handover(self):
        self.firm()
        self.run_("hire", "--as", "p1", "--id", "s", "--name", "s", "--level", "staff", "--brief", "x", "--kind", "chat")
        self.run_("dismiss", "--as", "p1", "--id", "s", "--reason", "r", code=2)
        self.run_("dismiss", "--as", "p1", "--id", "s", "--reason", "r", "--handover", "h.md")

    def test_session_identity(self):
        self.firm()
        self.run_("bind", "--id", "partner", "--session", "S-boss")
        self.run_("hire", "--as", "partner", "--id", "lab", "--name", "研究部", "--level", "dept", "--kind", "role", "--brief", "x")
        self.run_("bind", "--id", "p1", "--session", "S-p1")
        self.as_session("S-p1")
        self.run_("project", "dissolve", "p1", "--as", "game", "--reason", "r", code=4)    # 下级冒充上级
        self.run_("hire", "--as", "partner", "--id", "z", "--name", "z", "--level", "dept", "--brief", "x", code=4)
        self.run_("hire", "--as", "p1", "--id", "s", "--name", "s", "--level", "staff", "--brief", "x")
        self.as_session("S-boss")
        self.run_("project", "set", "p1", "--as", "p1", "--note", "n", code=4)             # 不替有对话的人做主
        self.run_("project", "set", "p1", "--as", "game", "--note", "n")
        self.run_("bind", "--id", "p1", "--session", "S-new", "--replace")                  # 直接上级（部门，没有单独对话）归合伙人管，可以换人
        self.as_session("S-other")
        self.run_("project", "set", "p1", "--as", "partner", "--note", "n", code=4)
        self.run_("bind", "--id", "partner", "--session", "S-other", code=2)
        self.run_("bind", "--id", "partner", "--session", "S-other", "--replace", code=3)   # 自己封合伙人
        self.as_session("S-new")
        self.run_("bind", "--id", "lab", "--session", "S-new", code=4)                      # 自己升部门

    def test_route(self):
        self.firm("teams")
        self.run_("hire", "--as", "p1", "--id", "art", "--name", "美术组", "--level", "team", "--brief", "x")
        self.run_("hire", "--as", "art", "--id", "a1", "--name", "员工", "--level", "staff", "--brief", "x")
        for scope, who in {"task": "art", "team": "p1", "project": "game", "dept": "partner", "company": "user"}.items():
            self.run_("route", "--from", "a1", "--scope", scope, "--text", "t", "--source", "f")
            i = list(co.load()["issues"].values())[-1]
            self.assertEqual(i["to"], who)
            self.assertEqual(i["cc"], ["partner"] if scope == "project" else [])
        self.assertEqual(len(co.load()["asks"]), 1)
        self.run_("route", "--from", "a1", "--scope", "task", "--text", "长" * 201, "--source", "f", code=2)
        self.run_("issue", "I003", "--as", "p1", "--decision", "没事", code=4)              # 负责人不能自己压下来
        self.run_("issue", "I003", "--as", "game", "--decision", "停")


class Project(Base):
    def test_task_can_wait_for_something_outside(self):
        self.firm(); t = self.task(); hold = ("task", "set", t, "--as", "p1")
        def at(when):
            os.environ["CO_NOW"] = when; self.run_("usage", "--used", 1, "--resets", "2026-12-27T17:00:00-05:00")
        self.assertIn(t, self.run_("next")); at("2026-12-22T09:00:00")
        for bad in (("--wait", "视频公开"), ("--until", "2026-12-23"), ("--wait", "x", "--until", "now"), ("--wait", "x", "--until", "明天"), ("--wait", "x", "--until", "2026-12-22 08:59"), ("--wait", "x", "--until", "2027-02-01"), ("--wait", "长" * 61, "--until", "2026-12-23")):
            self.run_(*hold, *bad, code=2)
        self.assertNotIn("until", co.load()["tasks"][t])
        self.assertIn("2026-12-22 22:30", self.run_(*hold, "--wait", "视频公开", "--until", "2026-12-22 22:30")); self.assertNotIn(t, self.run_("next"))      # 没到时间不派
        b = self.run_("project", "brief", "p1", "--task", t); self.assertIn("在等「视频公开」", b); self.assertNotIn("**这一轮做**\n", b)
        self.assertIn("视频公开", self.run_("task", "start", t, code=2)); self.assertIn("在等：视频公开。12-22 22:30 再看", self.html())
        at("2026-12-22T22:30:00"); self.assertIn(t, self.run_("next")); self.assertIn("先核对等到了没有：视频公开", self.run_("project", "brief", "p1", "--task", t)); self.assertNotIn("在等：视频公开", self.html())
        self.run_(*hold, "--wait", "视频公开", "--until", "2026-12-24"); self.assertEqual(co.load()["tasks"][t]["until"], "2026-12-24 00:00"); self.assertNotIn(t, self.run_("next"))      # 还没等到，再等
        self.run_(*hold, "--until", "now"); self.assertIn(t, self.run_("next")); self.assertNotIn("wait", co.load()["tasks"][t])                                      # 提前等到了
        self.run_(*hold, "--wait", "回信", "--until", "2026-12-23"); at("2026-12-23T00:00:00")
        self.run_("task", "start", t); self.assertNotIn("until", co.load()["tasks"][t]); self.run_(*hold, "--wait", "x", "--until", "2026-12-24", code=2)

    def test_waiting_survives_to_dos_staff_and_replacing(self):
        self.firm("teams", p1=1, p2=1); self.run_("hire", "--as", "p1", "--id", "art", "--name", "美术组", "--level", "team", "--brief", "x"); t = self.task(owner="art"); hold = ("task", "set", t, "--as", "p1"); till = ("--wait", "视频公开", "--until", "2026-12-22 22:30")
        self.run_(*hold, *till); said = self.run_("task", "start", t, code=2); cmd = re.search(r"`python3 \S+co\.py (.+?)`", said)[1].split(); self.assertIn("下一圈就会派", self.run_(*cmd))      # 提示里的命令照着跑得通
        self.run_(*hold, *till); self.run_("ask", "add", "--as", "p1", "--project", "p1", "--kind", "choice", "--title", "选", "--source", "f", "--option", "a", "--option", "b", "--task", t)
        self.run_(*hold, *till, code=2); self.assertNotIn("下一圈", self.run_(*hold, "--until", "now")); self.run_("ask", "answer", "A001", "--pick", 1, "--quote", "a"); self.assertIn(t, self.run_("next"))      # 等用户的时候等到了，也记得下
        self.run_(*hold, *till); add = ("task", "add", "--as", "p1", "--project", "p1", "--title", "新的", "--brief", "b", "--done-when", "d", "--path", "a", "--replaces", t)
        o = self.run_(*add); n = o.split("\n")[0]; self.assertIn("一起等：视频公开", o); self.assertNotIn(n, self.run_("next")); z = self.task(path="z"); self.assertNotIn("until", co.load()["tasks"][z])      # 接替的跟着等，别的不受影响
        self.run_("task", "drop", n, "--as", "p1", "--reason", "r"); self.assertEqual(co.load()["tasks"][t]["wait"], "视频公开")
        self.run_("project", "set", "p2", "--as", "game", "--auto", "off", "--quote", "先不用"); k = self.task("p2"); self.run_("task", "set", k, "--as", "p2", *till); self.assertNotIn("下一圈", self.run_("task", "set", k, "--as", "p2", "--until", "now"))

    def test_task_without_path_only_looks(self):
        self.firm("teams"); add = ("task", "add", "--as", "p1", "--project", "p1", "--title", "t", "--brief", "b", "--done-when", "d")
        o = self.run_(*add); t = o.split("\n")[0]; self.assertIn(f"task set {t} --as p1 --path", o); self.assertIn("只许动：不改任何文件", self.run_("task", "brief", t))
        self.assertEqual(self.run_(*add, "--path", "src").strip(), "T002")                                                            # 写了就不啰嗦
        self.run_("task", "set", t, "--as", "p1", code=2); self.run_("hire", "--as", "p1", "--id", "art", "--name", "美术组", "--level", "team", "--brief", "x"); self.run_("task", "set", t, "--as", "art", "--brief", "x", code=4)
        self.assertIn("整个项目文件夹", self.run_("task", "set", t, "--as", "p1", "--path", ".", "--brief", "改成新的", "--done-when", "过了"))
        b = self.run_("task", "brief", t); self.assertIn("改成新的", b); self.assertIn("做成什么样算完：过了\n只许动：整个项目文件夹", b); self.assertIn("t", co.load()["tasks"][t]["title"])
        self.run_("task", "start", t); self.assertIn("改不了", self.run_("task", "set", t, "--as", "p1", "--brief", "晚了", code=2))
        self.assertIn("同一批文件", self.run_("task", "start", "T002", code=2))                                                      # . 里包含 src

    def test_same_files_however_they_are_written(self):
        s = {"projects": {"p": {"dir": "/w/p"}, "q": {"dir": "/w/q"}, "n": {"dir": ""}}}; T = lambda p, *x: {"project": p, "paths": list(x)}
        for a, b, hit in ((T("p", "."), T("p", "src"), 1), (T("p", "src"), T("p", "/w/p/src/a.py"), 1), (T("p", "src"), T("p", "src2"), 0), (T("p", "src"), T("q", "src"), 0), (T("p", "../q"), T("q", "src"), 1),
                          (T("p"), T("p", "src"), 1), (T("p"), T("q", "src"), 0), (T("n", "."), T("n", "a"), 1), (T("n", "a"), T("p", "a"), 0)):
            self.assertEqual((co.clash(s, a, b), co.clash(s, b, a)), (bool(hit),) * 2, (a, b))

    def test_move_to_another_department(self):
        self.firm(p1=1, p2=1, p3=1); self.run_("hire", "--as", "partner", "--id", "video", "--name", "视频部", "--level", "dept", "--kind", "role", "--brief", "x")
        self.run_("hire", "--as", "p1", "--id", "art", "--name", "美术", "--level", "staff", "--kind", "role", "--brief", "x"); self.run_("bind", "--id", "p1", "--session", "local_p1"); t = self.task(p="p2")
        with co.edit() as s:
            s["skills"] = {k: {"id": k, "what": k, "on": True, "at": {at: True}, "n": 0, "last": ""} for k, at in (("old", "game"), ("new", "video"), ("own", "p1"))}
            s["tasks"]["T900"] = {**s["tasks"][t], "id": "T900", "project": "p1", "owner": "game", "plan": True}; s["tasks"]["T901"] = {**s["tasks"]["T900"], "id": "T901", "state": "doing"}
        self.run_("route", "--from", "art", "--scope", "project", "--text", "x", "--source", "s"); self.run_("route", "--from", "p1", "--scope", "project", "--text", "y", "--source", "s"); before = co.load()
        self.assertIn("game", [i["to"] for i in before["issues"].values()])
        self.run_("project", "move", "p1", "--as", "game", "--to", "video", code=4); self.run_("project", "move", "p1", "--as", "video", "--to", "video", code=4)      # 要两边共同的上级
        self.run_("project", "move", "p1", "没有", "--as", "partner", "--to", "video", code=2); self.assertEqual(co.load()["projects"]["p1"]["dept"], "game")       # 有一个不对就都不动
        for bad in ("p2", "partner"):
            self.run_("project", "move", "p1", "--as", "partner", "--to", bad, code=2)
        self.run_("project", "dissolve", "p3", "--as", "game", "--reason", "r")
        out = self.run_("project", "move", "p1", "p3", "--as", "partner", "--to", "video"); s = co.load()
        self.assertTrue("new" in out and "local_p1" in out, out)
        self.assertEqual([(s["projects"][i]["dept"], s["org"][i]["parent"]) for i in ("p1", "p2", "p3")], [("video", "video"), ("game", "game"), ("video", "video")])     # 归档的也能挪
        self.assertEqual([k["id"] for k in co.skills_for(s, "art")], ["new", "own"]); self.assertEqual([k["id"] for k in co.skills_for(s, "p2")], ["old"])
        self.assertEqual((s["org"]["art"]["parent"], s["org"]["p1"]["session"], s["projects"]["p3"]["state"]), ("p1", "local_p1", "archived"))
        self.assertEqual([s["tasks"][i]["owner"] for i in ("T900", "T901", t)], ["video", "game", "p2"])                                                               # 在做的还归正在做的人交
        self.assertFalse([i for i in s["issues"].values() if "game" in (i["to"], *i["cc"])]); self.assertEqual([e["what"] for e in co.read_events(50) if "视频部" in e["what"] and "p1" in e["what"]], ["从「游戏部」换到「视频部」：p1、p3"])
        self.run_("project", "dissolve", "p1", "--as", "game", "--reason", "r", code=4); self.assertIn("本来就在", self.run_("project", "move", "p1", "--as", "partner", "--to", "video", code=2))
        self.assertIn("本来就在", self.run_("project", "move", "p1", "p2", "--as", "partner", "--to", "video")); self.assertEqual(co.load()["projects"]["p2"]["dept"], "video")
        self.run_("ask", "answer", next(k["id"] for k in co.load()["asks"].values() if k.get("dissolve")), "--pick", 4, "--quote", "留着"); self.assertNotEqual(co.load()["projects"]["p3"]["state"], "archived")
        self.run_("dismiss", "--id", "video", "--as", "partner", "--reason", "r", "--with-team"); self.run_("project", "move", "p1", "--as", "partner", "--to", "video", code=2)      # 不在岗的部门不收

    def test_id_cannot_shadow_org(self):
        self.firm()
        for i in ("partner", "user", "game", "p1"):
            self.run_("project", "add", "--as", "game", "--id", i, "--name", "x", "--goal", "g", code=2)
        self.run_("hire", "--as", "partner", "--id", "p1", "--name", "x", "--level", "dept", "--brief", "x", code=2)

    def test_intake(self):
        self.firm()
        self.run_("project", "add", "--as", "game", "--id", "n", "--name", "新", "--goal", "g", "--dir", self.tmp.name)
        self.run_("project", "check", "n", "--as", "game", "--novelty", "没人做过", "--judge", "machine", "--size", "solo", "--need", "一张 GPU")
        self.run_("project", "approve", "n", "--as", "game", code=2)
        self.run_("project", "check", "n", "--as", "game", "--resources", "缺 GPU", "--stop", "两周没进展")
        self.run_("project", "approve", "n", "--as", "game", code=3)                       # 等用户确认资源
        self.run_("ask", "answer", "A001", "--pick", 1, "--quote", "能")
        self.run_("project", "approve", "n", "--as", "n", code=4)
        self.run_("project", "approve", "n", "--as", "game")
        self.assertEqual(co.load()["projects"]["n"]["state"], "active")

    def test_projects_keep_going_by_default(self):
        self.firm()
        self.run_("project", "add", "--as", "game", "--id", "n", "--name", "新", "--goal", "g", "--dir", self.tmp.name)
        self.run_("project", "check", "n", "--as", "game", "--novelty", "x", "--resources", "够", "--judge", "machine", "--size", "solo", "--stop", "x")
        self.run_("project", "approve", "n", "--as", "game")
        s = co.load(); self.assertEqual((s["projects"]["n"]["auto"], s["asks"], s["config"]["autopilot"]), (True, {}, False))      # 不再问；没人在时定时醒来的总开关还是用户自己开
        for i, off in (("old", False), ("shut", True)):                                                         # 旧账本里登记时都关着：立项就打开；用户亲口关过的不动
            self.run_("project", "add", "--as", "game", "--id", i, "--name", i, "--goal", "g", "--dir", str(Path(self.tmp.name, i)))
            if off:
                self.run_("project", "set", i, "--as", "game", "--auto", "off", "--quote", "先不用")
            else:
                with co.edit() as s:
                    s["projects"][i]["auto"] = False
            self.run_("project", "check", i, "--as", "game", "--novelty", "x", "--resources", "够", "--judge", "machine", "--size", "solo", "--stop", "x")
            self.assertIn("还关着" if off else "默认自动往下做", self.run_("project", "approve", i, "--as", "game")); self.assertEqual(co.load()["projects"][i]["auto"], not off)
        self.run_("project", "set", "n", "--as", "game", "--auto", "off", code=3); self.run_("project", "set", "n", "--as", "game", "--auto", "off", "--quote", "先不用")
        self.run_("ask", "add", "--as", "game", "--kind", "choice", "--title", "旧的", "--source", "f", "--project", "n", "--option", "自动往下做", "--option", "先不用")
        with co.edit() as s:
            s["asks"]["A001"].update(autorun=True, master=True)                               # 以前挂出去、还没答的，照样能答
        self.run_("ask", "answer", "A001", "--quote", "嗯", code=2)                          # 听不清不算
        self.run_("ask", "answer", "A001", "--pick", 1, "--quote", "自动")
        s = co.load(); self.assertTrue(s["projects"]["n"]["auto"] and s["config"]["autopilot"])

    def test_lead_goes_round_after_round(self):
        self.firm(); self.task(); go = "一轮接一轮往下做"
        self.assertNotIn(go, self.run_("project", "brief", "p1"))                             # 子代理当负责人的，只走一轮
        self.run_("bind", "--id", "p1", "--session", "local_p", "--quote", "x"); self.as_session("local_p")
        out = self.run_("project", "brief", "p1"); self.assertIn(go, out); self.assertIn("listen --as p1", out)
        self.run_("project", "set", "p1", "--as", "p1", "--auto", "off", "--quote", "先不用"); self.assertNotIn(go, self.run_("project", "brief", "p1"))

    def test_dissolve_and_keep(self):
        self.firm()
        t = self.task()
        f = Path(self.tmp.name, "keep.txt"); f.write_text("x")
        self.run_("project", "dissolve", "p1", "--as", "p1", "--reason", "r", code=4)
        self.run_("project", "dissolve", "p1", "--as", "game", "--reason", "撞题")
        s = co.load()
        self.assertEqual((s["projects"]["p1"]["state"], s["tasks"][t]["state"]), ("archived", "dropped"))
        self.assertTrue(f.exists())
        self.run_("ask", "answer", "A001", "--pick", 4, "--quote", "再试试")
        s = co.load()
        self.assertEqual((s["projects"]["p1"]["state"], s["tasks"][t]["state"], s["org"]["p1"]["status"]), ("active", "todo", "on")); self.assertTrue(f.exists())

    def test_owner_cannot_raise_budget(self):
        self.firm()
        self.run_("project", "set", "p1", "--as", "p1", "--weight", 9, code=4)
        self.run_("project", "set", "p1", "--as", "game", "--auto", "off", code=3)


class WrapUp(Base):
    """解散以后的收尾：归档、放弃、移出公司。"""
    def setUp(self):
        super().setUp(); self.firm(p1=1, p2=1); self.dir = Path(self.tmp.name, "work", "树 1"); self.dir.mkdir(parents=True)
        self.run_("project", "set", "p1", "--as", "p1", "--dir", self.dir)
        for f, n in (("src/a.js", 10), ("说明.md", 5), ("out/成片.mp4", 3000), ("out/小图.png", 20), ("node_modules/x/i.js", 9), (".DS_Store", 1)):
            p = self.dir / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(os.urandom(n))
        (self.dir / "run.sh").write_text("echo 1"); (self.dir / "run.sh").chmod(0o755); (self.dir / "link").symlink_to("src")
        (self.dir / ".gitignore").write_text("out/\nnode_modules/\n.DS_Store\n")
        for c in (["init", "-q"], ["config", "maintenance.auto", "false"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "第一版"]):
            subprocess.run(["git", "-C", str(self.dir), *c], check=True)  # 关掉后台整理：不然提交完会冒出临时的锁文件，「只看不动」就对不上
        p = mock.patch.object(wrapup, "BIG", 1000); p.start(); self.addCleanup(p.stop)

    def chat(self):
        self.run_("bind", "--id", "p1", "--session", "local_p1")

    def close(self, how, *more, code=0):
        return self.run_("project", "dissolve", "p1", "--as", "game", "--reason", "做完了", "--how", how, "--quote", "收了吧", *more, code=code)

    def p1(self):
        return co.load()["projects"]["p1"]

    def test_pack_keeps_the_source(self):
        self.chat(); out = self.close("pack"); p, f = self.p1(), co.ROOT / "archive/p1-2026-12-21.zip"
        self.assertIn("成片.mp4", out); self.assertFalse(self.dir.exists()); self.assertTrue((co.ROOT / "bin/树 1/out/成片.mp4").exists())
        with zipfile.ZipFile(f) as z:
            got, note = {x.split("/", 1)[-1] for x in z.namelist() if ".git/" not in x}, z.read("归档说明.txt").decode()
            self.assertTrue([x for x in z.namelist() if ".git/" in x])
        self.assertEqual(got, {"src/a.js", "说明.md", "out/小图.png", "run.sh", "link", ".gitignore", "归档说明.txt"})
        self.assertTrue("做完了" in note and str(self.dir) in note and "node_modules" in note, note)
        self.assertEqual((p["dir"], p["gone"]["from"], p["pack"]["file"]), ("", str(self.dir), str(f)))
        s = co.load(); self.assertEqual((s["org"]["p1"]["status"], s["org"]["p1"]["session"], [x["state"] for x in s["org"]["p1"]["past"]]), ("left", "", [""]))  # 归档的还写交接
        h = self.html(); self.assertNotIn('href="#p/p1"', h); self.assertIn('class="arc"', h); self.assertEqual(co.todo_list(s), [])
        self.run_("project", "restore", "p1", "--as", "game", "--quote", "又要用了"); p = self.p1()
        self.assertEqual((p["dir"], p["state"], co.load()["org"]["p1"]["status"], "end" in p), (str(self.dir), "active", "on", False))
        self.assertTrue(os.access(self.dir / "run.sh", os.X_OK)); self.assertEqual(os.readlink(self.dir / "link"), "src")
        self.assertEqual(subprocess.run(["git", "-C", str(self.dir), "status", "-s"], capture_output=True, text=True).stdout, ""); self.assertIn('href="#p/p1"', self.html())

    def test_pack_can_name_big_files(self):
        with mock.patch.object(wrapup, "HIST", 10):
            self.close("pack", "--keep-file", "没有.mp4", code=2); self.assertTrue(self.dir.exists()); self.assertIn("没有.mp4", self.run_("context"))
            self.run_("project", "close", "p1", "--as", "game", "--how", "pack", "--quote", "带上成片", "--keep-file", "out/成片.mp4")
        with zipfile.ZipFile(self.p1()["pack"]["file"]) as z:
            self.assertTrue("树 1/out/成片.mp4" in z.namelist() and not [x for x in z.namelist() if ".git/" in x]); self.assertIn("第一版", z.read("归档说明.txt").decode())
        self.assertNotIn("还没收拾完", self.run_("context"))

    def test_pack_without_git_can_leave_things_out(self):
        shutil.rmtree(self.dir / ".git"); (self.dir / "outer").mkdir(); (self.dir / "outer/b.txt").write_text("b")
        self.close("pack", "--skip-file", "没有", code=2); self.assertTrue(self.dir.exists())
        self.run_("project", "close", "p1", "--as", "game", "--how", "pack", "--quote", "成片不要", "--skip-file", "out/", "--skip-file", "说明.md")
        with zipfile.ZipFile(self.p1()["pack"]["file"]) as z:
            self.assertEqual({x.split("/", 1)[-1] for x in z.namelist()}, {"src/a.js", "outer/b.txt", "run.sh", "link", ".gitignore", "归档说明.txt"})                 # 名字开头一样的不会跟着漏掉
            self.assertIn("out", z.read("归档说明.txt").decode())

    def test_the_department_looks_first_and_the_partner_only_assigns(self):
        look = lambda who, code=0: self.run_("project", "close", "p1", "--as", who, "--look", code=code)
        before = sorted(str(x) for x in self.dir.rglob("*")); out = look("game")
        self.assertIn("你是「游戏部」的领导", out); self.assertIn("project dissolve p1 --as game --reason", out); self.assertIn("归档不带", out); self.assertIn("out/成片.mp4", out[out.index("归档不带"):])
        self.assertIn("子代理", look("partner", 4)); self.assertIn("flow close --as game", look("partner", 4)); look("p1", 4)
        self.assertEqual(sorted(str(x) for x in self.dir.rglob("*")), before); self.assertEqual(self.p1()["state"], "active")                                             # 只看不动
        self.run_("project", "dissolve", "p1", "--as", "game", "--reason", "做完了"); self.assertIn("project close p1 --as game --how", look("game")); self.assertIn("做完了", look("game"))
        for c in ("close", "restore"):
            self.assertIn("游戏部", self.run_("project", c, "p1", "--as", "partner", *(["--how", "drop"] if c == "close" else []), "--quote", "收了吧", code=4))
        shutil.rmtree(self.dir / ".git"); self.assertIn("--skip-file", look("game")); self.run_("project", "close", "p1", "--as", "game", "--how", "drop", "--quote", "删"); look("game", 2)

    def test_unfinished_work_stops_with_the_project_and_comes_back(self):
        self.run_("project", "set", "p1", "--as", "game", "--dir", ""); q = self.qa(); T = {}
        for n, kw in (("doing", {}), ("review", {}), ("look", {"judge": "user"}), ("waiting", {}), ("todo", {}), ("done", {}), ("dropped", {})):
            T[n] = self.task(title=n, path=n, **kw)
        for n in ("doing", "review", "look", "done"):
            self.run_("task", "start", T[n])
        for n in ("review", "look", "done"):
            self.run_("task", "submit", T[n], "--summary", "s", "--source", "f")
        self.run_("task", "review", T["done"], "--as", q, "accept", "--evidence", "e"); self.run_("task", "drop", T["dropped"], "--as", "p1", "--reason", "r")
        self.run_("ask", "add", "--as", "p1", "--project", "p1", "--kind", "confirm", "--title", "行吗", "--source", "x", "--task", T["waiting"])
        with co.edit() as s:
            s["tasks"][T["dropped"]]["was"] = "active"                                                              # 拆活的那种会记项目当时的状态，不能当成活的状态放回去
        now = lambda: {n: co.load()["tasks"][i]["state"] for n, i in T.items()}; asks = lambda: [k["title"] for _, _, k in co.todo_list(co.load())]
        old, seen = now(), asks(); self.assertEqual((old["doing"], old["review"], old["look"], old["waiting"], len(seen)), ("doing", "review", "review", "waiting", 2))
        self.run_("project", "dissolve", "p1", "--as", "game", "--reason", "r"); self.assertEqual(now()["doing"], "doing")   # 只是停工，用户可能挽留
        self.run_("project", "close", "p1", "--as", "game", "--how", "keep", "--quote", "移出去")
        self.assertEqual(now(), {**dict.fromkeys(T, "dropped"), "done": "done"}); self.assertEqual(asks(), []); self.assertNotIn("件没做完", self.run_("context")); self.assertNotIn(T["doing"] + " p1", co.bulletin(co.load(), {}))
        self.run_("project", "restore", "p1", "--as", "game", "--quote", "又要用了"); self.assertEqual((now(), asks()), ({**old, "doing": "todo"}, seen))
        k = next(k for k, v in co.load()["asks"].items() if v["title"] == "行吗"); self.run_("ask", "answer", k, "--quote", "行"); self.assertEqual(now()["waiting"], "todo")

    def test_nothing_waits_for_an_answer_that_cannot_come(self):
        self.run_("project", "set", "p1", "--as", "game", "--dir", ""); a, b = self.task(title="a", path="a"), self.task(title="b", path="b")
        self.close("keep")
        with co.edit() as s:                                                                                        # 以前收过尾的：记在 was 里，待办已经关掉
            for i, x in ((a, "waiting"), (b, "blocked")):
                s["tasks"][i].pop("held"); s["tasks"][i]["was"] = x
        self.run_("project", "restore", "p1", "--as", "game", "--quote", "又要用了"); self.assertEqual([co.load()["tasks"][i]["state"] for i in (a, b)], ["todo", "blocked"])

    def test_wrapping_up_falls_to_whoever_is_left(self):
        self.run_("project", "dissolve", "p1", "--as", "game", "--reason", "r")
        with co.edit() as s:
            s["org"]["game"]["status"] = "left"
        self.assertIn("归档会带", self.run_("project", "close", "p1", "--as", "partner", "--look"))

    def test_drop_leaves_nothing_on_the_board(self):
        self.chat(); self.run_("project", "dissolve", "p1", "--as", "game", "--reason", "不要了", "--how", "drop"); k = co.load()["asks"]["A001"]
        self.assertEqual((k["ends"], k["best"]), (["pack", "drop", "keep", "stay"], k["options"][1])); self.assertIn("树 1", k["options"][1]); self.assertTrue(self.dir.exists())
        self.run_("ask", "answer", "A001", "--quote", "随便", code=2); self.run_("ask", "answer", "A001", "--pick", 2, "--quote", "删了")
        self.assertFalse(self.dir.exists()); self.assertFalse((co.ROOT / "archive").exists()); self.assertFalse((co.ROOT / "projects/p1").exists())
        s, h = co.load(), self.html(); self.assertEqual(s["org"]["p1"]["past"][0]["state"], "ready")                                                     # 不用写交接
        for x in ('href="#p/p1"', 'class="arc"', '"p1":'):
            self.assertNotIn(x, h)
        self.run_("project", "restore", "p1", "--as", "game", "--quote", "后悔了", code=2); os.rename(co.ROOT / "bin/树 1", self.dir)
        self.run_("project", "restore", "p1", "--as", "game", "--quote", "放回来了"); self.assertEqual(self.p1()["dir"], str(self.dir))

    def test_keep_touches_nothing(self):
        self.chat(); self.close("keep"); self.assertTrue((self.dir / "out/成片.mp4").exists()); self.assertEqual((self.p1()["dir"], co.load()["org"]["p1"]["past"]), (str(self.dir), []))
        self.assertNotIn('href="#p/p1"', self.html())

    def test_only_the_user_decides(self):
        d = ("project", "dissolve", "p1", "--as", "game", "--reason", "r"); c = ("project", "close", "p1", "--as", "game")
        self.run_(*d, "--quote", "收", code=2); self.run_(*d); self.run_(*d, code=2)                                                                      # 再解散一次不会把原来的状态盖掉
        self.run_(*c, "--how", "drop", code=3); self.run_(*c, code=3); self.run_("project", "close", "p2", "--as", "game", "--how", "drop", "--quote", "删", code=2)
        self.run_("project", "close", "p1", "--as", "p2", "--how", "drop", "--quote", "删", code=4); self.assertTrue(self.dir.exists()); self.assertEqual(self.p1()["was"], "active")

    def test_folders_that_must_not_go(self):
        why = lambda d: wrapup.unsafe(Path(d), [("「p2」", self.dir / "src")])
        self.assertIn("p2", why(self.dir)); self.assertEqual(why(self.dir / "out"), "")
        for d in (Path.home(), Path.home() / "Documents", "/"):
            self.assertIn("系统", why(d))
        ln = self.dir.parent / "ln"; ln.symlink_to(self.dir); self.assertIn("替身", why(ln))
        subprocess.run(["git", "-C", str(self.dir), "worktree", "add", "-q", str(self.dir.parent / "wt")], check=True, capture_output=True); self.assertIn("工作副本", wrapup.unsafe(self.dir, []))
        self.run_("project", "set", "p1", "--as", "game", "--dir", self.tmp.name); self.assertIn("账本", self.close("drop", code=2)); self.assertTrue(co.STATE.exists())  # 账本所在的文件夹
        self.assertIn("stuck", self.p1()); self.assertIn("project close p1", self.run_("context")); self.assertNotIn('href="#p/p1"', self.html())

    def test_changing_files_stop_the_pack(self):
        real = zipfile.ZipFile.testzip
        def busy(z):
            (self.dir / "src/a.js").write_text("改了"); return real(z)
        with mock.patch.object(zipfile.ZipFile, "testzip", busy):
            self.assertIn("还在变", self.close("pack", code=2))
        self.assertTrue(self.dir.exists()); self.assertEqual(list((co.ROOT / "archive").iterdir()), []); self.run_("project", "close", "p1", "--as", "game"); self.assertFalse(self.dir.exists())

    def test_demo_and_app(self):
        with mock.patch.dict(os.environ, {"CO_NO_FILES": "1"}):
            self.assertIn("演示", self.close("drop"))
        self.assertTrue(self.dir.exists())
        with mock.patch.dict(os.environ, {"CO_APP": "1"}), mock.patch.object(subprocess, "Popen") as m:
            co.tidy_now(self.p1()); self.assertEqual(m.call_args[0][0][3:], ["project", "close", "p1", "--as", "game"])                                # app 里放到后台做
            co.tidy_now({**self.p1(), "dir": "~/Documents/x"}); self.assertEqual(m.call_count, 1)

    def test_old_ledger_answers(self):
        self.run_("project", "dissolve", "p1", "--as", "game", "--reason", "r")
        with co.edit() as s:
            s["asks"]["A001"]["options"] = ["同意归档", "挽留，再试一次"]; del s["asks"]["A001"]["ends"]
        self.run_("ask", "answer", "A001", "--pick", 1, "--quote", "好"); self.assertTrue(self.dir.exists()); self.assertIn('href="#p/p1"', self.html())


class Work(Base):
    def test_flow_and_reviewer(self):
        self.firm()
        t = self.task()
        self.run_("task", "start", t)
        self.run_("task", "submit", t, "--summary", "长" * 201, "--source", "f", code=2)
        self.run_("hire", "--as", "partner", "--id", "lab", "--name", "研究部", "--level", "dept", "--kind", "role", "--brief", "x")
        self.run_("bind", "--id", "lab", "--session", "S-lab"); self.as_session("S-lab")
        self.run_("task", "submit", t, "--summary", "冒充", "--source", "f", code=4)        # 别的部门替人交活
        del os.environ["CLAUDE_CODE_HOST_SESSION_ID"]
        self.run_("task", "submit", t, "--summary", "好了", "--source", "f", "--tokens", 1000)
        self.run_("task", "review", t, "--as", "lab", "accept", "--evidence", "e", code=4)  # 别的部门来验收
        for boss in ("game", "partner"):
            self.assertIn("project tell p1", self.run_("task", "review", t, "--as", boss, "accept", "--evidence", "e", code=4))      # 上级不验收
        self.assertIn("hire --as p1", self.run_("task", "review", t, "--as", "p1", "accept", "--evidence", "e", code=4))   # 自己验收自己
        q = self.qa(); self.run_("task", "review", t, "--as", q, "accept", code=2)                   # 没写依据
        self.run_("task", "review", t, "--as", q, "accept", "--evidence", "跑了测试")
        self.assertEqual(co.load()["tasks"][t]["state"], "done")

    def test_retry_cap(self):
        self.firm(); q = self.qa()
        t = self.task()
        for i in range(3):
            self.run_("task", "start", t)
            self.run_("task", "submit", t, "--summary", "s", "--source", "f")
            self.run_("task", "review", t, "--as", q, "reject", "--reason", "不对")
        s = co.load()
        self.assertEqual(s["tasks"][t]["state"], "blocked")
        self.assertEqual(len(s["issues"]), 1)
        self.run_("task", "start", t, code=2)

    def test_no_two_writers(self):
        self.firm()
        a, b, c = self.task(path="src"), self.task(path="src/ui"), self.task(path="srcs")
        self.run_("task", "start", a)
        self.run_("task", "start", b, code=2)
        self.run_("task", "start", c)

    def test_fair_share(self):
        self.firm(p1=3, p2=1)
        for i in range(8):
            self.task("p1", f"d{i}"); self.task("p2", f"d{i}")
        got = [t["project"] for t, _ in co.pick(co.load(), 8)]
        self.assertEqual((got.count("p1"), got.count("p2")), (6, 2))

    def test_user_judged_goes_to_board(self):
        self.firm()
        t = self.task(judge="user")
        self.run_("task", "start", t)
        self.run_("task", "submit", t, "--summary", "小样", "--source", "f")
        self.run_("task", "review", t, "--as", "game", "accept", "--evidence", "e", code=3)
        self.run_("ask", "answer", "A001", "--quote", "挺好", code=2)                       # 没选明白，不猜
        self.run_("ask", "answer", "A001", "--pick", 2, "--quote", "头发不对")
        self.assertEqual(co.load()["tasks"][t]["state"], "todo")
        self.assertIn("头发不对", co.brief(co.load(), co.load()["tasks"][t]))

    def test_waiting_does_not_block_others(self):
        self.firm()
        a, b = self.task(path="a"), self.task(path="b")
        self.run_("ask", "add", "--as", "p1", "--kind", "confirm", "--title", "发布", "--source", "f", "--task", a)
        self.assertEqual([t["id"] for t, _ in co.pick(co.load(), 3)], [b])

    def test_auto_off_not_picked(self):
        self.firm(auto=False)
        t = self.task()
        self.assertEqual(co.pick(co.load(), 3), [])
        self.run_("task", "start", t, code=5)
        self.run_("task", "start", t, "--manual")


class Plan(Base):
    def tick(self):
        return self.run_("tick", "begin")

    def setUp(self):
        super().setUp()
        self.firm(); self.run_("config", "autopilot", "on", "--quote", "开")

    def test_empty_project_plans_first_then_works(self):
        self.assertIn("想下一步", self.tick()); self.tick()
        self.assertEqual(len(co.load()["tasks"]), 1)                                       # 不重复派
        self.assertIn("task add --as p1", self.run_("task", "brief", "T001"))
        self.run_("task", "start", "T001")
        self.assertIn("退回", self.run_("task", "submit", "T001", "--summary", "想好了", "--source", "f"))  # 光说不登记不算
        self.run_("task", "start", "T001"); t = self.task()
        self.assertIn(t, self.run_("task", "submit", "T001", "--summary", "拆了一件", "--source", "f"))
        self.assertEqual(co.load()["tasks"]["T001"]["state"], "done")
        self.assertIn("「活」", self.tick())
        self.run_("task", "start", t); self.run_("task", "submit", t, "--summary", "s", "--source", "f")
        self.assertIn(f"要验收 {t}", self.tick()); self.run_("task", "review", t, "--as", self.qa(), "accept", "--evidence", "跑了")
        self.assertIn("想下一步", self.tick())                                             # 做完了接着想

    def test_does_not_go_around_an_open_question(self):
        self.run_("ask", "add", "--as", "p1", "--project", "p1", "--kind", "choice", "--title", "还做不做", "--source", "f", "--option", "收窄后继续", "--option", "不做了")
        self.assertNotIn("想下一步", self.tick()); self.assertIn("答了再排", self.run_("project", "brief", "p1")); t = self.task(); self.assertIn("「活」", self.tick())      # 没答不另找活；手上登记好的照做
        self.run_("task", "drop", t, "--as", "p1", "--reason", "不要了"); self.run_("ask", "answer", "A001", "--pick", 1, "--quote", "收窄吧"); self.assertIn("想下一步", self.tick()); self.assertNotIn("答了再排", self.run_("project", "brief", "p1"))

    def test_turning_it_on_settles_the_old_question(self):
        for i, on in (("A001", True), ("A002", False)):
            self.run_("ask", "add", "--as", "game", "--project", "p1", "--kind", "choice", "--title", "自动往下做吗", "--source", "f", "--option", "自动往下做", "--option", "先不用")
            with co.edit() as s:
                s["asks"][i].update(autorun=True)
            self.assertIn(i, self.run_("project", "set", "p1", "--as", "game", "--auto", "on" if on else "off", "--quote", "都这样")); k = co.load()["asks"][i]
            self.assertEqual((k["state"], k["answer"], k["quote"]), ("done", "自动往下做" if on else "先不用", "都这样"))

    def test_waits_for_user_boss_or_rest(self):
        self.tick(); self.run_("task", "start", "T001")
        self.run_("ask", "add", "--as", "p1", "--project", "p1", "--kind", "choice", "--title", "选", "--source", "f", "--option", "a", "--option", "b")
        self.run_("task", "submit", "T001", "--summary", "s", "--source", "f")
        self.assertIn("没有能自动做的活", self.tick())
        self.run_("ask", "answer", "A001", "--pick", 1, "--quote", "a")
        self.assertIn("T002", self.tick()); self.run_("task", "start", "T002")
        self.run_("route", "--from", "p1", "--scope", "project", "--text", "目标到了", "--source", "f")
        self.run_("task", "submit", "T002", "--summary", "s", "--source", "f")
        self.assertIn("没有能自动做的活", self.tick())
        self.run_("issue", "I001", "--as", "game", "--decision", "先维护")
        self.assertIn("T003", self.tick()); self.run_("task", "start", "T003")
        self.run_("project", "set", "p1", "--as", "p1", "--rest", 7, code=2)
        self.run_("project", "set", "p1", "--as", "p1", "--rest", 7, "--reason", "等玩家反馈")
        self.run_("task", "submit", "T003", "--summary", "s", "--source", "f")
        self.assertIn("没有能自动做的活", self.tick())
        os.environ["CO_NOW"] = "2026-12-29T17:00:00"; self.run_("usage", "--used", 1, "--resets", "2027-01-02T17:00:00-05:00")
        self.assertIn("T004", self.tick())

    def test_new_project_goes_through_feasibility(self):
        self.run_("project", "set", "p1", "--as", "p1", "--rest", 7, "--reason", "r")
        self.run_("project", "add", "--as", "game", "--id", "n", "--name", "新", "--goal", "g", "--dir", self.tmp.name)
        self.run_("project", "set", "n", "--as", "game", "--auto", "off", "--quote", "先不用"); self.assertIn("没有能自动做的活", self.tick())      # 关掉的不动
        self.run_("project", "set", "n", "--as", "game", "--auto", "on", "--quote", "开")
        self.assertIn("可行性调研", self.tick()); self.run_("task", "start", "T001")
        self.run_("project", "check", "n", "--as", "game", "--novelty", "没有", "--resources", "够", "--judge", "machine", "--size", "solo", "--stop", "两周")
        self.run_("project", "approve", "n", "--as", "game")
        self.assertIn("进行中", self.run_("task", "submit", "T001", "--summary", "s", "--source", "f"))
        self.assertIn("想下一步", self.tick()); self.assertIn("两周", self.run_("task", "brief", "T002"))

    def test_leader_with_own_chat_is_told_once_a_day(self):
        self.run_("bind", "--id", "p1", "--session", "S-p1")
        self.assertIn("S-p1", self.tick()); self.assertNotIn("S-p1", self.tick()); self.assertFalse(co.load()["tasks"])

    def test_keep_brings_team_back_and_rethinks(self):
        self.run_("project", "set", "p1", "--as", "game", "--size", "teams")
        for i in ("art", "old"):
            self.run_("hire", "--as", "p1", "--id", i, "--name", i, "--level", "team", "--brief", "x")
        self.run_("dismiss", "--as", "p1", "--id", "old", "--reason", "早就走了"); t = self.task()
        self.run_("project", "dissolve", "p1", "--as", "game", "--reason", "撞题")
        self.run_("ask", "answer", "A001", "--pick", 4, "--quote", "再试试")
        s = co.load()
        self.assertEqual([s["org"][i]["status"] for i in ("p1", "art", "old")], ["on", "on", "left"]); self.assertTrue(s["projects"]["p1"]["auto"])
        out = self.tick(); self.assertIn("想下一步", out); self.assertNotIn("「活」", out)   # 旧的活先不动
        self.assertIn("撞题", self.run_("task", "brief", "T002"))
        self.run_("task", "drop", t, "--as", "p1", "--reason", "换做法"); self.assertEqual(co.load()["tasks"][t]["state"], "dropped")


class Memory(Base):
    def test_each_level_writes_its_own(self):
        self.firm()
        self.run_("hire", "--as", "p1", "--id", "w", "--name", "小工", "--level", "staff", "--brief", "x")
        add = lambda who, text, **k: self.run_("memory", "add", "--as", who, "--text", text, "--source", "f", **k)
        add("partner", "公司的事"); add("game", "部门的事"); add("p1", "项目的坑"); add("w", "员工的", code=4)
        add("p1", "项目的坑", code=2); add("p1", "联系 a@b.com", code=3)
        out = self.run_("memory", "show", "p1")
        self.assertTrue(out.index("项目的坑") < out.index("部门的事") < out.index("公司的事"))
        t = self.task(); s = co.load()
        self.assertIn("部门的事", co.brief(s, s["tasks"][t]))
        out = co.brief(s, s["tasks"][t], "codex"); self.assertIn("项目的坑", out); self.assertNotIn("部门的事", out); self.assertNotIn("公司的事", out)
        self.run_("memory", "drop", "--as", "p1", "--n", 1, "--reason", "过时"); self.assertNotIn("项目的坑", self.run_("memory", "show", "p1"))


class Skills(Base):
    """skill 当插件：挂在公司、部门、项目，新项目自动带上，能换能停。"""
    def setUp(self):
        super().setUp()
        self.firm(p1=1, p2=1)
        self.skills("proof", "proof2", "draw")

    def test_new_projects_get_them_and_nearest_level_wins(self):
        self.run_("skill", "use", "proof", "--as", "game", "--what", "写证明")
        self.run_("skill", "use", "draw", "--as", "partner")
        self.assertIn("proof", self.run_("project", "add", "--as", "game", "--id", "p3", "--name", "p3", "--goal", "g", "--dir", self.tmp.name))
        self.assertEqual([self.uses(i) for i in ("p1", "p3", "game")], [["draw", "proof"]] * 3)
        self.run_("skill", "stop", "proof", "--as", "p1")
        self.run_("skill", "stop", "draw", "--as", "game", "--at", "p2")
        self.assertEqual([self.uses(i) for i in ("p1", "p2", "p3")], [["draw"], ["proof"], ["draw", "proof"]])
        self.run_("skill", "stop", "proof", "--as", "p1", code=2)                 # 本来就没用
        self.run_("skill", "stop", "proof", "--as", "game")                       # 部门撤了，「p1 除外」也不用留
        self.assertEqual(co.load()["skills"]["proof"]["at"], {})
        self.assertIn("proof", self.run_("skill", "list"))                        # 库里还在

    def test_swap_goes_to_the_same_places(self):
        self.run_("skill", "use", "proof", "--as", "game"); self.run_("skill", "use", "proof", "--as", "partner")
        self.run_("skill", "stop", "proof", "--as", "p2")
        self.run_("skill", "swap", "proof", "proof2", "--as", "partner")
        self.assertEqual([self.uses(i) for i in ("partner", "game", "p1", "p2")], [["proof2"]] * 3 + [[]])
        self.run_("skill", "swap", "proof", "draw", "--as", "game", code=2)

    def test_switch_off_keeps_the_places(self):
        self.run_("skill", "use", "proof", "--as", "game")
        self.run_("skill", "off", "proof"); self.assertEqual(self.uses("p1"), [])
        self.run_("skill", "on", "proof"); self.assertEqual(self.uses("p1"), ["proof"])

    def test_only_installed_and_only_your_own(self):
        self.run_("skill", "use", "nope", "--as", "partner", code=2)
        self.run_("skill", "use", "proof", "--as", "p1", "--at", "game", code=4)
        self.run_("skill", "use", "proof", "--as", "p1", "--at", "p2", code=4)
        self.run_("hire", "--as", "p1", "--id", "a1", "--name", "员工", "--level", "staff", "--brief", "x")
        self.run_("skill", "use", "proof", "--as", "a1", code=4)
        self.assertEqual(co.load()["skills"], {})

    def test_brief_tells_each_ai_in_its_way(self):
        self.run_("skill", "use", "proof", "--as", "game", "--what", "写证明")
        t = self.task(worker=["claude", "codex", "gemini"])
        f = str(co.HOME / "skills/proof/SKILL.md")
        s = co.load()
        self.assertIn("Skill 工具", co.skill_lines(s, "p1")); self.assertIn(f, self.run_("task", "brief", t))
        self.assertIn(f, co.skill_lines(s, "p1", "codex")); self.assertNotIn("Skill 工具", co.skill_lines(s, "p1", "codex"))
        self.assertEqual(co.skill_lines(s, "p1", "gemini"), "")
        self.run_("task", "start", t); self.assertEqual(co.load()["skills"]["proof"]["n"], 1)
        shutil.rmtree(co.HOME / "skills/proof")                                   # 用户卸掉了：不拦活，说一声
        self.assertIn("找不到它", self.run_("task", "brief", t))
        self.run_("bind", "--id", "p1", "--session", "local_x"); self.as_session("local_x")
        self.assertIn("proof", self.run_("context"))

    def test_reads_real_places_only_when_asked(self):
        home = co.HOME / "home"
        for d in (home / ".claude/skills/mine", Path(self.tmp.name) / ".claude/skills/ours", home / "plug/skills/theirs", home / ".claude/skills" / co.SKILL):
            d.mkdir(parents=True); (d / "SKILL.md").write_text(f"---\nname: {d.name}\ndescription: >\n  第一行\n  第二行\n---\n", "utf-8")
        (home / ".claude/plugins").mkdir()
        (home / ".claude/plugins/installed_plugins.json").write_text(json.dumps({"plugins": {"kit@shop": [{"installPath": str(home / "plug")}]}}), "utf-8")
        os.environ.pop("CO_SKILLS")
        with mock.patch.object(Path, "home", return_value=home):
            got = co.installed(co.load())
        self.assertEqual(sorted(got), ["kit:theirs", "mine", "ours"]); self.assertEqual(got["mine"][0], "第一行 第二行")


class Chats(Base):
    """对话的标题、开新的、换人、接管旧的。"""

    def team(self):
        self.firm("teams")
        self.run_("hire", "--as", "p1", "--id", "art", "--name", "美术组", "--level", "team", "--brief", "画图", "--kind", "chat", "--session", "local_a1")
        self.run_("hire", "--as", "art", "--id", "a1", "--name", "树根", "--level", "staff", "--brief", "x")

    def title(self, i):
        return co.chat_title(co.load(), i)

    def test_titles_follow_the_org(self):
        self.team(); p = co.load()["projects"]["p1"]["name"]
        self.assertEqual([self.title(i) for i in ("partner", "game", "p1", "art", "a1")],
                         ["公司·合伙人", "公司·游戏部", f"{p}·负责人", f"{p}·美术组", f"{p}·美术组·树根"])
        self.run_("hire", "--as", "p1", "--id", "ui", "--name", f"{p}·界面组", "--level", "team", "--brief", "x")
        self.assertEqual(self.title("ui"), f"{p}·界面组")                                       # 名字里带了项目名的不重复
        self.run_("hire", "--as", "art", "--id", "a2", "--name", "树根", "--level", "staff", "--brief", "x")
        self.assertEqual(len({self.title("a1"), self.title("a2")}), 2)                         # 撞名的分得开
        self.run_("hire", "--as", "art", "--id", "a3", "--name", "长" * 80, "--level", "staff", "--brief", "x")
        self.assertLess(len(self.title("a3")), 60)
        self.run_("config", "lang", "en", "--quote", "x")
        self.assertEqual(self.title("p1"), f"{p} · Lead"); self.assertEqual(self.title("partner"), "Company · Partner")

    def test_open_and_take_over(self):
        self.team(); t = self.title("art")
        out = self.run_("chat", "open", "art", "--as", "p1", "--handover", "docs/h.md", "--text", "画树")
        code = re.search(r"--ticket (\w+)", out)[1]
        for x in (f"标题：{t}；", "短名：art", f"改成「{t}」", "local_a1，交接在 docs/h.md", "第一件活：画树"):
            self.assertIn(x, out)
        self.as_session("local_a2")
        self.run_("bind", "--id", "art", "--replace", code=0)                                  # 没有单独对话的上级，没绑岗位的对话可以替它换
        self.assertEqual(co.load()["org"]["art"]["session"], "local_a2")
        self.as_session("local_p1"); self.run_("bind", "--id", "p1")                           # 不写 --session 就是自己
        out = self.run_("chat", "open", "art", "--as", "p1", "--tag", "v2"); code2 = re.search(r"--ticket (\w+)", out)[1]
        self.assertIn(f"「{self.title('p1')}」（local_p1）", out)
        self.as_session("local_a3")
        self.run_("bind", "--id", "art", "--replace", code=4)                                  # 上级有自己的对话，外人不能自己换
        self.run_("bind", "--id", "art", "--ticket", code, code=4)                             # 旧码不能用
        out = self.run_("bind", "--id", "art", "--ticket", code2)
        self.assertIn(f"「{t}·v2」", out); self.assertIn(f"把对话 local_a2 的标题改成「{t}（顾问 2）」", out); self.assertIn("所在的分区", out)
        self.as_session("local_x"); self.run_("bind", "--id", "art", "--ticket", code2, code=4)  # 用过一次作废
        self.as_session("local_a3"); self.assertIn(f"标题应该是：{t}·v2", self.run_("context"))
        self.assertEqual([x["session"] for x in co.load()["org"]["art"]["past"]], ["local_a1", "local_a2"])

    def code(self, i, boss="partner", *more):
        return re.search(r"--ticket (\w+)", self.run_("chat", "open", i, "--as", boss, *more) + self.run_("chat", "prompt", i))[1]

    def test_first_chat_is_told_where_the_handover_is(self):
        self.firm(p1=1); self.assertIn("先读交接：docs/h.md", self.run_("chat", "open", "p1", "--as", "game", "--handover", "docs/h.md"))

    def test_ticket_lasts_as_long_as_the_todo(self):
        self.team(); code = self.code("art", "p1"); os.environ["CO_NOW"] = "2027-01-05T09:00:00"
        self.as_session("local_a2"); self.run_("bind", "--id", "art", "--ticket", code)                              # 用户过几天才点，也还能用
        self.as_session(""); code = self.code("art", "p1"); self.run_("chat", "cancel", "art", "--as", "p1"); self.as_session("local_a3"); self.run_("bind", "--id", "art", "--ticket", code, code=4)
        with co.edit() as s:
            s["org"]["art"]["ticket"] = {"code": "old", "until": "2026-12-22 10:00", "tag": "", "handover": ""}     # 以前发的，写着期限
        self.run_("bind", "--id", "art", "--ticket", "old", code=4)

    def side(self):
        return next((k for k in co.load()["asks"].values() if k.get("files") and k["state"] == "open"), None)

    def seat(self, i, sid, boss="game", *more):
        code = self.code(i, boss); self.as_session(sid); out = self.run_("bind", "--id", i, "--ticket", code, *more); self.as_session(""); return out

    def test_each_project_gets_its_own_section(self):
        self.firm("teams", p1=1, p2=1); self.off(); self.run_("project", "add", "--as", "game", "--id", "new", "--name", "新游戏", "--goal", "g", "--dir", self.tmp.name, "--state", "check")
        out = self.seat("new", "local_n1"); self.assertIn("先留在公司的分区", out); self.assertIsNone(self.side())                                              # 还在调研，不挂
        self.run_("project", "check", "new", "--as", "game", *sum(([f"--{x}", "x"] for x in ("novelty", "resources", "stop")), []), "--judge", "user", "--size", "solo"); self.run_("project", "approve", "new", "--as", "game")
        k = self.side(); self.assertEqual((k["files"], k["kind"]), (["new"], "self")); self.assertIn("分区「新游戏」，没有就新建", k["source"])                       # 立项了才挂
        self.as_session("local_n1"); self.assertIn("detach_session", self.run_("context")); self.as_session("")
        self.run_("chat", "past", "p1", "--as", "game", "--session", "local_old", "--was", "跑酷 v3"); out = self.seat("p1", "local_b1")
        self.assertIn("「跑酷 v3」所在的分区", out); self.assertIn("--section", out); self.assertEqual(self.side()["id"], k["id"]); self.assertEqual(sorted(self.side()["files"]), ["new", "p1"])     # 接手的并进同一条
        self.run_("project", "set", "p1", "--as", "game", "--section", "跑酷"); self.assertIn("分区「跑酷」", self.side()["source"])
        self.run_("hire", "--as", "p1", "--id", "art", "--name", "美术组", "--level", "team", "--brief", "x"); self.run_("hire", "--as", "art", "--id", "a1", "--name", "树根", "--level", "staff", "--brief", "x")
        self.seat("art", "local_c1", "p1"); self.assertNotIn("侧边栏", self.seat("a1", "local_c2", "art")); self.assertEqual(sorted(self.side()["files"]), ["art", "new", "p1"])            # 组和负责人平级，员工跟着组
        self.assertNotIn("侧边栏", self.seat("p2", "codex:x1", "game", "--quote", "x")); self.assertNotIn("p2", self.side()["files"])                                    # 别家的 App 没有分区
        self.assertIn("→ 分区「跑酷」", self.run_("today", "-n", 9)); self.run_("ask", "answer", k["id"], "--quote", "好了", code=2)
        h = self.html(); self.assertIn("移 3 个对话到项目的分区", h); self.assertIn("local_c1", h)
        self.run_("ask", "answer", k["id"], "--pick", 1, "--quote", "移好了"); self.assertIsNone(self.side()); self.assertEqual({i: p.get("section") for i, p in co.load()["projects"].items()}, {"p1": "跑酷", "p2": None, "new": "新游戏"})
        self.run_("chat", "open", "new", "--as", "game"); self.seat("new", "local_n2"); self.assertEqual(self.side()["files"], ["new"])                              # 换了人，新对话也要放对地方
        self.run_("ask", "answer", self.side()["id"], "--pick", 2, "--quote", "不移"); self.run_("project", "set", "new", "--as", "game", "--note", "x"); self.assertIsNone(self.side())    # 说了不移，不再提

    def test_old_chats_to_delete_are_listed_and_the_section_stays(self):
        self.firm(p1=1); self.off()
        for i in range(5):
            self.run_("chat", "past", "p1", "--as", "game", "--session", f"local_o{i}")
        with co.edit() as s:
            for x in s["org"]["p1"]["past"]:
                x["state"] = "ready"
            co.ready_ask(s)
        k = next(k for k in co.load()["asks"].values() if k.get("chats")); self.assertIn("分区留着", k["source"]); h, out = self.html(), self.run_("today", "-n", 9)
        for i in range(1, 6):
            self.assertIn(f"（可删除 {i}）", h); self.assertIn(f"（可删除 {i}）", out)
        self.assertIn("只删对话，分区留着", h)

    def off(self):
        with co.edit() as s:
            for p in s["projects"].values():
                p["auto"] = False

    def test_new_chats_wait_on_one_todo(self):
        self.firm(p1=1, p2=1); self.off(); self.run_("project", "add", "--as", "game", "--id", "idea", "--name", "n", "--goal", "g", "--dir", self.tmp.name, "--state", "idea"); ask = lambda: co.opening(co.load())
        out = self.run_("chat", "open", "--all", "--as", "game"); k = ask(); self.assertEqual((k["opens"], k["kind"]), (["p1", "p2"], "self")); self.assertIn(k["id"], out)       # 没立项的不开
        for x in ("start_session", "到此为止", "不换条路绕", "chat prompt"):
            self.assertIn(x, out)
        self.assertNotIn("--ticket", out); text = self.run_("chat", "prompt", "p1"); self.assertIn("先接手，再干活", text); self.assertIn("等用户说开工", text); self.assertIn("project brief p1", text)
        self.assertIn("p1·负责人", self.run_("today")); self.assertIn("去开", self.run_("today")); self.run_("chat", "open", "p1", "p2", "--as", "game", "--text", "x", code=2)
        self.run_("chat", "open", "p2", "--as", "game", "--text", "做小样"); self.assertEqual((ask()["id"], ask()["opens"]), (k["id"], ["p1", "p2"])); self.assertIn("说完接着做", self.run_("chat", "prompt", "p2"))  # 并进同一条
        self.run_("ask", "answer", k["id"], "--quote", "随便", code=2)
        h = board.render(co.load(), {}, [], co.usage_plan(co.load())); self.assertEqual(h.count('ask wide'), 4)                                                            # 首页、待办页，两个项目页里只列自己的
        link = re.search(r'href="(claude://code/new[^"]+)"', h)[1].replace("&#x27;", "'").replace("&amp;", "&"); q = {a: unquote(b) for a, b in (x.split("=", 1) for x in link.split("?")[1].split("&"))}
        self.assertEqual(q["q"], text.strip()); self.assertEqual(q["folder"], str(Path(co.load()["projects"]["p1"]["dir"]).expanduser())); self.assertIn("data-copy=", h)
        self.as_session("local_n1"); self.run_("bind", "--id", "p1", "--ticket", re.search(r"--ticket (\w+)", text)[1]); self.assertEqual(ask()["opens"], ["p2"])               # 上岗了，那一行就没了
        self.as_session("local_zz"); self.run_("bind", "--id", "p2"); self.assertIsNone(ask()); self.assertEqual(co.load()["asks"][k["id"]]["answer"], "都开好了")                 # 不带接岗码自己接上的也算

    def test_new_chats_can_be_called_off(self):
        self.firm(p1=1, p2=1); self.run_("chat", "open", "--all", "--as", "game"); k = co.opening(co.load())["id"]
        self.run_("project", "dissolve", "p2", "--as", "game", "--reason", "r"); self.assertEqual(co.opening(co.load())["opens"], ["p1"])                                         # 项目停了，不用开了
        self.assertTrue(app.do(co.load(), k, f"{k} 选 1：剩下的先不开")["ok"]); s = co.load(); self.assertIsNone(co.opening(s)); self.assertNotIn("ticket", s["org"]["p1"])
        self.run_("chat", "prompt", "p1", code=2); self.run_("chat", "open", "--as", "p1", code=2)

    def test_other_ais_paste_the_prompt(self):
        self.firm()
        for host, link in (("codex", "codex://threads/new?prompt="), ("gemini", "")):
            with mock.patch.dict(os.environ, {"CO_HOST": host}):
                self.run_("chat", "open", "p1", "--as", "game"); h = board.render(co.load(), {}, [], co.usage_plan(co.load())); text = self.run_("chat", "prompt", "p1")
            self.assertNotIn("claude://code/new", h); self.assertIn("data-copy=", h); self.assertIn(link or "把提示词贴进去", h); self.assertIn("请用户把这个对话的标题", text); self.assertNotIn("search_session_transcripts", text)

    def test_bosses_hear_that_the_manual_changed(self):
        self.firm(); self.run_("bind", "--id", "partner", "--session", "B", "--quote", "当合伙人"); self.run_("bind", "--id", "p1", "--session", "L"); real = co.rules
        self.as_session("L"); self.assertNotIn("手册改过了", self.run_("list", "org")); self.as_session("B"); self.assertIn("手册改过了", self.run_("list", "org")); self.assertNotIn("手册改过了", self.run_("context"))
        self.run_("manual"); self.assertNotIn("手册改过了", self.run_("list", "org"))
        with mock.patch.object(co, "rules", lambda s, n: real(s, n) + "新的一条"):
            self.assertIn("手册改过了", self.run_("today")); self.assertIn("手册改过了", self.run_("list", "org")); self.run_("manual"); self.assertNotIn("手册改过了", self.run_("list", "org"))

    def test_who_may_open(self):
        self.team()
        self.run_("chat", "open", "p1", "--as", "art", code=4)                                 # 下级不能给上级换人
        self.run_("chat", "open", "partner", "--as", "partner", code=3)                        # 换合伙人要用户的原话
        self.run_("chat", "past", "p1", "--as", "art", "--session", "local_z", code=4)

    def test_the_direct_manager_opens_the_chat(self):
        self.firm(p1=1, p2=1); self.run_("project", "set", "p1", "--as", "game", "--size", "teams"); self.run_("hire", "--as", "p1", "--id", "art", "--name", "美术组", "--level", "team", "--brief", "x"); self.run_("hire", "--as", "art", "--id", "tree", "--name", "树根", "--level", "staff", "--brief", "x")
        for a in (["--all"], ["p1", "p2"], ["game", "p1"]):
            out = self.run_("chat", "open", *a, "--as", "partner", code=4); self.assertIn("「游戏部」（game）开 p1", out); self.assertIn("flow open --as <部门>", out)
        self.assertIsNone(co.opening(co.load())); self.assertIn("project tell", self.run_("chat", "open", "tree", "--as", "game", code=4))      # 一个不对就都不开
        self.run_("chat", "open", "game", "--as", "partner"); self.assertIn("把岗位编号带回去", self.run_("chat", "open", "p1", "--as", "game"))
        self.run_("chat", "open", "tree", "--as", "p1"); self.run_("chat", "open", "p2", "--as", "p2"); self.assertEqual(set(co.opening(co.load())["opens"]), {"game", "p1", "p2", "tree"})      # 几处发起，看板上还是一条
        out = self.run_("flow", "open", "--as", "game"); self.assertIn("你现在是「游戏部」的领导", out); self.assertIn("## 开新对话", out)

    def test_old_chats_become_history(self):
        self.team(); t = self.title("art")
        self.assertIn(f"「{t}（顾问 1）」", self.run_("chat", "past", "art", "--as", "p1", "--session", "local_o1", "--was", "旧美术"))
        self.assertIn(f"「{t}·藤蔓（顾问）」", self.run_("chat", "past", "art", "--as", "p1", "--session", "local_o2", "--was", "美术组组员·藤蔓", "--job", "藤蔓"))
        self.assertIn("（顾问 2）", self.run_("chat", "past", "art", "--as", "p1", "--session", "local_o3"))
        self.run_("chat", "past", "art", "--as", "p1", "--session", "local_o1", code=2)        # 登记过了
        self.run_("chat", "past", "art", "--as", "p1", "--session", "local_a1", code=2)        # 现任不能又是前任
        self.assertIn("local_o1", self.run_("chat", "list", "旧美术")); self.assertIn("没有对得上", self.run_("chat", "list", "没这个"))
        self.run_("chat", "past", "art", "--as", "p1", "--session", "local_o3", "--remove"); self.assertNotIn("local_o3", self.run_("chat", "list"))
        h = board.org_data(co.load(), {"p1": {"g": "go"}})["art"]["h"]
        self.assertEqual([x[1] for x in h], ["local_o2", "local_o1"])

    def test_leaving_renames_and_keeps(self):
        self.team(); t = self.title("art")
        self.run_("bind", "--id", "a1", "--session", "local_s")
        out = self.run_("dismiss", "--as", "p1", "--id", "art", "--reason", "r", "--handover", "h.md", "--with-team")
        self.assertIn(f"local_a1 的标题改成「{t}（顾问 1）」", out); self.assertIn(f"local_s 的标题改成「{t}·树根（顾问 1）」", out)
        self.assertIn("local_a1", self.run_("chat", "list"))
        self.run_("hire", "--as", "p1", "--id", "art", "--name", "美术组", "--level", "team", "--brief", "x")   # 编号再用，前任还在
        self.assertEqual([x["session"] for x in co.load()["org"]["art"]["past"]], ["local_a1"])

    def note(self, name="h.md", text="做到哪了：都在这里。" * 20):
        f = co.HOME / name
        f.write_text(text, "utf-8")
        return f

    def old(self):
        """一个没有组的项目，旧对话两个，都要交接。"""
        self.firm("teams"); self.as_session("local_boss"); self.run_("bind", "--id", "partner", "--session", "local_boss", "--quote", "你来当")
        for i in ("local_o1aaaaaaa", "local_o2bbbbbbb"):
            self.run_("chat", "past", "p1", "--as", "partner", "--session", i)
        return "local_o1aaaaaaa", "local_o2bbbbbbb"

    def test_pipeline_runs_to_deletable(self):
        a, b = self.old(); past = lambda: {x["session"]: x for x in co.load()["org"]["p1"]["past"]}
        out = self.run_("chat", "next")
        self.assertIn(f"发给 {a}", out); self.assertNotIn(b, out); self.assertIn("没提交的改动", out); self.assertEqual(past()[a]["state"], "asked")
        self.assertIn("现在没有要做的", self.run_("chat", "next"))                             # 一次只请一个，等它写
        self.as_session(a)                                                                    # 旧对话自己交
        self.run_("chat", "handed", "--file", co.HOME / "没有.md", code=2)
        self.run_("chat", "handed", "--file", self.note(text="手机 13800138000" + "字" * 200), code=2)
        self.run_("chat", "handed", "--file", self.note(text="密码：hunter22 " + "字" * 200), code=2)
        self.assertIn("告诉 local_boss", self.run_("chat", "handed", "--file", self.note(text="仓库 git@github.com:a/b.git " + "字" * 200)))
        self.run_("chat", "settle", a, "--evidence", "我自己看过", code=4)                      # 写的人不能自己验
        self.as_session("local_boss"); out = self.run_("chat", "next")
        self.assertIn(f"chat settle {a}", out); self.assertIn("发给 " + b, out)                # 验这个，同时请下一个
        self.run_("chat", "settle", b, "--evidence", "x", code=2)                              # 还没交
        self.run_("chat", "redo", a, "--reason", "没写怎么测"); self.assertEqual(past()[a]["state"], "")
        self.as_session(b); self.run_("chat", "handed", "--file", self.note("b.md")); self.as_session("local_boss")
        self.assertIn("缺的是：没写怎么测", self.run_("chat", "next"))
        self.as_session(a); self.run_("chat", "handed", "--file", self.note()); self.as_session("local_boss")
        self.assertIn("「p1·负责人（可删除 1）」", self.run_("chat", "settle", a, "--evidence", "五条都对上"))
        self.run_("chat", "settle", b, "--evidence", "五条都对上")
        ks = [k for k in co.load()["asks"].values() if k.get("chats")]
        self.assertEqual([(k["state"], k["title"][:1]) for k in ks], [("open", "2")])         # 并成一条
        self.run_("ask", "answer", ks[0]["id"], "--quote", "办好了")
        self.assertIn(f"get_session 逐个查，查不到的跑 chat gone，还在的不用管：{a} {b}", self.run_("chat", "next"))
        self.run_("chat", "gone", a)                                                           # 还剩一个：重新挂上
        self.assertEqual([k["title"][:1] for k in co.load()["asks"].values() if k.get("chats") and k["state"] == "open"], ["1"])
        self.run_("chat", "gone", b); self.assertFalse([k for k in co.load()["asks"].values() if k["state"] == "open"])
        self.assertEqual(board.org_data(co.load(), {"p1": {"g": "go"}})["p1"]["h"], [])
        self.assertIn("已删", self.run_("chat", "list")); self.assertIn("交接", self.run_("chat", "list", a))

    def test_pipeline_retries_and_stops(self):
        a, b = self.old(); self.run_("chat", "next")
        for d in ("23", "25"):
            os.environ["CO_NOW"] = f"2026-12-{d}T18:00:00"; self.run_("usage", "--used", 15, "--resets", RESET)
            out = self.run_("chat", "next")
        self.assertIn("请了两次都没写", out); self.assertIn(f"--session {a}", out); self.assertNotIn(b, out)
        self.run_("usage", "--used", 95, "--resets", RESET); self.run_("chat", "next", code=5)   # 到停线不请
        self.assertIn(b, self.run_("chat", "next", "--manual", "-n", "2"))

    def test_kept_ones_are_never_deletable(self):
        a, b = self.old(); self.run_("chat", "keep", a, "on"); out = self.run_("chat", "next")
        self.assertNotIn(a, out); self.assertIn(b, out)
        self.run_("chat", "handed", "--file", self.note(), "--session", a); self.run_("chat", "settle", a, "--evidence", "对过")
        self.assertFalse([k for k in co.load()["asks"].values() if k.get("chats")]); self.assertIn("留着不删", self.run_("chat", "list"))

    def test_a_chat_on_duty_is_nobodys_advisor(self):
        """对话换了岗位还在干活：不请它交接，更不能标成可删除。"""
        self.old(); boss, hist = "local_boss", lambda i: [x["session"] for x in co.load()["org"][i].get("past", [])]
        for i in ("p2", "p3"):
            self.run_("project", "add", "--as", "game", "--id", i, "--name", i, "--goal", "g", "--dir", self.place(i), "--state", "active")
        self.as_session("local_new")                                                          # 先被换下来，再去别的岗位
        self.assertIn("它现在是顾问", self.run_("bind", "--id", "partner", "--replace", "--quote", "你来当")); self.assertEqual(hist("partner"), [boss])
        self.run_("bind", "--id", "p2", "--session", boss); self.assertEqual(hist("partner"), [])
        self.assertIn("不算顾问", self.run_("chat", "past", "partner", "--as", "partner", "--session", boss, "--remove"))
        self.assertNotIn(boss, self.run_("chat", "next", "--manual", "-n", "9")); self.assertNotIn("顾问", self.run_("chat", "list", boss))
        out = self.run_("bind", "--id", "p3", "--session", boss) + self.run_("bind", "--id", "p2", "--session", "local_z", "--replace")   # 先有了新岗位，再被换下来
        self.assertIn(f"{boss} 还在「p3·负责人」岗位上，不算顾问", out); self.assertNotIn(f"把对话 {boss}", out); self.assertNotIn("它现在是顾问", out); self.assertEqual(hist("p2"), [])
        self.run_("project", "dissolve", "p3", "--as", "game", "--reason", "r"); self.run_("bind", "--id", "p2", "--session", boss, "--replace")   # 项目解散了，人去了别处
        k = next(k["id"] for k in co.load()["asks"].values() if "p3" in k["title"]); self.run_("ask", "answer", k, "--pick", 1, "--quote", "同意"); self.assertEqual(hist("p3"), [])
        self.run_("chat", "gone", boss); self.assertEqual([k for k, n in co.load()["org"].items() if n.get("session") == boss], []); self.assertEqual(hist("p2"), ["local_z", boss])

    def test_back_on_duty_leaves_the_delete_list(self):
        a, b = self.old(); past = lambda: [x["session"] for x in co.load()["org"]["p1"]["past"]]; asks = lambda: [k["title"][:1] for k in co.load()["asks"].values() if k.get("chats") and k["state"] == "open"]
        for i in (a, b):
            self.run_("chat", "handed", "--file", self.note(), "--session", i); self.run_("chat", "settle", i, "--evidence", "对过")
        self.assertEqual(asks(), ["2"])
        self.run_("hire", "--as", "p1", "--id", "ui", "--name", "界面组", "--level", "team", "--brief", "x", "--kind", "chat", "--session", a); self.assertEqual((past(), asks()), ([b], ["1"]))
        s = json.loads(co.STATE.read_text("utf-8")); s["org"]["p1"]["session"] = b; co.STATE.write_text(json.dumps(s), "utf-8")                    # 以前的版本已经记错了的
        self.assertEqual(past(), []); self.run_("config", "cap", 70, "--quote", "x"); self.assertEqual(asks(), [])

    def test_shift_mentions_old_chats(self):
        self.old(); self.run_("config", "autopilot", "on", "--quote", "开")
        self.assertIn("旧对话交接：还没写 2", self.run_("tick", "begin"))

    def test_closed_project_hands_over(self):
        self.firm(); self.run_("bind", "--id", "p1", "--session", "local_l"); self.run_("project", "set", "p1", "--as", "game", "--dir", self.place("p1"))
        self.run_("project", "dissolve", "p1", "--as", "game", "--reason", "r"); k = next(iter(co.load()["asks"]))
        self.assertEqual(co.load()["org"]["p1"]["session"], "local_l")                          # 还能挽留，先不动
        self.run_("ask", "answer", k, "--pick", 1, "--quote", "同意")
        self.assertEqual([x["session"] for x in co.load()["org"]["p1"]["past"]], ["local_l"]); self.assertIn("local_l", self.run_("chat", "next"))

    def row(self, i, t, d="2026-12-02", **k):
        return {"sessionId": i, "title": t, "lastActivityAt": d + "T01:00:00Z", "cwd": "/w", **k}

    def scan(self, rows, *a, **k):
        f = co.HOME / "chats.txt"; f.write_text("说明文字\n" + json.dumps(rows, ensure_ascii=False), "utf-8")
        return self.run_("chat", "scan", f, *a, **k)

    def test_scan_sorts_old_chats(self):
        self.firm("teams", p1=1, p2=1)
        rows = [self.row("local_n1", "p1v2", "2026-12-19"), self.row("local_n0", "p1v1"), self.row("local_m", "p2 随便聊"), self.row("local_b", "btw: 问一下", sideChat=True),
                self.row("local_q", "别的事"), *(self.row(f"local_c{i}", "巡检") for i in range(5))]
        before = co.STATE.read_text("utf-8"); out = self.scan(rows)
        self.assertEqual(before, co.STATE.read_text("utf-8"))                                  # 不加 --apply 只看
        self.assertIn("一共 10 个对话：已登记 0，小窗 1，定时任务留下的 5，要分的 4", out)
        for a, b in (("现任", "local_n1.*→ p1·负责人·v2"), ("顾问，交接完可删", "local_n0.*→ p1·负责人·v1（顾问 1）"), ("顾问，交接完可删", "local_m")):  # 一周没动的不当现任
            self.assertRegex(out, f"{a}\t{b}")
        self.assertIn("local_q", out.split("看不出归谁")[1]); self.assertNotIn("local_c1", out)
        self.scan(rows, "--apply", code=3)                                                     # 要用户看过
        self.scan(rows, "--apply", "--quote", "可以", "--to", "local_q=p2", "--now", "local_q", "--skip", "local_m")
        o = co.load()["org"]; self.assertEqual((o["p1"]["session"], o["p1"]["was"], o["p2"]["session"]), ("local_n1", "p1v2", "local_q"))
        self.assertEqual([x["session"] for i in ("p1", "p2") for x in o[i].get("past", [])], ["local_n0"])
        self.assertIn("已登记 3", self.scan(rows))                                              # 再跑一遍不会重复登记
        (co.HOME / "chats.txt").write_text("不是清单", "utf-8"); self.run_("chat", "scan", co.HOME / "chats.txt", code=2)

    def test_whole_team_moves_in(self):
        """本来就按「项目·组」分工的：整组上岗，一个都不删。"""
        self.firm()
        rows = [self.row("local_L", "p1·项目总管"), self.row("local_A", "p1·美术组"), self.row("local_B", "p1·玩法组"), self.row("local_C", "p1·宣发组"),
                self.row("local_s", "美术组组员·树根"), self.row("local_x", "p1 早先的讨论"), self.row("local_y", "美术组组员·藤蔓", "2026-12-20")]
        out = self.scan(rows, "--apply", "--quote", "可以"); s = co.load(); o = s["org"]
        self.assertIn("原班进驻：p1，3 个组", out); self.assertEqual(o["p1"]["session"], "local_L")
        self.assertEqual({k["name"]: k["session"] for k in co.kids(s, "p1")}, {"美术组": "local_A", "玩法组": "local_B", "宣发组": "local_C"})
        art = next(k for k in co.kids(s, "p1") if k["name"] == "美术组")
        self.assertEqual([(x["session"], x["keep"]) for x in art["past"] + o["p1"]["past"]], [("local_s", True), ("local_x", True)])
        self.assertEqual([(k["name"], k["session"]) for k in co.kids(s, art["id"])], [("藤蔓", "local_y")])      # 这几天还在干活的，照常在岗
        self.assertIn("→ p1·美术组·树根（顾问）", out); self.assertIn("现在没有要做的", self.run_("chat", "next"))


class Shared(Base):
    """几家 AI 一起上班：一整个部门、项目组归另一家。"""

    def setUp(self):
        super().setUp(); self.firm(p1=1, p2=1); self.run_("bind", "--id", "partner", "--session", "B", "--quote", "当合伙人")
        p = mock.patch.object(ai, "tool", lambda k: "/bin/" + k if k in ("claude", "codex") else ""); p.start(); self.addCleanup(p.stop)
        self.run_("usage", "--ai", "codex", "--used", 10, "--resets", RESET)
        for i in ("p1", "p2"):
            self.run_("task", "add", "--as", i, "--project", i, "--title", "活" + i, "--brief", "x", "--done-when", "x", "--path", i)

    def on(self, k, sid):
        """换到 k 这家的一个对话里。"""
        self.as_session(sid)
        for x in ("CODEX_THREAD_ID", "CO_HOST"):
            os.environ.pop(x, None)
        os.environ["CO_HOST"] = k
        if k == "codex":
            os.environ["CODEX_THREAD_ID"] = sid

    def give(self, i="p1", k="codex", **kw):
        return self.run_("give", i, "--as", "partner", "--to", k, "--quote", "这个用 ChatGPT", **kw)

    def test_giving_needs_the_users_word(self):
        self.run_("give", "p1", "--as", "partner", "--to", "codex", code=3); self.assertFalse(co.split_up(co.load()))
        out = self.give(); s = co.load(); self.assertEqual([co.ai_of(s, i) for i in ("p1", "p2", "game", "partner")], ["codex", "claude", "claude", "claude"])
        self.assertEqual(co.opening(s)["opens"], ["p1"]); self.assertIn("归 ChatGPT 了", out); self.assertIn("本来就归", self.give())
        self.give("partner", code=2); self.give("game"); self.assertEqual(co.ai_of(co.load(), "p2"), "codex")                          # 整个部门跟着走
        self.give("p2", "claude"); self.assertEqual(co.ai_of(co.load(), "p2"), "claude"); self.give("game", "claude"); self.give("p1", "claude"); self.assertFalse(any(n.get("ai") for i, n in co.load()["org"].items() if i in ("game",)))

    def test_private_or_half_done_work_stays(self):
        self.run_("project", "set", "p2", "--as", "game", "--private"); self.give("p2", code=3); self.assertIn("p2", self.give("game")); s = co.load()
        self.assertEqual((co.ai_of(s, "p1"), co.ai_of(s, "p2")), ("codex", "claude"))                                                  # 部门交出去，私密的留下
        self.give("game", "claude"); self.run_("task", "start", "T001"); self.give("p1", code=5)                                       # 做到一半的不交

    def test_each_ai_runs_its_own_shift(self):
        self.give(); self.run_("config", "autopilot", "on", "--quote", "开"); self.on("claude", "B"); out = self.run_("tick", "begin")
        self.assertIn("call p1 --task T001", out); self.assertIn("project brief p2 --task T002", out)                                   # 那边没人值班，这边替它叫
        self.on("codex", "X"); out = self.run_("tick", "begin"); self.assertIn("project brief p1 --task T001", out); self.assertNotIn("T002", out)   # 两边能同时值班
        self.on("claude", "B"); out = self.run_("next"); self.assertNotIn("T001", out); self.assertIn("归 ChatGPT 的项目由它自己值班", out)
        self.run_("task", "start", "T001", code=4); self.run_("project", "brief", "p1", code=4)                                        # 不替别家做
        self.on("codex", "X"); self.run_("project", "brief", "p2", code=4); self.run_("task", "start", "T001"); self.assertEqual(co.load()["tasks"]["T001"]["worker"], "codex")
        self.run_("tick", "end"); self.assertEqual(list(co.load()["leases"]), ["claude"])
        self.on("gemini", ""); self.assertIn("没有归 Gemini", self.run_("tick", "begin", code=5))

    def test_quota_is_counted_per_ai(self):
        self.give(); self.on("codex", "X")
        with co.edit() as s:
            s["spend"] += [{"t": NOW, "project": "p1", "task": "T001", "worker": k, "tokens": n} for k, n in (("codex", 500), ("claude", 70))]
        s = co.load(); self.assertEqual((co.spent(s, "p1"), co.spent(s, "p1", None, "claude")), (500, 70))
        self.on("claude", "B"); self.run_("usage", "--ai", "codex", "--used", 95, "--resets", RESET); self.assertEqual(co.pick(co.load(), 5, "codex"), []); self.assertEqual([t["id"] for t, _w in co.pick(co.load(), 5)], ["T002"])

    def test_words_travel_through_the_ledger(self):
        self.give("game"); self.on("claude", "B"); self.assertIn("call game", self.run_("project", "tell", "game", "--as", "partner", "--text", "先做跳跃"))
        self.run_("project", "tell", "p1", "--as", "partner", "--text", "手感要轻"); self.on("codex", "X"); code = self.ticket("p1")
        self.assertIn("手感要轻", self.run_("bind", "--id", "p1", "--ticket", code)); self.assertNotIn("手感要轻", self.run_("list", "tasks")); self.assertIn("手感要轻", self.run_("context"))   # 随便跑一条就带到，只带一次
        self.on("codex", ""); os.environ.pop("CODEX_THREAD_ID"); out = self.run_("flow", "tell", "--as", "game"); self.assertIn("先做跳跃", out); self.assertIn("归 ChatGPT 负责", out)
        self.run_("project", "tell", "game", "--as", "game", "--done", "N001", "--text", "转给 p1"); self.assertNotIn("先做跳跃", self.run_("flow", "tell", "--as", "game"))

    def ticket(self, i):
        with co.edit() as s:
            s["org"][i]["ticket"] = {"code": "abc", "tag": "", "handover": "", "text": ""}
        return "abc"

    def test_opening_a_chat_there_moves_the_group(self):
        code = self.ticket("p1"); self.on("codex", "X"); self.run_("bind", "--id", "p2", code=3); self.assertFalse(co.split_up(co.load()))      # 没有接岗码，也没有用户的话
        self.run_("bind", "--id", "p1", "--ticket", code); s = co.load(); self.assertEqual((co.ai_of(s, "p1"), co.main_ai(s), s["org"]["p1"]["session"]), ("codex", "claude", "codex:X"))
        self.on("codex", "Y"); self.run_("bind", "--id", "game", "--quote", "游戏部以后用 ChatGPT"); self.assertEqual(co.ai_of(co.load(), "p2"), "codex")
        out = self.run_("context"); self.assertIn("合伙人在 Claude，这里是 ChatGPT", out); self.assertIn("归 ChatGPT：", out)
        self.run_("bind", "--id", "partner", "--replace", "--quote", "合伙人也换过来"); self.assertEqual(co.main_ai(co.load()), "codex")

    def test_waking_a_lead_in_the_other_ai(self):
        self.give(); got = {}; self.on("claude", "B"); fresh = mock.patch.object(ai, "ask_codex", lambda: None); fresh.start(); self.addCleanup(fresh.stop)
        def run(cmd, **k):
            got.update(cmd=cmd, say=k["input"], env=k["env"]); Path(cmd[cmd.index("-o") + 1]).write_text("做完了 T001", "utf-8"); return mock.Mock(returncode=0)
        with mock.patch.object(co.subprocess, "run", run):
            self.assertIn("做完了 T001", self.run_("call", "p1", "--task", "T001"))
        c = got["cmd"]; self.assertEqual((c[c.index("-s") + 1], c[c.index("--add-dir") + 1]), ("workspace-write", str(co.ROOT))); self.assertIn("project brief p1 --task T001", got["say"]); self.assertFalse([x for x in c if "bypass" in x or "danger" in x or "approve" in x])
        self.assertFalse([k for k in got["env"] if k.startswith("CLAUDE_CODE")]); self.assertNotIn("called", co.load()["org"]["p1"]); self.run_("call", "p2", code=2)
        with co.edit() as s:
            old, s["usage"] = s["usage"], {}
        self.run_("call", "p1", code=6)                                                                                                # 额度没查到就不白叫一趟
        with co.edit() as s:
            s["usage"] = old
        with mock.patch.object(co.subprocess, "run", lambda *a, **k: mock.Mock(returncode=1)):
            self.run_("call", "p1", code=2); self.run_("call", "p1", code=2)
        self.assertFalse(co.load()["workers"]["codex"]["on"]); self.run_("call", "p1", code=2)                                          # 连着两次没跑起来就停用，上报
        self.assertEqual([i["to"] for i in co.load()["issues"].values()], ["partner"])

    def test_a_chat_in_use_is_not_interrupted(self):
        code = self.ticket("p1"); self.on("codex", "X"); self.run_("bind", "--id", "p1", "--ticket", code); self.on("claude", "B"); got = {}
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"CODEX_HOME": d}), mock.patch.object(ai, "ask_codex", lambda: None):
            f = Path(d) / "sessions/2026/01/01/rollout-1-X.jsonl"; f.parent.mkdir(parents=True); f.write_text("{}", "utf-8"); self.run_("call", "p1", code=5)
            os.utime(f, (1, 1))
            def run(cmd, **k):
                got["cmd"] = cmd; Path(cmd[cmd.index("-o") + 1]).write_text("好了", "utf-8"); return mock.Mock(returncode=0)
            with mock.patch.object(co.subprocess, "run", run):
                self.run_("call", "p1")
        self.assertEqual(got["cmd"][-3:], ["resume", "X", "-"])                                                                        # 接着那边的对话说，不另开

    def test_board_shows_who_runs_it(self):
        self.give("game"); s = co.load(); d = board.org_data(s, {"p1": {"g": "go"}, "p2": {"g": "go"}}); self.assertIn("ChatGPT", d["p1"]["r"]); self.assertNotIn("ChatGPT", d["partner"]["r"])
        h = board.render(s, {}, [], co.usage_plan(s)); self.assertIn("codex://threads/new?prompt=", h); self.assertIn("去 ChatGPT 开", h)
        for x in ("CO_HOST", "CLAUDE_CODE_HOST_SESSION_ID"):
            os.environ.pop(x, None)
        say = lang.table("en")["「${esc(n.n)}」交给 ${v}"].replace("${esc(n.n)}", "Games")
        self.assertTrue(app.do(co.load(), "H-game", say.replace("${v}", "Claude"))["ok"]); self.assertEqual(co.ai_of(co.load(), "p1"), "claude")
        self.assertTrue(app.do(co.load(), "H-game", "「游戏部」交给 ChatGPT")["ok"])
        self.assertTrue(app.do(co.load(), "H-game", "「游戏部」交给 Claude")["ok"]); self.assertEqual(co.ai_of(co.load(), "p1"), "claude")

    def test_old_ledgers_keep_their_shift(self):
        d = json.loads(co.STATE.read_text("utf-8")); d.pop("leases"); d["lease"] = {"session": "Z", "since": NOW, "until": "2099-01-01 00:00"}; co.STATE.write_text(json.dumps(d), "utf-8")
        self.run_("config", "autopilot", "on", "--quote", "开"); self.assertIn("有人在值班", self.run_("tick", "begin", code=5))


class Hosts(Base):
    """公司能跑在哪家 AI 里都行，另外几家当外包。"""

    def on(self, who, sid="t1"):
        for k in ("CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID", "ANTIGRAVITY_CONVERSATION_ID"):
            os.environ.pop(k, None)
        os.environ[{"claude": "CLAUDE_CODE_SESSION_ID", "codex": "CODEX_THREAD_ID", "gemini": "ANTIGRAVITY_CONVERSATION_ID"}[who]] = sid

    def fake(self, name, sh):
        d = co.HOME / "bin"; d.mkdir(exist_ok=True); f = d / name; f.write_text("#!/bin/sh\n" + sh); f.chmod(0o755)
        os.environ["PATH"] = f"{d}:/usr/bin:/bin"

    def test_knows_who_runs_it(self):
        self.assertEqual(ai.host(), "")
        for k in ai.NAMES:
            self.on(k); self.assertEqual(ai.host(), k)
        self.assertEqual(co.session(), "gemini:t1"); self.on("codex"); self.assertEqual(co.session(), "codex:t1"); self.on("claude"); self.assertEqual(co.session(), "t1")
        os.environ["CODEX_THREAD_ID"] = "x"                                                   # 一家套着一家：看是从哪个文件夹读到的
        for p, k in ((".claude/skills", "claude"), (".agents/skills", "codex")):
            with mock.patch.object(sys, "argv", [f"/h/{p}/crab-company/scripts/co.py"]):
                self.assertEqual(ai.host(), k); self.assertEqual(ai.cli(), f"python3 /h/{p}/crab-company/scripts/co.py")
        for k in ("CODEX_THREAD_ID", "CLAUDE_CODE_SESSION_ID"):
            os.environ.pop(k)
        with mock.patch.object(sys, "argv", ["/h/.agents/skills/crab-company/scripts/co.py"]):
            self.assertEqual((ai.host(), ai.name(ai.host())), ("other", "这个 AI"))

    def test_roles_swap_with_the_host(self):
        self.on("codex"); self.firm(); self.run_("usage", "--used", 10, "--resets", RESET); out = self.run_("context")
        self.assertRegex(out, "公司跑在：ChatGPT；外包：Claude.*Gemini"); self.assertIn("spawn_agent", self.run_("manual"))
        x = board.org_data(co.load(), {"p1": {"g": "go"}}); self.assertIn("x-claude", x); self.assertNotIn("x-codex", x)
        self.on("claude"); self.run_("post", "--as", "partner", "--key", "k", "--text", "t", "--source", "s")
        self.assertIn("公司跑在：Claude", self.run_("context")); self.assertNotIn("spawn_agent", self.run_("manual"))
        self.assertIn("x-codex", board.org_data(co.load(), {"p1": {"g": "go"}}))
        self.assertEqual(co.usage_plan(co.load())["mode"], "unknown"); self.assertEqual(co.usage_plan(co.load(), "codex")["used"], 10)      # 额度各算各的
        os.environ.pop("CLAUDE_CODE_SESSION_ID"); self.assertEqual(co.boss_ai(co.load()), "claude")                                         # 看板自己开的时候，用上一次那家

    def test_outsourcing_takes_over_at_the_stop_line(self):
        self.on("codex"); self.fake("claude", "exit 0"); self.firm(); own = self.task(path="a"); both = self.task(path="b", worker=["own", "claude"])
        self.run_("usage", "--used", 10, "--resets", RESET); self.assertEqual({(t["id"], w) for t, w in co.pick(co.load(), 5)}, {(own, "own"), (both, "own")})
        self.run_("usage", "--used", 90, "--resets", RESET); self.assertEqual([(t["id"], w) for t, w in co.pick(co.load(), 5)], [(both, "claude")])
        self.assertIn(f"project brief p1 --task {both}", self.run_("next")); self.assertIn(f"co.py run claude {both}", self.run_("project", "brief", "p1", "--task", both)); self.assertIn("ChatGPT 停工", co.usage_plan(co.load())["why"])
        self.run_("usage", "--ai", "claude", "--used", 85, "--resets", RESET); self.assertEqual(co.pick(co.load(), 5), [])                   # 外包也到线了
        self.assertIn("Claude 用量到线了", self.run_("run", "claude", both, "--manual", code=5))

    def test_hiring_claude_and_gemini(self):
        self.on("codex"); self.firm(); d = co.HOME / "p"; d.mkdir(); self.run_("project", "set", "p1", "--as", "game", "--dir", d)
        self.fake("claude", 'echo "$@" > args; pwd >> args; env | grep -c CODEX_THREAD >> args; cat > said; echo 做完了')
        t = self.task(worker="claude", path=str(d)); self.run_("run", "claude", t, "--manual"); args = (d / "args").read_text("utf-8")
        self.assertIn("acceptEdits", args); self.assertIn("Read,Grep,Glob,Edit,Write", args); self.assertNotIn("dangerously", args); self.assertNotIn("Bash", args)
        self.assertIn(str(d), args); self.assertTrue(args.endswith("0\n")); self.assertIn("要做什么", (d / "said").read_text("utf-8"))
        x = co.load()["tasks"][t]; self.assertEqual((x["state"], x["worker"], x["summary"]), ("review", "claude", "做完了"))
        t = self.task(worker="claude", path=None); self.run_("run", "claude", t, "--manual"); self.assertNotIn("Edit", (d / "args").read_text("utf-8"))
        self.fake("claude", 'echo "Login expired"; exit 1'); self.assertIn("Login expired", self.run_("run", "claude", self.task(worker="claude", path="z"), "--manual", code=2))
        self.fake("agy", 'echo "$@" > gem; echo 查到了'); t = self.task(worker="gemini", path=None); self.run_("run", "gemini", t, "--manual")
        self.assertIn("--mode plan", (d / "gem").read_text("utf-8")); self.assertEqual(co.load()["tasks"][t]["summary"], "查到了")
        self.assertIn("直接派给子代理", self.run_("run", "codex", self.task(worker="codex", path="y"), "--manual", code=2))
        k = "gh" + "p_" + "aB3dE5gH" * 5; self.fake("claude", f"echo 用{k}登录"); t = self.task(worker="claude", path=None); self.run_("run", "claude", t, "--manual"); self.assertEqual(co.load()["tasks"][t]["summary"], "用[密钥已遮住]登录")      # 外包回话里的密钥也遮
        self.fake("claude", f"echo 用{k}登录; exit 1"); self.assertIn("[密钥已遮住]", self.run_("run", "claude", self.task(worker="claude", path=None), "--manual", code=2)); self.assertNotIn(k, co.STATE.read_text("utf-8") + co.EVENTS.read_text("utf-8"))

    def test_private_stays_with_its_ai(self):
        self.on("claude"); self.firm(); self.run_("project", "set", "p1", "--as", "game", "--private"); t = self.task(); self.run_("task", "brief", t)
        self.on("codex"); self.run_("usage", "--used", 10, "--resets", RESET); self.assertEqual(co.pick(co.load(), 5), [])
        for c in (("task", "brief", t), ("memory", "show", "p1"), ("show", "p1"), ("show", t)):
            self.assertIn("只在 Claude 里做", self.run_(*c, code=3))
        self.on("claude"); self.run_("show", t)

    def test_quota_lookup(self):
        self.on("codex"); self.firm(); os.environ["CO_NOW"] = "2026-12-23T18:00:00"
        self.assertIn("usage --check", self.run_("get", "usage", code=6)); self.run_("usage", "--check", code=2)
        with mock.patch.object(ai, "ask_codex", lambda *a: {"used": 61, "resets": dt.datetime(2026, 12, 26, 17).timestamp(), "hours": 168}):
            self.assertIn("61%", self.run_("get", "usage")); self.assertEqual(co.load()["usage"]["codex"]["used"], 61)
        self.fake("codex", """read a; echo '{"id":1,"result":{}}'; read b; read c; echo '{"id":2,"result":{"rateLimits":{"primary":{"usedPercent":3,"windowDurationMins":300,"resetsAt":5},"secondary":{"usedPercent":61,"windowDurationMins":10080,"resetsAt":9}}}}'""")
        self.assertEqual(REAL_ASK(), {"used": 61, "resets": 9, "hours": 168})                 # 取一周的那个，不取五小时的
        self.fake("codex", "exit 1"); self.assertIsNone(REAL_ASK()); start = subprocess.Popen

        def gone(*a, **k):                                                                    # 话还没送到，它已经退了
            p = start(*a, **k); p.wait(); return p
        with mock.patch.object(subprocess, "Popen", gone):
            self.assertIsNone(REAL_ASK())

    def test_older_ledger_is_carried_over(self):
        self.on("claude"); self.firm(); self.run_("usage", "--used", 15, "--resets", RESET); self.run_("project", "set", "p1", "--as", "game", "--private"); t = self.task()
        s = json.loads(co.STATE.read_text("utf-8")); s.pop("v"); s.pop("host"); s["usage"] = s["usage"]["claude"]; s["tasks"][t]["workers"] = ["claude", "codex"]; s["projects"]["p1"].pop("only")
        [u.pop("ai") for u in s["usage_log"]]; s["workers"]["codex"] = {"name": "ChatGPT（Codex 命令行）", "how": "x", "on": False}; co.STATE.write_text(json.dumps(s), "utf-8")
        s = co.load(); self.assertEqual((s["usage"]["claude"]["used"], s["tasks"][t]["workers"], s["projects"]["p1"]["only"]), (15, ["own", "codex"], "claude"))
        self.assertEqual(s["workers"]["codex"], {"name": "ChatGPT", "on": False}); board.render(s, {}, [], co.usage_plan(s))

    def test_chat_links_and_handovers_by_ai(self):
        self.assertEqual([board.chat_url(x) for x in ("local_1", "codex:ab", "gemini:c")], ["claude://claude.ai/epitaxy/local_1", "codex://threads/ab", ""])
        self.on("claude", "local_boss"); self.firm(); self.run_("chat", "past", "p1", "--as", "partner", "--session", "local_old")
        self.on("codex"); self.run_("usage", "--used", 10, "--resets", RESET); out = self.run_("chat", "next"); self.assertIn("还有旧对话在 Claude 里", out); self.assertNotIn("local_old", out)

    def test_installer_covers_every_ai_found(self):
        h = co.HOME / "h"; (h / ".codex").mkdir(parents=True); (h / ".gemini").mkdir()
        go = lambda *a: subprocess.run(["bash", str(SCRIPTS.parents[2] / "install.sh"), *a], capture_output=True, text=True, encoding="utf-8", env={"HOME": str(h), "PATH": f"{Path(sys.executable).parent}:/usr/bin:/bin"})
        links = lambda: sorted(str(x.relative_to(h).parent) for x in h.rglob("crab-company") if x.is_symlink())
        r = go(); self.assertEqual(r.returncode, 0, r.stderr); self.assertEqual(links(), [ai.LINKS["codex"], ai.LINKS["gemini"]]); self.assertIn("$crab-company", r.stdout)
        go("claude"); self.assertEqual(links(), sorted(ai.LINKS.values())); self.assertEqual((h / ai.LINKS["claude"] / "crab-company").resolve(), SCRIPTS.parent.resolve())
        self.assertTrue(all((h / ai.LINKS["claude"] / f"crab-{x}" / "SKILL.md").exists() for x in co.FLOWS)); self.assertIn("crab-close", r.stdout)
        self.assertEqual(go("nobody").returncode, 1)
        (h / ai.LINKS["claude"] / "crab-company").unlink(); (h / ai.LINKS["claude"] / "crab-company").mkdir(); self.assertEqual(go("claude").returncode, 1)      # 不盖掉别人的文件夹

    def test_guard_speaks_all_three(self):
        self.on("codex"); self.run_("init"); s, card = str(co.HOME / "state.json"), "4111 1111 1111 1111"

        def hook(who, d):
            env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "CODEX"))}
            r = subprocess.run([sys.executable, str(SCRIPTS / "guard.py")], input=json.dumps(d), capture_output=True, text=True, encoding="utf-8", env={**env, "CO_HOST": who, "PYTHONIOENCODING": "utf-8"})
            return "拦" if r.returncode == 2 or '"deny"' in r.stdout else "放" if not r.returncode and not r.stdout else r.stdout + r.stderr
        cx = lambda tool, **i: hook("codex", {"tool_name": tool, "tool_input": i, "cwd": "/", "session_id": "t1"})
        ag = lambda tool, **i: hook("gemini", {"toolCall": {"id": "1", "name": tool, "args": i}, "workspacePaths": ["/"], "conversationId": "c"})
        patch = lambda f: f"*** Begin Patch\n*** Update File: {f}\n@@\n-a\n+b\n*** End Patch"
        self.assertEqual([cx("Bash", command=f"echo 1 > {s}"), cx("apply_patch", command=patch(s)), cx("mcp__cua_repl__js", code=f"await page.fill('#c', '{card}')"), cx("mcp__x__type_text", text=card)], ["拦"] * 4)
        self.assertEqual([cx("Bash", command=f"cat {s}"), cx("apply_patch", command=patch("/tmp/a.py")), cx("mcp__cua_repl__js", code="await page.title()"), cx("mcp__x__type_text", text="你好")], ["放"] * 4)
        self.assertEqual([ag("run_command", CommandLine=f"echo 1 > {s}"), ag("write_file", Path=s, Content="{}"), ag("browser_type", Text=card)], ["拦"] * 3)
        self.assertEqual([ag("run_command", CommandLine=f"cat {s}"), ag("edit_file", Path="/tmp/a.py", Target="a", Replacement="b"), ag("browser_click", Text="好")], ["放"] * 3)
        self.assertEqual(cx("mcp__x__type_text", text="a@b.com"), "拦")
        self.run_("grant", "add", "--kinds", "email", "--site", "x.com", "--form", "f", "--quote", "可以"); g = next(iter(co.load()["grants"])); self.run_("grant", "use", g, "--kind", "email", "--site", "x.com")
        self.assertEqual([cx("mcp__x__type_text", text="a@b.com"), cx("mcp__x__type_text", text="a@b.com")], ["放", "拦"])                    # 授权只够一次


class Root(unittest.TestCase):
    """CrabProjects 文件夹：放在哪、搬家、每个项目的文件。在一个假的主目录里真跑脚本。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name).resolve(); self.root = self.home / "CrabProjects"

    def co(self, *a, code=0, script="co.py", stdin=None, **more):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "CODEX", "ANTIGRAVITY", "GEMINI", "CO_"))}
        r = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, a)], capture_output=True, text=True, input=stdin, encoding="utf-8",
                           env={**env, "HOME": str(self.home), "CO_NOW": NOW, "PYTHONIOENCODING": "utf-8", **more})
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def firm(self, *more):
        self.co("hire", "--as", "partner", "--id", "game", "--name", "游戏部", "--level", "dept", "--kind", "role", "--brief", "x")
        self.co("project", "add", "--as", "game", "--id", "cat", "--name", "像素猫", "--goal", "抓鱼", *more)

    def test_default_place_and_files(self):
        self.assertIn(str(self.root / "company"), self.co("init", "--name", "小林")); self.firm("--here")
        self.assertTrue((self.root / "company/state.json").exists() and (self.root / "company/board/index.html").exists() and (self.root / "projects/cat/work").is_dir())
        self.assertEqual((self.root / ".gitignore").read_text("utf-8"), "*\n"); self.assertFalse((self.home / ".crab-company").exists())
        mine, d = self.root / "projects/cat/笔记.md", self.root / "projects/cat"
        mine.write_text("我自己写的", "utf-8"); self.co("memory", "add", "--as", "cat", "--text", "鱼要会躲", "--source", "用户")
        self.assertIn("鱼要会躲（用户", (d / "memory.md").read_text("utf-8")); self.assertEqual(mine.read_text("utf-8"), "我自己写的")
        t = (d / "project.md").read_text("utf-8"); self.assertIn("- 目标：抓鱼", t); self.assertIn(str(d / "work"), t)
        old = (d / "project.md").stat().st_mtime_ns; self.co("board"); self.assertEqual((d / "project.md").stat().st_mtime_ns, old)      # 没变就不重写

    def test_chosen_place_is_remembered(self):
        (self.home / "Projects").mkdir(); self.co("init", "--at", self.home / "Projects", "--lang", "en"); self.firm("--dir", self.home)
        r = self.home / "Projects/CrabProjects"
        self.assertIn("- Goal: 抓鱼", (r / "projects/cat/project.md").read_text("utf-8")); self.assertFalse((r / "projects/cat/work").exists()); self.assertFalse(self.root.exists())
        self.assertIn("先把整个", self.co("init", "--at", self.home / "Dropbox", "--lang", "zh", code=2))                                # 已经有一个了，要自己挪

    def test_cloud_folder_gets_a_warning(self):
        self.assertIn("同步到云端", self.co("init", "--at", self.home / "Dropbox")); self.assertTrue((self.home / "Dropbox/CrabProjects/company/state.json").exists())

    def test_moving_the_folder(self):
        self.co("init", "--at", self.home); self.firm("--here"); new = self.home / "disk/CrabProjects"
        new.parent.mkdir(); self.root.rename(new)
        self.assertIn("现在找不到", self.co("today", code=2)); self.co("project", "set", "cat", "--as", "game", "--note", "x", code=2)
        self.assertFalse(self.root.exists())                                                                                             # 找不到时不另建一本空账
        self.co("init", "--at", new.parent); s = json.loads((new / "company/state.json").read_text("utf-8"))
        self.assertEqual(s["projects"]["cat"]["dir"], str(new / "projects/cat/work")); self.assertIn("像素猫", self.co("list", "projects"))

    def test_older_ledger_still_works_and_moves_in(self):
        old = self.home / ".crab-company"; self.co("init", "--name", "小林", CO_HOME=str(self.home / "x")); (self.home / "x/company").rename(old)
        self.co("board"); self.assertFalse(self.root.exists())                                                                           # 升级后照旧用原来的
        self.assertIn("旧的没动", self.co("init", "--at", self.home)); self.assertTrue((old / "state.json").exists())
        self.assertEqual(json.loads((self.root / "company/state.json").read_text("utf-8"))["org"]["user"]["name"], "小林")
        self.assertIn("不盖掉", self.co("init", "--from", old, code=2)); self.assertIn("没有账本", self.co("init", "--from", self.home, code=2))

    def test_copy_in_another_ledger(self):
        self.co("init", "--name", "小林", CO_HOME=str(self.home / "x")); (self.home / "x/company/sources").mkdir(); (self.home / "x/company/sources/a.py").write_text("def read():\n    return {}\n")
        self.co("init", "--at", self.home, "--from", self.home / "x/company")
        self.assertTrue((self.root / "company/sources/a.py").exists()); self.assertIn("小林", (self.root / "company/state.json").read_text("utf-8"))

    def test_guard_knows_the_folder(self):
        self.co("init"); c = self.root / "company"
        run = lambda cmd, cwd, code: self.co(script="guard.py", code=code, stdin=json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": str(cwd)}))
        for cmd, cwd in ((f"echo 1 > {c}/state.json", "/"), ("echo 1 > company/state.json", self.root), ("cd company && rm state.json", self.root), ("echo 1 > state.json", c),
                         ("echo 1 > ../../company/state.json", self.root / "projects/cat"), (f"cp a.json {c}/state.json", "/"), (f"cp a.json {c}/state.json", c), (f"cp {c}/state.json $X", "/")):
            run(cmd, cwd, 2)
        for cmd, cwd in ((f"cp {c}/state.json {self.home}/look/", "/"), (f"mkdir -p {self.home}/look && cp {c}/state.json {self.home}/look/", "/"),
                         ("echo 1 > state.json", self.root / "projects/cat/work"), ("echo 1 > company/state.json", self.home / "别的项目")):
            run(cmd, cwd, 0)


class Lang(Base):
    HAN = re.compile("[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]")

    def test_every_sentence_has_english(self):
        """代码里包了 _() 的每一句，英文表里都有；表里也没有用不上的。"""
        seen = set(re.findall("«(.+?)»", (SCRIPTS / "board.py").read_text("utf-8")))
        for f in ("co.py", "board.py", "app.py", "guard.py", "words.py", "rulebook.py", "sample.py", "ai.py", "looks.py", "wrapup.py", "sources/mishu.py"):
            t = ast.parse((SCRIPTS / f).read_text("utf-8"))
            for n in ast.walk(t):
                if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "_" and isinstance(n.args[0], ast.Constant):
                    seen.add(n.args[0].value)
                if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "Words":
                    seen |= {x.value for v in n.args[0].values for x in (v.elts if isinstance(v, ast.Tuple) else [v])}
            for n in t.body:  # 成片的文字：示例公司的内容、敏感信息的叫法
                if isinstance(n, ast.Assign) and (isinstance(n.targets[0], ast.Tuple) or getattr(n.targets[0], "id", "") in ("WEEK", "DEPTS", "PROJECTS", "SKILLS", "SENSITIVE", "DEFAULT")):
                    seen |= {x.value for x in ast.walk(n.value) if isinstance(x, ast.Constant) and isinstance(x.value, str)}
        seen, en = {x for x in seen if self.HAN.search(x)}, lang.table("en")
        self.assertEqual((sorted(seen - set(en)), sorted(set(en) - seen - {"_name"})), ([], []))
        self.assertEqual([v for k, v in en.items() if self.HAN.search(v)], [])
        page = re.findall("«(.+?)»", (SCRIPTS / "board.py").read_text("utf-8"))  # 这些字直接拼进网页的属性和脚本，直引号会把后面的截掉
        self.assertEqual([en[k] for k in page if re.search("[\"'`<\\\\]", en.get(k, ""))], [])
        blanks = lambda x: [m or str(i) for i, m in enumerate(re.findall(r"\{(\d*)(?:[:|][^{}]*)?\}", x))]
        for k, v in en.items():  # 要填的空对得上。中文自己写了 {0} 的是两种语言故意用不同的数（万和千）
            if "{0" not in k:
                self.assertEqual(set(blanks(k)), set(blanks(v)), k)

    def test_each_flow_has_its_own_command(self):
        top, main = SCRIPTS.parents[1], (SCRIPTS.parent / "SKILL.md").read_text("utf-8")
        hooks = lambda x: re.search(r"(?ms)^hooks:\n.*?(?=^---)", x)[0]
        self.assertEqual(sorted(x.name for x in top.iterdir() if x.is_dir()), sorted(["crab-company", *(f"crab-{x}" for x in co.FLOWS)]))
        self.assertIn("setup.md", self.run_("flow", "close")); self.firm(); seen = set()
        for n in co.FLOWS:
            x = (top / f"crab-{n}/SKILL.md").read_text("utf-8")
            self.assertIn(f"\nname: crab-{n}\n", x); self.assertIn(f"co.py flow {n} 2>&1", x); self.assertEqual(hooks(x), hooks(main)); self.assertNotRegex(x, r"!`[^`]*ARGUMENTS")   # 用户写的字不进命令行
            out = self.run_("flow", n); self.assertIn("## 3. 铁律", out); self.assertIn("这个对话的岗位", out); self.assertIn("boundaries.md", out); seen.add(out.split("## 3. 铁律")[1])
        self.assertEqual(len(seen), len(co.FLOWS)); self.assertIn("## 4. 解散和收尾", self.run_("flow", "close")); self.assertIn("## 值班一轮", self.run_("flow", "shift")); self.assertIn("## 用户当面派的活", self.run_("flow", "tell"))
        out = self.run_("flow", "new"); self.assertIn("## 1. 登记", out); self.assertIn("## 3. 立项", out); self.assertNotIn("## 4. 解散", out)
        self.run_("config", "lang", "en", "--quote", "英文"); self.assertIn("## 4. Close and wrap up", self.run_("flow", "close"))

    def test_a_flow_can_name_the_department_head(self):
        self.firm(p1=1, p2=1); self.run_("hire", "--as", "partner", "--id", "lab", "--name", "研究部", "--level", "dept", "--kind", "role", "--brief", "x"); self.run_("bind", "--id", "partner", "--session", "B", "--quote", "当合伙人"); self.as_session("B")
        self.assertIn("这个对话的岗位：合伙人", self.run_("flow", "close")); self.assertEqual(self.run_("flow", "close", "--as", "partner"), self.run_("flow", "close"))
        for n, sec in (("new", "## 3. 立项"), ("tell", "## 用户当面派的活"), ("close", "## 4. 解散和收尾")):                       # 派出去的子代理和合伙人同一个会话号，开头要写明它是谁
            out = self.run_("flow", n, "--as", "game"); self.assertTrue(out.startswith("【你现在是「游戏部」的领导，编号 game】")); self.assertIn("## 3. 铁律", out); self.assertIn(sec, out)
            self.assertNotIn("这个对话的岗位：", out); self.assertNotIn("## 1. 你是谁", out); self.assertIn("你是上级派来的", out); self.assertIn("p1「", out); self.assertIn("p2「", out)
        self.assertIn("你管的项目：没有", self.run_("flow", "close", "--as", "lab"))
        self.run_("project", "dissolve", "p2", "--as", "game", "--reason", "r"); self.assertIn("p2「", self.run_("flow", "close", "--as", "game"))              # 停了还没收尾的，还归它管
        self.run_("project", "close", "p2", "--as", "game", "--how", "keep", "--quote", "移出去"); self.assertNotIn("p2「", self.run_("flow", "close", "--as", "game"))
        for n in ("today", "shift"):
            self.assertIn("归合伙人", self.run_("flow", n, "--as", "game", code=4))
        self.assertIn("project brief", self.run_("flow", "close", "--as", "p1", code=4)); self.run_("flow", "close", "--as", "没有", code=2); self.run_("flow", "close", "--as", "user", code=3)
        self.run_("bind", "--id", "game", "--session", "D"); self.run_("flow", "close", "--as", "game", code=4)                                                   # 它有自己的对话了，去那边说
        self.as_session("D"); out = self.run_("flow", "close", "--as", "game"); self.assertIn("你现在是「游戏部」", out); self.assertNotIn("你是上级派来的", out); self.run_("flow", "close", "--as", "partner", code=4)

    def test_no_name_is_used_twice(self):
        """同一个文件里两个函数重名，后写的会悄悄盖掉先写的。"""
        for f in SCRIPTS.glob("*.py"):
            names = [n.name for n in ast.parse(f.read_text("utf-8")).body if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
            self.assertEqual(sorted({n for n in names if names.count(n) > 1}), [], f.name)

    def test_rules_come_in_both_languages(self):
        ref = SCRIPTS.parent / "references"
        zh, en = ({f.name: f.read_text("utf-8") for f in (ref / k).glob("*.md")} for k in ("zh", "en"))
        self.assertEqual(sorted(zh), sorted(en))
        flags = lambda t: set(re.findall(r"(?<![\w-])--[a-z][\w-]*", t))
        for n in zh:
            self.assertEqual(flags(zh[n]), flags(en[n]), n)
            self.assertEqual(len(re.findall("^#+ ", zh[n], re.M)), len(re.findall("^#+ ", en[n], re.M)), n)
            self.assertIsNone(self.HAN.search(en[n]), n)
        for f in [SCRIPTS.parent / "SKILL.md", *ref.glob("*/*.md"), SCRIPTS / "co.py", SCRIPTS / "lang.en.json"]:  # 提到的文件都在
            for x in re.findall(r"references/((?:zh|en)/[\w-]+\.md)", f.read_text("utf-8")):
                self.assertTrue((ref / x).exists(), f"{f.name}: {x}")

    def test_english_company(self):
        self.run_("init", "--lang", "en", "--name", "Sam")
        self.assertIn("Hard rules", self.run_("manual"))
        self.firm()
        t = self.task(); self.run_("ask", "add", "--as", "p1", "--project", "p1", "--kind", "confirm", "--title", "Go?", "--source", "x", "--due", "2026-12-22")
        given = re.compile("[活游戏部开]")  # 测试自己写进去的中文
        for c in (("context",), ("today",), ("nag",), ("get", "usage"), ("task", "brief", t), ("list", "projects"), ("list", "org"), ("next",), ("project", "brief", "p1"), ("project", "tell", "p1", "--as", "game", "--text", "go"), ("project", "close", "p1", "--as", "game", "--look"), ("flow", "close", "--as", "game")):
            self.assertIsNone(self.HAN.search(given.sub("", self.run_(*c))), c)
        self.assertIsNone(self.HAN.search(given.sub("", self.run_("task", "start", t))))
        self.run_("project", "set", "p1", "--as", "game", "--dir", self.place("cat")); out = self.run_("project", "dissolve", "p1", "--as", "game", "--reason", "done"); k = co.load()["asks"]["A002"]
        self.assertIsNone(self.HAN.search(out + "".join(k["options"]))); self.assertRegex(k["options"][0], r'folder "cat" \(\d+ KB\) to')
        self.run_("lead", "--as", "partner", "--key", "https://x.org/a", "--title", "A small tool", "--source", "news", "--what", "idea"); self.assertIn(["Start this project", "No"], [k["options"] for k in co.load()["asks"].values()])
        self.run_("config", "lang", "zh", "--quote", "x"); self.assertIn("铁律", self.run_("manual"))
        self.run_("config", "lang", "xx", "--quote", "x", code=2)

    def test_english_sample_board(self):
        sample.fill("en")
        s = co.load()
        h = board.render(s, co.load_sync(), co.read_events(400), co.usage_plan(s))
        self.assertNotIn("«", h)
        left = {x for x in re.findall(r">([^<>{}`$]*[\u4e00-\u9fff][^<>{}`$]*)<", h)}
        self.assertEqual(left, {"中文"})

    def test_one_and_many(self):
        lang.use("en"); self.addCleanup(lang.use, "zh")
        with mock.patch.dict(lang.table("en"), {"{} 天": "{0} {0|day|days}", "{} 归 {}": "{1} has {0}"}):
            self.assertEqual([lang._("{} 天", n) for n in (1, 2)], ["1 day", "2 days"]); self.assertEqual(lang._("{} 归 {}", "a", "b"), "b has a")
        self.assertEqual((lang._("表里没有的 {}", 1), lang.room(200)), ("表里没有的 1", 600))


class HandsOff(Base):
    """合伙人和部门只管人事、看板和汇报，项目的事在项目组里走完。"""
    def test_bosses_hand_over_and_the_group_does_it(self):
        self.firm("teams"); add = ["--project", "p1", "--title", "t", "--brief", "b", "--done-when", "d"]
        for boss in ("partner", "game"):
            self.assertIn(f"project tell p1 --as {boss}", self.run_("task", "add", "--as", boss, *add, code=4))
        o = self.run_("project", "tell", "p1", "--as", "partner", "--text", "换成原片截图"); self.assertIn("N001", o); self.assertIn("project brief p1", o); self.assertIn("子代理当负责人", o)
        self.run_("project", "tell", "p1", "--as", "p1", "--text", "给自己", code=4); self.run_("project", "tell", "p1", "--as", "game", "--done", "N001", "--text", "替它回", code=4)
        b = self.run_("project", "brief", "p1"); self.assertIn("换成原片截图", b); self.assertIn("hire --as p1 --id p1-qa", b); self.assertNotIn("--manual", b)
        self.run_("hire", "--as", "p1", "--id", "art", "--name", "美术组", "--level", "team", "--brief", "x"); self.run_("hire", "--as", "art", "--id", "a1", "--name", "树根", "--level", "staff", "--brief", "x")
        t = self.run_("task", "add", "--as", "art", "--owner", "a1", *add, "--path", "x").strip()                                # 组长给组员派活、改活
        self.run_("task", "set", t, "--as", "game", "--brief", "上级改", code=4); self.run_("task", "set", t, "--as", "art", "--brief", "组长改"); self.run_("task", "drop", t, "--as", "partner", "--reason", "r", code=4)
        self.run_("project", "tell", "p1", "--as", "p1", "--done", "N001", "--text", f"登记了 {t}"); self.run_("project", "tell", "p1", "--as", "p1", "--done", "N001", "--text", "再回", code=2)
        b = self.run_("project", "brief", "p1"); self.assertNotIn("换成原片截图", b); self.assertIn("**这一轮做**", b); self.assertIn("树根 做", b)
        self.run_("task", "start", t); self.run_("task", "submit", t, "--summary", "s", "--source", "f"); self.assertIn("这一轮验收", self.run_("project", "brief", "p1")); self.run_("task", "review", t, "--as", "art", "accept", "--evidence", "看过")

    def test_shift_calls_one_lead_per_project(self):
        self.firm(p1=1, p2=1); a, b, c = self.task(path="a"), self.task(path="b"), self.task("p2"); self.run_("config", "autopilot", "on", "--quote", "开")
        self.run_("bind", "--id", "p2", "--session", "local_p2"); o = self.run_("next", "-n", 5)
        self.assertEqual(o.count("project brief p1"), 1); self.assertIn(f"--task {a}", o); self.assertIn(f"--task {b}", o); self.assertIn("local_p2", o); self.assertNotIn("task start", o)
        self.run_("project", "tell", "p1", "--as", "game", "--text", "先做手机版"); self.run_("tick", "begin")                       # 有交办，先拆它，旧的活先放着
        t = next(x for x in co.load()["tasks"].values() if x.get("plan")); self.assertEqual(t["project"], "p1"); self.assertIn("先做手机版", t["brief"]); self.assertNotIn(f"--task {a}", self.run_("next", "-n", 5))
        self.run_("task", "start", t["id"]); self.assertIn("退回", self.run_("task", "submit", t["id"], "--summary", "拆好了", "--source", "f"))        # 没回交办不算完
        self.run_("task", "start", t["id"]); self.run_("project", "tell", "p1", "--as", "p1", "--done", "N001", "--text", "登记了"); self.assertIn("拆好了", self.run_("task", "submit", t["id"], "--summary", "拆好了", "--source", "f"))
        self.run_("project", "set", "p1", "--as", "game", "--state", "paused"); self.assertIn("--state active", self.run_("project", "tell", "p1", "--as", "game", "--text", "x", code=2))

    def test_without_autorun_only_what_the_user_asked_for(self):
        self.firm(auto=False); a, b = self.task(path="a"), self.task(path="b"); row = lambda o, t: next(x for x in o.splitlines() if x.startswith(f"- {t} "))
        o = self.run_("project", "brief", "p1"); self.assertTrue(all("等用户说开工" in row(o, t) for t in (a, b))); self.assertNotIn("**这一轮做**", o); self.assertIn("这个项目的自动往下做是关着的", o)
        o = self.run_("project", "brief", "p1", "--task", a); self.assertIn("**这一轮做**", row(o, a)); self.assertIn("等用户说开工", row(o, b)); self.assertIn("task start <编号> --manual", o)
        self.run_("project", "set", "p1", "--as", "game", "--auto", "on", "--quote", "开"); o = self.run_("project", "brief", "p1"); self.assertIn("**这一轮做**", row(o, b)); self.assertNotIn("没开自动运行", o)

    def test_words_from_the_board_become_a_handover(self):
        self.firm()
        with co.edit() as s:
            s["inbox"].append({"id": "M001", "key": "S:p1", "project": "p1", "text": "p1「想法定稿」：可以", "t": co.ts(), "state": "open"})
        self.assertIn("--to", self.run_("context")); self.assertIn("project brief p1", self.run_("heard", "M001", "--to", "p1")); self.assertIn("（用户，", self.run_("project", "brief", "p1")); self.assertNotIn("M001", self.run_("context"))
        self.run_("project", "add", "--as", "game", "--id", "new", "--name", "n", "--goal", "g", "--dir", self.tmp.name); self.assertIn("还没立项", self.run_("project", "tell", "new", "--as", "game", "--text", "x")); self.run_("project", "brief", "new", code=2)

    def test_context_reminds_only_bosses(self):
        self.firm(); self.run_("bind", "--id", "partner", "--session", "B", "--quote", "当合伙人"); self.run_("bind", "--id", "p1", "--session", "L")
        self.as_session("B"); self.assertIn("只做三件事", self.run_("context")); self.as_session("L"); self.assertNotIn("只做三件事", self.run_("context"))

    def test_guard_stops_a_boss_but_not_the_lead_it_sends(self):
        d = Path(self.tmp.name, "work"); d.mkdir(); self.firm(); self.run_("project", "set", "p1", "--as", "game", "--dir", d); self.run_("bind", "--id", "partner", "--session", "B", "--quote", "当合伙人"); self.run_("bind", "--id", "p1", "--session", "L")
        def go(sid, tool, sub="", said=False, **ti):
            r = subprocess.run([sys.executable, str(SCRIPTS / "guard.py")], text=True, capture_output=True, encoding="utf-8", env={**os.environ, "CO_HOST": "claude", "CLAUDE_CODE_HOST_SESSION_ID": sid, "PYTHONIOENCODING": "utf-8"},
                               input=json.dumps({"tool_name": tool, "tool_input": ti, "cwd": "/", **({"agent_id": sub} if sub else {})}))
            self.assertIn(r.returncode, (0, 2), r.stderr); return r.stderr if said else r.returncode
        co_ = "python3 ~/.claude/skills/crab-company/scripts/co.py "; f = str(d / "a.py")
        self.assertEqual(go("B", "Bash", command=co_ + "task start T001"), 0)                                                     # 还不知道分不分得清子代理：不拦，免得误伤
        self.assertEqual([go("B", "Bash", "ag1", command=co_ + "task start T001"), go("B", "Edit", "ag1", file_path=f)], [0, 0])
        self.assertEqual([go("B", "Bash", command=co_ + c) for c in ("task start T001", "task review T001 --as x accept --evidence y", "run codex T001", "sync && " + co_ + "task add --as p1")], [2] * 4)
        ends = ("project close p1 --as game --how drop --quote 删", "project dissolve p1 --as game --reason r", "project restore p1 --as game --quote 要", "for i in p1 p2; do " + co_ + "project close $i --as game; done")
        self.assertEqual([go("B", "Bash", command=co_ + c) for c in ends], [2] * 4); self.assertEqual([go("B", "Bash", "ag1", command=co_ + c) for c in ends], [0] * 4)                       # 收尾：合伙人只指派，派出去的部门领导去跑
        self.assertIn("flow close --as game", go("B", "Bash", said=True, command=co_ + ends[0])); self.assertIn("flow close --as <部门>", go("B", "Bash", said=True, command=co_ + ends[3]))
        opens = ("chat open p1 --as game", "chat open --all --as game", "chat open p1 --text '第一件' --as game 2>&1 | head", "for i in p1; do " + co_ + "chat open $i --as game; done")
        self.assertEqual([go("B", "Bash", command=co_ + c) for c in opens], [2] * 4); self.assertEqual([go("B", "Bash", "ag1", command=co_ + c) for c in opens], [0] * 4)                     # 给项目开对话也一样
        self.assertIn("flow open --as game", go("B", "Bash", said=True, command=co_ + opens[0])); self.assertIn("flow open --as <部门>", go("B", "Bash", said=True, command=co_ + opens[1]))
        self.assertEqual([go(w, "Bash", command=co_ + c) for w, c in (("B", "chat open game --text '先看交办' --tag v2 --as partner 2>&1"), ("B", "chat prompt p1"), ("B", "chat cancel p1 --as partner"), ("L", "chat open p1 --as p1"))], [0] * 4)
        self.assertEqual([go("B", "Bash", command=co_ + "project close p1 --as game --look"), go("L", "Bash", command=co_ + ends[0]), go("B", "Bash", command=co_ + "project tell p1 --as partner --text 'co.py project close p1'")], [0] * 3)
        self.run_("bind", "--id", "game", "--session", "D"); self.assertEqual(go("D", "Bash", command=co_ + ends[0]), 0)                                                                      # 部门自己的对话可以
        self.assertEqual([go("B", "Bash", command=f'python3 "/a b/co.py" task submit T001'), go("B", "Edit", file_path=f), go("B", "Write", file_path=str(d / "new/b.md"))], [2] * 3)
        self.assertEqual([go("B", "Bash", command=co_ + c) for c in ("today", "project tell p1 --as partner --text '请跑 co.py task start T001'", "task brief T001", "task move T001 --as game --to p2", "next")], [0] * 5)
        self.assertEqual([go("B", "Write", file_path=str(Path(self.tmp.name, "note.md"))), go("L", "Edit", file_path=f), go("L", "Bash", command=co_ + "task start T001"), go("other", "Edit", file_path=f)], [0] * 4)


class Login(Base):
    def need(self, sid, *a, code=0, who="p1"):
        self.as_session(sid)
        return self.run_("login", "need", "https://member.example.com/x", "--as", who, *a, code=code)

    def test_many_chats_one_login(self):
        self.firm(); a, b = self.task(path="a"), self.task(path="b")
        self.run_("task", "start", a)
        self.assertIn("第一个", self.need("S1", "--task", a, "--link", "claude://x"))
        for sid in ("S2", "S3"):
            self.assertIn("别打开登录页", self.need(sid, "--task", b))
        s = co.load()
        self.assertEqual([(k["title"].split("（")[0], k["tasks"]) for k in s["asks"].values()], [("登录 example.com", [a, b])])
        self.assertEqual((s["tasks"][a]["state"], s["tasks"][a]["attempts"]), ("waiting", 0))
        self.assertIn("别打开登录页", self.run_("login", "show", "www.example.com")); self.assertIn("要登录", self.run_("context"))
        self.need("S4", "--where", "Chrome", code=2)                                       # 换浏览器就得多登录一次
        self.as_session("S1"); self.run_("login", "ok", "example.com", "--as", "game", code=4); out = self.run_("login", "ok", "example.com", "--as", "p1")
        self.assertIn("发到这里：S2、S3", out)
        s = co.load()
        self.assertEqual((s["asks"]["A001"]["state"], s["tasks"][a]["state"], s["tasks"][b]["state"]), ("done", "todo", "todo"))
        self.assertNotIn("要登录", self.run_("context"))

    def test_sign_in_opens_where_it_happens(self):
        self.firm(); self.need("local_a"); self.as_session("local_a"); self.run_("login", "need", "https://shop.example.org/in?token=1", "--as", "p1", "--where", "Chrome")
        self.assertEqual([k["link"] for k in co.load()["asks"].values()], ["claude://claude.ai/epitaxy/local_a", "https://shop.example.org/in"])            # 内置浏览器：开着登录页的对话；别的浏览器：那个网站
        self.run_("login", "need", "example.net", "--as", "p1", "--where", "Safari"); self.assertEqual(co.load()["asks"]["A003"]["link"], "https://example.net")

    def test_user_says_done_then_someone_checks(self):
        self.firm(); self.need("S1"); del os.environ["CLAUDE_CODE_HOST_SESSION_ID"]
        self.run_("ask", "answer", "A001", "--quote", "办好了")
        self.assertIn("看一眼", self.run_("login", "show", "example.com"))
        self.assertIn("由它来跑", self.need("S2", code=2)); self.assertIn("第一个", self.need("S1")); self.assertEqual(len(co.load()["asks"]), 2)  # 只有开着登录页的那个对话看得出没登录上，由它再请一次

    def test_sign_in_stays_with_the_chat_that_has_it(self):
        self.firm(); y, z = self.task(), self.task(path="z"); self.run_("project", "add", "--as", "game", "--id", "pub", "--name", "发布组", "--goal", "g", "--dir", self.tmp.name, "--state", "active")
        with co.edit() as s:
            s["org"]["pub"]["session"] = "local_pub"; s["org"]["game"]["session"] = "local_boss"
        self.assertIn("chat open", self.need("local_boss", code=4)); self.assertEqual(co.load()["asks"], {})                      # 登录不开在部门的对话里
        self.need("local_pub", who="pub"); k = co.load()["asks"]["A001"]; self.assertIn("「发布组·负责人」那个对话", k["title"]); self.assertNotIn("所有对话", k["title"])
        self.assertIn("发给登录着的那个对话", self.need("local_b", "--task", y))
        self.as_session("local_pub"); self.run_("login", "ok", "example.com", "--as", "pub"); self.assertNotIn("别请用户", self.run_("login", "show", "example.com"))
        o = self.need("local_b", code=2); self.assertIn("「发布组·负责人」", o); self.assertEqual(len(co.load()["asks"]), 1); self.assertIn("发给那个对话办", self.run_("login", "show", "example.com"))     # 不再请用户登录第二次
        self.need("local_pub", "--task", z, who="pub"); self.need("local_b", "--where", "Chrome", "--move"); s = co.load(); a, b = s["asks"]["A002"], s["asks"]["A003"]                       # 用户同意换到 Chrome：旧的收掉，等着的活跟过来
        self.assertEqual((a["state"], b["state"], b["tasks"], b["link"]), ("done", "open", a["tasks"], "https://member.example.com/x")); self.assertIn("所有对话", b["title"])
        self.as_session("local_b"); self.run_("login", "ok", "example.com", "--as", "p1"); self.as_session("local_c"); self.assertNotIn("别请用户", self.run_("login", "show", "example.com")); self.need("local_c")  # Chrome 里的谁都看得到

    def test_take_over_when_that_chat_is_gone(self):
        self.firm(); y, z = self.task(), self.task(path="z"); self.as_session("local_old"); self.run_("login", "ok", "example.com", "--as", "p1")
        self.assertIn("--gone", self.need("local_b", code=2)); self.assertIn("--gone", self.run_("login", "show", "example.com"))
        self.assertIn("第一个", self.need("local_b", "--task", y, "--gone")); x = co.load()["logins"]["example.com"]; self.assertEqual((x["chat"], x["state"]), ("local_b", "down"))   # 不用用户另外同意换地方
        self.assertIn("第一个", self.need("local_c", "--task", z, "--gone")); s = co.load(); a, b = s["asks"]["A001"], s["asks"]["A002"]                                                # 待办还挂着，开着登录页的对话没了
        self.assertEqual((a["state"], b["state"], b["tasks"], b["link"]), ("done", "open", [y, z], "claude://claude.ai/epitaxy/local_c")); self.assertEqual(a["tasks"], [y])
        self.assertIn("已经在等", self.need("local_c", "--gone")); self.assertEqual(len(co.load()["asks"]), 2)                                                                     # 自己就是那个对话，写了也不算

    def test_deleted_chat_takes_its_login_along(self):
        self.firm(); t = self.task(); self.run_("bind", "--id", "p1", "--session", "local_l"); self.need("local_l", "--task", t); self.run_("chat", "gone", "local_l", "--as", "p1")
        s = co.load(); self.assertEqual((s["asks"]["A001"]["state"], s["tasks"][t]["state"], s["logins"]["example.com"]["chat"]), ("done", "todo", ""))
        self.as_session("local_b"); self.assertIn("没了", self.run_("login", "show", "example.com")); self.assertIn("第一个", self.need("local_b"))


class Usage(Base):
    def mode(self, used, now=NOW):
        os.environ["CO_NOW"] = now
        self.run_("usage", "--used", used, "--resets", RESET)
        return co.usage_plan(co.load())["mode"]

    def test_modes(self):
        self.assertEqual([self.mode(u) for u in (15, 45, 80)], ["go", "slow", "stop"])

    def test_cap_is_adjustable(self):
        self.firm()
        self.run_("config", "cap", 10, code=3)
        self.run_("config", "cap", 10, "--quote", "这周我要用")
        self.assertEqual(co.usage_plan(co.load())["mode"], "stop")
        self.run_("config", "cap", 100, "--quote", "放开")
        self.assertEqual(co.usage_plan(co.load())["mode"], "go")
        self.run_("config", "cap", 101, "--quote", "x", code=2)

    def test_stop_line_moves_to_codex(self):
        self.firm()
        self.task(path="a"); b = self.task(path="b", worker=["claude", "codex"])
        self.run_("usage", "--used", 85, "--resets", RESET)
        self.assertEqual([(t["id"], w) for t, w in co.pick(co.load(), 3)], [(b, "codex")])

    def test_stale(self):
        self.mode(10)
        self.firm(); t = self.task()
        os.environ["CO_NOW"] = "2026-12-21T20:00:00"
        self.assertEqual(co.usage_plan(co.load())["mode"], "unknown")
        self.run_("task", "start", t, "--manual", code=6)                                  # 用量过期不能当没到线

    def test_tick_lock(self):
        self.firm()
        self.as_session("A")
        self.run_("tick", "begin", code=5)
        self.run_("config", "autopilot", "on", "--quote", "开")
        self.run_("tick", "begin")
        self.as_session("B"); self.run_("tick", "begin", code=5)
        self.as_session("A"); self.run_("tick", "end")
        self.as_session("B"); self.run_("tick", "begin")


class Asks(Base):
    def add(self, title, *a):
        return self.run_("ask", "add", "--as", "partner", "--kind", "choice", "--title", title, "--source", "f", *a).split()[0]

    def test_order(self):
        self.firm()
        self.add("不急", "--urgency", "later"); self.add("普通"); self.add("马上", "--urgency", "now")
        self.add("明天到期", "--due", "2026-12-22"); self.add("卡着活", "--task", self.task())
        self.add("过期了", "--urgency", "later", "--due", "2026-12-20")
        self.assertEqual([k["title"] for _, _, k in co.todo_list(co.load())], ["过期了", "马上", "明天到期", "卡着活", "普通", "不急"])

    def test_nag_interval(self):
        self.add("急", "--urgency", "now"); self.add("普通"); self.add("不急", "--urgency", "later")
        out = self.run_("nag")
        self.assertIn(" 急（", out); self.assertNotIn("普通", out); self.assertNotIn("不急", out)
        self.assertIn("不用催", self.run_("nag"))
        os.environ["CO_NOW"] = "2026-12-24T17:00:00"
        out = self.run_("nag")
        self.assertIn(" 急（", out); self.assertIn("普通", out); self.assertNotIn("不急", out)

    def lead(self, key, title, *a, code=0):
        return self.run_("lead", "--as", "partner", "--key", key, "--title", title, "--source", "Gmail「第五次作业」12-20", *a, code=code)

    def test_lead_hangs_once_and_follows_the_date(self):
        self.lead("gmail:1", "交 第五次作业", "--due", "2026-12-28", "--checked")
        self.assertIn("没有变化", self.lead("gmail:1", "交 第五次作业", "--due", "2026-12-28", "--checked"))
        self.assertIn("改成新的了", self.lead("gmail:1", "交 第五次作业", "--due", "2026-12-30", "--checked"))
        asks = co.load()["asks"]
        self.assertEqual([(k["title"], k["due"], k["options"]) for k in asks.values()], [("交 第五次作业", "2026-12-30", ["办好了", "不用管"])])
        # 没核对过的消息，不能盖掉核对过的标题
        self.lead("gmail:1", "改成去这里付款"); self.assertEqual(co.load()["asks"]["A001"]["title"], "交 第五次作业")
        self.run_("ask", "answer", "A001", "--pick", 1, "--quote", "交了")
        self.assertIn("不再挂", self.lead("gmail:1", "交 第五次作业", "--due", "2026-12-30"))
        self.lead("gmail:1", "交 第五次作业 补充题", "--due", "2027-01-03")
        self.run_("ask", "answer", "A002", "--pick", 2, "--quote", "不管")
        self.assertIn("不再挂", self.lead("gmail:1", "交 第五次作业", "--due", "2027-01-09"))

    def test_lead_marks_unchecked_and_refuses_bad_content(self):
        self.lead("gmail:2", "回复导师"); self.assertIn("原文没核对", self.run_("today"))
        self.lead("gmail:3", "打给 13812345678", code=3); self.lead("gmail:3", "写信给 a@b.com", code=3)
        self.lead("gmail:3", "看邮件", "--link", "https://mail.google.com.evil.com/x", code=3)
        self.lead("gmail:3", "看邮件", "--link", "http://mail.google.com/x", code=3)
        self.lead("gmail:3", "看邮件", "--link", "https://mail.google.com/mail/u/0/#inbox/1")
        self.assertEqual(len(co.load()["asks"]), 2)

    def test_idea_once_a_day_then_goes_to_partner(self):
        self.lead("https://x.org/a", "做一个小工具", "--what", "idea", "--link", "https://x.org/a", "--checked")
        self.lead("https://x.org/b", "再来一个", "--what", "idea", code=5)
        self.run_("ask", "answer", "A001", "--pick", 1, "--quote", "立")
        self.assertIn("立项：做一个小工具", self.run_("context")); self.run_("heard", "M001"); self.assertNotIn("立项：做", self.run_("context"))

    def test_whoever_hears_the_answer_takes_it_off(self):
        self.firm("teams", p1=1, p2=1); t = self.task(); C = "claude://"
        self.run_("hire", "--as", "p1", "--id", "vid", "--name", "视频组", "--level", "team", "--brief", "x", "--kind", "chat", "--session", "local_v"); self.run_("bind", "--id", "p1", "--session", "local_p", "--quote", "x")
        put = lambda who, *a: self.run_("ask", "add", "--as", who, "--project", "p1", "--kind", "self", "--title", "t", "--source", "f", *a)
        self.assertIn("ask answer", put("p1", "--task", t))                                                       # 挂的时候就说清怎么撤
        self.as_session("local_v"); self.assertNotIn("你们挂着", self.run_("context"))                                    # 上级挂的不算自己的
        out = self.run_("ask", "answer", "A001", "--quote", "可以"); self.assertIn("local_p", out); self.assertIn("原话", out)    # 用户在组里答的，组里当场撤，再告诉负责人
        self.assertEqual((co.load()["asks"]["A001"]["state"], co.load()["tasks"][t]["state"], co.load()["inbox"]), ("done", "todo", []))
        self.as_session("local_p"); put("p1"); self.assertIn("A002", self.run_("context")); self.assertNotIn("原话告诉", self.run_("ask", "answer", "A002", "--quote", "好"))

    def test_done_without_a_word_can_be_taken_off(self):
        self.firm("teams", p1=1, p2=1); t = self.task(); self.run_("hire", "--as", "p1", "--id", "art", "--name", "美术组", "--level", "team", "--brief", "x")
        put = lambda who, kind="self", *a: self.run_("ask", "add", "--as", who, "--project", "p1", "--kind", kind, "--title", "t", "--source", "f", *a)
        close = lambda i, who, why="看到标签已经填好了", code=0: self.run_("ask", "close", i, "--as", who, "--why", why, code=code)
        put("p1", "self", "--task", t); close("A001", "p2", code=4); close("A001", "art", code=4); close("A001", "p1", "好", code=2)     # 别的项目、手下都不行；要写清看到什么
        close("A001", "p1"); k = co.load()["asks"]["A001"]; self.assertEqual((k["state"], k["quote"], co.load()["tasks"][t]["state"]), ("done", "", "todo")); self.assertIn("标签", k["answer"])
        put("art", "confirm"); self.assertIn("不等于用户同意", close("A002", "p1")); close("A002", "p1", code=2)                  # 上级能撤手下的
        put("p1"); close("A003", "partner")
        u = self.task(path="b", judge="user"); self.run_("task", "start", u, "--manual"); self.run_("task", "submit", u, "--summary", "s", "--source", "f")
        self.run_("chat", "open", "p1", "--as", "game"); s = co.load(); look, new = s["tasks"][u]["ask"], co.opening(s)["id"]
        close(look, "p1", code=3); close(new, "game", code=2); self.assertEqual({co.load()["asks"][i]["state"] for i in (look, new)}, {"open"})      # 验收要用户说，开对话的由脚本管

    def test_a_report_on_the_board_can_be_taken_off_once_settled(self):
        self.firm(p1=1, p2=1); s = lambda: co.load()
        up = lambda: self.run_("route", "--from", "p1", "--scope", "company", "--text", "记账程序报错", "--source", "f")
        close = lambda i, who, *a, code=0: self.run_("ask", "close", i, "--as", who, "--why", "已经修好，重画没有再报错", *a, code=code)
        up(); self.assertEqual((s()["asks"]["A001"]["by"], s()["asks"]["A001"]["issue"]), ("p1", "I001"))
        self.assertIn("「p1·负责人」", close("A001", "p2", "--done", code=4))                                                      # 说得出是谁挂的
        for who in ("p1", "game", "partner"):
            self.assertIn("--done", close("A001", who, code=3))                                                                    # 要用户定的，谁都不能替用户定
        self.assertEqual((s()["asks"]["A001"]["state"], s()["issues"]["I001"]["state"]), ("open", "open")); self.assertFalse(co.need_plan(s(), s()["projects"]["p1"]))
        close("A001", "partner", "--done"); k, i = s()["asks"]["A001"], s()["issues"]["I001"]
        self.assertEqual((k["state"], k["quote"], i["state"]), ("done", "", "closed")); self.assertIn("没有请用户定", i["decision"]); self.assertTrue(co.need_plan(s(), s()["projects"]["p1"]))
        up(); self.run_("ask", "answer", "A002", "--quote", "先不管"); self.assertEqual(s()["issues"]["I002"]["decision"], "先不管")      # 用户答的照旧

    def test_every_todo_has_someone_who_can_take_it_off(self):
        self.firm(p1=1, p2=1); close = lambda i, who, *a, code=0: self.run_("ask", "close", i, "--as", who, "--why", "已经办完了", *a, code=code)
        self.run_("route", "--from", "p1", "--scope", "company", "--text", "t", "--source", "f")
        with co.edit() as s:
            s["asks"]["A001"]["by"] = ""                                   # 旧账本没记是谁挂的
            co.make_ask(s, "self", "没主的", "f"); co.make_ask(s, "self", "只记了项目的", "f", project="p1")
        self.assertIn("「p1·负责人」", close("A001", "p2", "--done", code=4)); close("A001", "game", "--done")
        self.assertIn("「合伙人」", close("A002", "p1", code=4)); close("A002", "partner")
        close("A003", "p2", code=4); close("A003", "game")

    def test_needs_quote(self):
        self.add("x", "--option", "a", "--option", "b")
        self.run_("ask", "answer", "A001", "--pick", 1, "--quote", " ", code=3)
        self.run_("ask", "answer", "A001", "--pick", 3, "--quote", "c", code=2)


class OneCard(Base):
    """一件活一张卡片：出新版换新的，另做一件并过来，题目并进去；用户能在卡片上看图、提问。"""
    def setUp(self):
        super().setUp()
        self.firm(p1=1, p2=1)

    def look(self, *a, path="a", **kw):
        i = self.task(path=path, judge="user", **kw); self.run_("task", "start", i, "--manual"); self.hand(i, *a); return i

    def hand(self, i, *a, code=0):
        return self.run_("task", "submit", i, "--summary", "做好了", "--source", "f", *a, code=code)

    def choice(self, *a, who="p1", code=0):
        return self.run_("ask", "add", "--as", who, "--project", who, "--kind", "choice", "--title", "用哪个封面", "--source", "g", "--option", "甲", "--option", "乙", *a, code=code)

    def ask(self, i):
        return co.load()["asks"][i]

    def pic(self, name="a.png"):
        p = Path(self.tmp.name).resolve() / name; p.parent.mkdir(exist_ok=True, parents=True); p.write_bytes(b"\x89PNG" + bytes(range(200))); return p

    def test_new_version_replaces_the_card(self):
        t = self.look(); self.run_("ask", "set", "A001", "--as", "p1", "--urgency", "now", "--link", "https://x.org/a"); w = self.task(path="w")
        self.run_("ask", "add", "--as", "p1", "--kind", "self", "--title", "别的", "--source", "f", "--task", w)
        with co.edit() as s:
            s["asks"]["A001"]["tasks"] = [w]; s["asks"]["A002"]["state"] = "done"
        self.assertIn("A003", self.hand(t)); a, b = self.ask("A001"), self.ask("A003")
        self.assertEqual((a["state"], a["into"], b["state"], b["urgency"], b["link"], b["tasks"]), ("done", "A003", "open", "now", "https://x.org/a", [w]))
        self.assertIn("换成 A003", self.run_("ask", "answer", "A001", "--pick", 1, "--quote", "可以", code=2)); self.assertEqual(co.load()["tasks"][t]["state"], "review")      # 给旧版点的通过，不算到新版头上
        self.assertIn("A001\t→A003\t", self.run_("list", "asks", "--all")); self.assertIn("A001 已经换成 A003", self.run_("show", "A001")); self.assertNotIn("换成", self.run_("show", "A003"))      # 只写 done 会被当成点过头了
        self.run_("ask", "answer", "A003", "--pick", 2, "--quote", "字太小"); s = co.load(); self.assertEqual((s["tasks"][t]["state"], s["tasks"][w]["state"]), ("todo", "waiting"))      # 要改，等着的继续等
        self.run_("task", "start", t, "--manual"); self.hand(t); self.assertEqual(self.ask("A004")["tasks"], [w])
        self.run_("ask", "answer", "A004", "--pick", 1, "--quote", "可以"); s = co.load(); self.assertEqual((s["tasks"][t]["state"], s["tasks"][w]["state"]), ("done", "todo"))
        self.hand(t, code=2)

    def test_another_task_takes_over(self):
        a, after = self.look(), self.task(path="z")
        with co.edit() as s:
            s["tasks"][after]["deps"] = [a]
        b = self.task(path="b", judge="user"); self.run_("task", "start", b, "--manual"); self.assertIn("A002", self.hand(b, "--replaces", a))
        s = co.load(); old = s["tasks"][a]; self.assertEqual((old["state"], old["into"], s["asks"]["A001"]["answer"], s["asks"]["A001"]["into"]), ("dropped", b, f"并入 {b}", "A002")); self.assertEqual(s["tasks"][after]["deps"], [b])
        self.assertNotIn("evidence", old)                                                                        # 不算通过
        self.run_("ask", "answer", "A002", "--pick", 2, "--quote", "不如上一版"); self.assertIn("恢复", self.run_("task", "drop", b, "--as", "p1", "--reason", "不要了")); s = co.load()                                  # 接替的不做了，旧的回到用户面前
        self.assertEqual((s["tasks"][a]["state"], s["asks"][s["tasks"][a]["ask"]]["state"], s["asks"]["A002"]["state"]), ("review", "open", "done"))
        c = self.task(path="c", replaces=a); self.assertEqual(co.load()["tasks"][c]["judge"], "user"); self.assertEqual(co.load()["tasks"][a]["into"], c)      # 旧的要用户看，新的也得用户看
        self.assertEqual([k["id"] for k in co.load()["asks"].values() if k["state"] == "open"], [])

    def asked_for(self, path):
        """一件等用户看的活，卡片上带着一道题，还有一件活在等这道题。返回 (活, 等着的)。"""
        a = self.look(path=path); w = self.task(path=path + "w"); q = self.choice("--task", w).split()[0]; look = co.load()["tasks"][a]["ask"]
        self.run_("ask", "merge", q, "--into", look, "--as", "p1"); self.assertEqual((self.ask(look)["tasks"], co.load()["tasks"][w]["state"]), ([w], "waiting")); return a, w

    def test_waiting_work_is_never_left_behind(self):
        st = lambda i: co.load()["tasks"][i]["state"]; look = lambda i: self.ask(co.load()["tasks"][i]["ask"])
        a, w = self.asked_for("a"); self.run_("ask", "answer", look(a)["id"], "--pick", 3, "--quote", "都不好")      # 要改，另开一件接替
        b = self.task(path="b", judge="user"); self.run_("task", "start", b, "--manual"); self.hand(b, "--replaces", a); self.assertEqual((look(b)["tasks"], st(w)), ([w], "waiting"))
        self.run_("ask", "answer", look(b)["id"], "--pick", 1, "--quote", "可以"); self.assertEqual(st(w), "todo")
        a, w = self.asked_for("c"); z = self.task(path="z")
        with co.edit() as s:
            s["tasks"][z]["deps"] = [a]
        n = self.task(path="n", replaces=a); m = self.task(path="m", replaces=n); self.assertEqual(co.load()["tasks"][z]["deps"], [m])
        self.run_("task", "drop", m, "--as", "p1", "--reason", "不要了"); self.assertEqual((st(n), st(a), co.load()["tasks"][z]["deps"]), ("todo", "dropped", [n]))      # 一层一层还回去
        self.run_("task", "drop", n, "--as", "p1", "--reason", "不要了"); k = look(a); self.assertEqual((st(a), k["state"], k["tasks"], k["options"], co.load()["tasks"][z]["deps"], st(w)), ("review", "open", [w], ["通过，甲", "通过，乙", "要改"], [a], "waiting"))
        self.run_("ask", "answer", k["id"], "--pick", 2, "--quote", "乙"); self.assertEqual((st(a), st(w)), ("done", "todo"))
        a, w = self.asked_for("e"); n = self.task(path="en", replaces=w); self.hand(a); self.run_("ask", "answer", look(a)["id"], "--pick", 3, "--quote", "再改改")      # 等着的那件被接替，卡片换过，又说要改
        self.run_("task", "drop", n, "--as", "p1", "--reason", "不要了"); self.assertEqual(st(w), "waiting"); self.run_("task", "start", a, "--manual"); self.hand(a); self.assertEqual(look(a)["tasks"], [w]); self.run_("ask", "answer", look(a)["id"], "--pick", 1, "--quote", "甲"); self.assertEqual(st(w), "todo")
        a, w = self.asked_for("h"); n = self.task(path="hn", replaces=a); m = self.task(path="hm", replaces=n); self.run_("task", "merge", w, "--into", m, "--as", "p1")      # 等的和被等的并进同一件，再一件件撤
        self.run_("task", "drop", m, "--as", "p1", "--reason", "不要了"); self.run_("task", "drop", n, "--as", "p1", "--reason", "不要了"); self.assertEqual((st(a), st(w), look(a)["tasks"]), ("review", "waiting", [w]))
        g = self.task(path="g"); u = self.task(path="u", dep=g); self.assertIn(f"{u} 原来在等它", self.run_("task", "drop", g, "--as", "p1", "--reason", "不做")); self.assertEqual(co.load()["tasks"][u]["deps"], [])
        x = self.task(path="x"); q = self.choice("--task", x).split()[0]; y = self.task(path="y", replaces=x); self.assertEqual(self.ask(q)["tasks"], [y])      # 在等用户的那件被接替，又还回来
        self.run_("task", "drop", y, "--as", "p1", "--reason", "不要了"); self.assertEqual((self.ask(q)["tasks"], st(x)), ([x], "waiting")); self.run_("ask", "answer", q, "--pick", 1, "--quote", "甲"); self.assertEqual(st(x), "todo")

    def test_merged_work_stays_merged_when_a_project_comes_back(self):
        a = self.task(path="a"); b = self.task(path="b", replaces=a)
        with co.edit() as s:
            for t in s["tasks"].values():
                if t["state"] != "dropped":
                    co.shelve(t)
            s["projects"]["p1"]["state"] = "archived"; co.revive(s, s["projects"]["p1"])
        s = co.load()["tasks"]; self.assertEqual((s[a]["state"], s[a]["into"], s[b]["state"]), ("dropped", b, "todo"))

    def test_the_question_stays_on_the_next_version(self):
        t = self.look("--show", str(self.pic())); self.choice("--task", t, "--best", "乙"); out = self.hand(t); k = self.ask("A002")
        self.assertEqual((k["options"], k["best"]), (["通过，甲", "通过，乙", "要改"], "通过，乙")); self.assertIn("选项照上一版", out); self.assertIn("上一版附了 1 个文件", out)
        self.assertNotIn("选项照上一版", self.hand(t, "--option", "丙", "--option", "丁")); self.assertEqual(self.ask("A003")["options"], ["通过，丙", "通过，丁", "要改"])
        self.hand(t, "--option", ""); self.assertEqual(len(self.ask("A004")["options"]), 2)                       # 不用选了
        self.choice("--task", t); self.run_("ask", "set", "A004", "--as", "p1", "--due", "2026-12-30", "--link", "https://x.org/a"); self.run_("ask", "answer", "A004", "--pick", 3, "--quote", "字小"); self.run_("task", "start", t, "--manual")
        self.assertIn("选项照上一版", self.hand(t)); k = self.ask("A005"); self.assertEqual((k["options"], k["due"], k["link"]), (["通过，甲", "通过，乙", "要改"], "2026-12-30", "https://x.org/a")); self.assertIn("另外请选：用哪个封面", k["title"])      # 要改以后题还在
        b = self.task(path="b", judge="user"); self.run_("task", "start", b, "--manual"); self.assertIn("选项照上一版", self.hand(b, "--replaces", t)); self.assertEqual(self.ask("A006")["options"][0], "通过，甲")

    def test_merge_refuses_what_it_should(self):
        a, d, x = self.look(), self.task(path="d"), self.task("p2"); self.qa()
        self.run_("task", "start", d, "--manual"); self.hand(d); self.run_("task", "review", d, "--as", "p1-qa", "accept", "--evidence", "过了")
        self.run_("task", "merge", a, "--into", d, "--as", "p1", code=3)                                          # 做完了又没给用户看过，不能顶替
        self.run_("task", "merge", a, "--into", x, "--as", "game", code=4); self.run_("task", "merge", d, "--into", a, "--as", "p1", code=2)
        n = self.task(path="n"); self.run_("task", "merge", a, "--into", n, "--as", "p2", code=4); self.run_("task", "merge", a, "--into", n, "--as", "p1")
        self.assertIn("并入", self.run_("task", "set", a, "--as", "p1", "--title", "x", code=2)); self.run_("task", "merge", a, "--into", n, "--as", "p1", code=2)

    def test_choice_goes_into_the_review(self):
        t = self.look(); self.assertIn("A001", self.choice("--task", t, "--best", "乙")); k = self.ask("A001")
        self.assertEqual((k["options"], k["best"], k["source"], len(co.load()["asks"])), (["通过，甲", "通过，乙", "要改"], "通过，乙", "f；g", 1)); self.choice("--task", t, code=2)
        self.run_("ask", "answer", "A001", "--pick", 2, "--quote", "乙吧"); s = co.load()["tasks"][t]; self.assertEqual(s["state"], "done"); self.assertIn("乙", s["evidence"])      # 选哪个都算通过
        u = self.look(path="u"); out = self.choice(); self.assertIn("ask merge", out); q = out.split()[0]                       # 各挂各的：提醒并起来
        look = co.load()["tasks"][u]["ask"]; self.run_("ask", "merge", q, "--into", look, "--as", "p2", code=4); self.run_("ask", "merge", look, "--into", q, "--as", "p1", code=2)
        self.run_("ask", "merge", q, "--into", look, "--as", "p1"); self.assertEqual((self.ask(q)["into"], self.ask(look)["options"][-1]), (look, "要改"))
        self.run_("ask", "answer", look, "--pick", 3, "--quote", "都不好"); self.assertEqual(co.load()["tasks"][u]["state"], "todo")
        self.run_("ask", "add", "--as", "p1", "--project", "p1", "--kind", "self", "--title", "x", "--source", "f"); i = list(co.load()["asks"])[-1]
        self.run_("ask", "set", i, "--as", "p1", "--title", "换个说法"); self.assertEqual(self.ask(i)["title"], "换个说法")
        v = self.look(path="v"); self.assertIn("task submit", self.run_("ask", "set", co.load()["tasks"][v]["ask"], "--as", "p1", "--title", "y", code=2))

    def test_pictures_on_the_card(self):
        a, b, v = self.pic(), self.pic("图/b.png"), self.pic("片.mp4")
        t = self.look("--option", f"俯拍@{a}", "--option", "近景@图/b.png", "--best", "近景", "--show", f"成片@{v}"); k = self.ask("A001")
        self.assertEqual((k["options"], k["best"], k["pics"], k["show"]), (["通过，俯拍", "通过，近景", "要改"], "通过，近景", {"1": str(a), "2": str(b)}, [[str(v), "成片"]]))
        h = self.html(); v_ = h[h.index('id="v-asks"'):h.index('id="v-projects"')]; self.assertEqual((v_.count("<video"), v_.count('class="zoom"'), v_.count("选这个")), (1, 2, 2)); self.assertIn("<b>俯拍</b>", h); self.assertIn("<b>近景（建议）</b>", h); self.assertEqual(v_.count(">选这个<"), 2); self.assertIn(f'data-copy="{v}"', h); self.assertEqual(v_.count('class="w video"'), 1)      # 成片占整行，两张封面并排
        self.hand(t, "--show", "没有.png", code=2); self.hand(t, "--show", str(Path(__file__).resolve()), code=2); self.hand(t, "--option", "甲@没有.png", code=2)
        self.assertEqual(co.named(co.load(), "p1", "发到 a@b.com"), ("发到 a@b.com", ""))                            # @ 后面不是文件，就是普通的字
        m = self.task(path="m"); self.run_("task", "start", m, "--manual"); self.hand(m, "--show", str(a), code=2)       # 不给用户看的不用附
        a.unlink(); self.assertIn("文件不在了", self.html())

    def test_pictures_are_found_in_the_source(self):
        self.pic("封面/1.png"); self.pic("封面/2.jpg"); self.pic("c.webp"); f = lambda src, kind="look": [Path(x).name for x, _ in co.found_media(co.load(), {"kind": kind, "project": "p1", "source": src})]
        self.assertEqual(f("封面/"), ["1.png", "2.jpg"]); self.assertEqual(f("说明.md；c.webp、封面/1.png"), ["c.webp", "1.png"]); self.assertEqual((f("c.webp", "self"), f("看聊天记录"), f("")), ([], [], []))
        key = Path(self.tmp.name, "id_rsa"); key.write_text("k"); d = Path(self.tmp.name, "链"); d.mkdir(); (d / "x.png").symlink_to(key); (d / "y.png").symlink_to(self.pic("c.png")); self.assertEqual((f("链/"), f("链/x.png")), (["y.png"], []))      # 快捷方式看它指到哪
        bare = lambda title, src: self.run_("ask", "add", "--as", "p1", "--project", "p1", "--kind", "look", "--title", title, "--source", src)
        self.assertIn("--show", bare("看看新封面", "聊天")); self.assertNotIn("却没附上", bare("看看新封面", "c.webp")); self.assertNotIn("却没附上", bare("看看新规则", "聊天"))

    def test_question_and_answer_on_the_card(self):
        self.look(); say = lambda x, code=0: self.run_("say", "--key", "Q-A001", f"--text={x}", code=code)
        self.as_session("local_p"); say("x", 3); del os.environ["CLAUDE_CODE_HOST_SESSION_ID"]                       # 对话不能替用户问
        say("缩小了还看得清吗？"); k = self.ask("A001"); self.assertEqual((k["state"], k["qa"][0]["who"]), ("open", "user")); self.assertIn("等回答", self.html())
        self.assertIn("缩小了还看得清吗", self.run_("project", "brief", "p1"))
        self.run_("ask", "reply", "A001", "--as", "p2", "--text", "x", code=4); self.run_("ask", "reply", "A001", "--as", "p1", "--text", "长" * 401, code=2)
        self.run_("ask", "reply", "A001", "--as", "p1", "--text", "看得清", "--show", str(self.pic())); h = self.html(); self.assertNotIn("等回答", h); self.assertIn("看得清", h); self.assertEqual(len(self.ask("A001")["show"]), 1)
        self.assertNotIn("卡片上问", self.run_("project", "brief", "p1")); say("那字能再大点吗？")
        self.hand("T001"); self.assertEqual(len(self.ask("A002")["qa"]), 3)                                         # 换成新版，问过的跟着走
        say("旧的", 2)

    def test_listen_wakes_the_right_chat(self):
        self.look(); self.run_("ask", "add", "--as", "p2", "--project", "p2", "--kind", "choice", "--title", "二", "--source", "f", "--option", "甲", "--option", "乙")
        hear = lambda i: self.run_("listen", "--as", i, "--hours", "0.00001", "--every", "0.01")
        self.assertIn("没有新的", hear("p1")); self.run_("say", "--key", "Q-A001", "--text", "为什么？"); self.assertIn("没有新的", hear("p2")); out = hear("p1"); self.assertIn("为什么？", out); self.assertIn("ask reply", out)
        self.assertIn("没有新的", hear("p1")); self.assertIn("正在查", self.html())                                      # 一句只叫一次
        self.run_("ask", "answer", "A002", "--pick", 1, "--quote", "看板上点的：A002 选 1：甲"); self.assertIn("甲", hear("p2")); self.assertIn("没有新的", hear("p2"))      # 看板上答的也叫
        self.run_("project", "tell", "p2", "--as", "game", "--text", "加一关"); self.assertIn("加一关", hear("p2")); self.assertIn("没有新的", hear("p2"))
        with co.ear("p1") as ok:
            self.assertTrue(ok); self.assertIn("已经有一个", hear("p1")); self.assertEqual((co.ear_of(co.load(), "p1"), co.ear_of(co.load(), "p2")), ("p1", ""))
            self.run_("say", "--key", "Q-A001", "--text", "还有呢？"); self.assertIn("没有新的", hear("partner"))          # 有人在听的，合伙人不插手
        self.assertIn("还有呢？", hear("partner"))
        self.run_("say", "--key", "Q-A001", "--text", "部门也在听")
        with co.ear("p1"):
            self.assertIn("没有新的", hear("game"))                                                             # 离事情最近的那个收
        self.assertIn("部门也在听", hear("game"))
        self.run_("ask", "add", "--as", "partner", "--project", "p1", "--kind", "choice", "--title", "合伙人挂的", "--source", "f", "--option", "甲", "--option", "乙"); self.run_("say", "--key", "Q-A003", "--text", "上级替它挂的")
        with co.ear("p1"):
            self.assertIn("没有新的", hear("partner"))
        self.assertIn("上级替它挂的", hear("p1"))

    def test_partner_sees_who_already_got_it(self):
        self.look(); self.run_("ask", "answer", "A001", "--quote", "看板上点的：A001：再等等"); self.assertNotIn("不用再转", "\n".join(co.heard_lines(co.load())))
        self.assertIn("再等等", self.run_("listen", "--as", "p1", "--hours", "0.00001", "--every", "0.01")); self.assertIn("不用再转", "\n".join(co.heard_lines(co.load())))

    def test_listen_says_each_thing_once(self):
        self.look("--option", "甲", "--option", "乙"); hear = lambda i="p1": self.run_("listen", "--as", i, "--hours", "0.00001", "--every", "0.01"); boxed = lambda: next(m["id"] for m in reversed(co.load()["inbox"]) if m["state"] == "open")
        self.run_("ask", "answer", "A001", "--pick", 1, "--quote", "看板上点的：A001 选 1：通过，甲｜快点发"); self.assertEqual(hear().count("快点发"), 1); self.run_("heard", boxed(), "--as", "p1"); self.assertIn("没有新的", hear())
        self.look("--option", "甲", "--option", "乙", path="b"); self.run_("ask", "answer", "A002", "--pick", 2, "--quote", "看板上点的：A002 选 2：通过，乙｜好"); self.run_("heard", boxed(), "--as", "p1"); self.assertIn("没有新的", hear())      # 开始听之前就办完的不再说
        self.look(path="c"); self.run_("ask", "answer", "A003", "--quote", "看板上点的：A003：先等等"); self.assertIn("先等等", hear()); self.run_("heard", boxed(), "--as", "p1")      # 先写了句话，后来才点的，照样听得到
        self.run_("ask", "answer", "A003", "--pick", 1, "--quote", "看板上点的：A003 选 1：通过"); self.assertIn("通过", hear()); self.assertIn("没有新的", hear())
        n = iter([[({}, "x")]]); real = co.news
        with mock.patch.object(co, "news", side_effect=lambda s, i: next(n, [])):                                # 刚看到，就被别人收走了：接着听，不空着叫醒
            self.assertIn("没有新的", hear())
        self.assertIs(co.news, real); held = threading.Event()
        def peek():
            with co.ear("p1", co.fcntl.LOCK_SH, 1):
                held.set(); time.sleep(.25)
        th = threading.Thread(target=peek); th.start(); held.wait(); self.assertIn("没有新的", hear()); th.join()      # 正好有人来看一眼，不算已经有一个在听

    def test_versions_split_the_progress(self):
        at = lambda d: os.environ.update(CO_NOW=f"2026-12-{d}T09:00:00"); ver = lambda *a, code=0: self.run_("project", "set", "p1", "--as", "p1", *a, code=code)
        at(10); ver("--ver", "v1", "--ver-title", "能玩"); a = self.task(path="a"); self.run_("task", "drop", a, "--as", "p1", "--reason", "不做了"); at(15); ver("--ver", "v2"); b = self.look(path="b"); c = self.task(path="c", replaces=b); ver("--ver", "v1", code=2); ver("--ver-title", "x", code=2)
        s = co.load(); d = board.versions(s, s["projects"]["p1"], {}, [t for t in s["tasks"].values() if t["project"] == "p1"])
        self.assertEqual([(x["v"], x["t"], x["e"][:10], [y["l"] for f in x["flow"] for y in f["steps"]]) for x in d], [("v1", "能玩", "2026-12-15", ["活"]), ("v2", "", "", ["活"])])      # 并掉的不单列
        self.assertIn("前面几版：活", d[1]["flow"][0]["steps"][0]["note"])
        src = {"ver": "v3", "flow": [{"name": "做", "steps": []}], "vers": [{"ver": "v2", "title": "二", "start": "2026-12-01 08:00", "end": "2026-12-08 08:00", "flow": [{"name": "旧", "steps": [{"l": "x", "s": "done"}]}]}, {"ver": "v3", "start": "2026-12-12 08:00"}]}
        d = board.versions(s, s["projects"]["p1"], src, [t for t in s["tasks"].values() if t["project"] == "p1"])
        names = lambda d: [(x["v"], [f["name"] for f in x["flow"]], len(x["flow"][-1]["steps"])) for x in d]
        self.assertEqual(names(d), [("v2", ["旧"], 1), ("v3", ["做", "公司派的活"], 2)])                       # 两版中间登记的，算后一版
        src["vers"][0]["end"] = "2026-12-11 08:00"; mine = [t for t in s["tasks"].values() if t["project"] == "p1"]
        self.assertEqual(names(board.versions(s, s["projects"]["p1"], src, mine)), [("v2", ["旧", "公司派的活"], 1), ("v3", ["做", "公司派的活"], 1)])
        s["tasks"][a]["state"] = "todo"; self.assertEqual(names(board.versions(s, s["projects"]["p1"], src, mine))[1][2], 2); self.assertTrue(c)      # 没做完的都在现在这一版


class Heard(Base):
    """用户在对话里说过话，那里还挂着更早的待办：提醒核对，列出原话。"""
    def setUp(self):
        super().setUp()
        self.firm(p1=1, p2=1); self.logs = Path(self.tmp.name, "claude", "projects", "x"); self.logs.mkdir(parents=True); os.environ["CLAUDE_CONFIG_DIR"] = str(self.logs.parents[1])
        self.run_("bind", "--id", "p1", "--session", "sess-1", "--quote", "x")
        self.run_("ask", "add", "--as", "p1", "--project", "p1", "--kind", "choice", "--title", "用哪张", "--source", "f", "--option", "甲", "--option", "乙")

    def speak(self, text, at="2026-12-21T09:30:00", kind="human", busy=False, sid="sess-1", **kw):
        t = dt.datetime.fromisoformat(at).astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z"); o = {"origin": {"kind": kind}}
        d = {"type": "attachment", "attachment": {"type": "queued_command", "prompt": text, **o}} if busy else {"type": "user", "message": {"content": [{"type": "text", "text": text}]}, **o}
        with open(self.logs / f"{sid}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({**d, "timestamp": t, **kw}, ensure_ascii=False) + "\n")

    def late(self, h=2):
        return (co.now() + dt.timedelta(hours=h)).isoformat()

    def test_only_what_the_user_typed(self):
        self.assertEqual(words.said("sess-1", "2020-01-01 00:00"), [])
        for x in (dict(text="别的对话说的", kind="peer"), dict(text="<task-notification>好了</task-notification>"), dict(text="<bash-input>ls</bash-input>"), dict(text="没打的", hostSaysNotTyped=True), dict(text="照这个开工：co.py project brief p1")):
            self.speak(**x)
        self.speak("替身说的", isSidechain=True); self.speak("压缩后的", isCompactSummary=True)
        self.speak("用甲 <system-reminder>别<system-reminder>里</system-reminder>的</system-reminder>"); self.speak("中途说的", busy=True); self.speak([{"type": "text", "text": "带块的"}], busy=True)
        self.assertEqual([x for _, x in words.said("sess-1", "2020-01-01 00:00")], ["用甲", "中途说的", "带块的"]); self.assertEqual(words.said("sess-1", "2027-01-01 00:00"), [])

    def test_check_lists_the_words(self):
        chk = lambda *a, code=0: self.run_("ask", "check", *a, code=code)
        self.speak("更早的话", "2026-12-01T08:00:00"); self.assertIn("没在这些对话里说过", chk()); self.speak("就用甲吧", self.late()); out = chk("--as", "p1")
        for x in ("A001", "就用甲吧", "1. 甲", "sess-1", "不替用户判通过"):
            self.assertIn(x, out)
        self.assertNotIn("更早的话", out); self.assertIn("没在这些对话里说过", chk("--as", "p2")); self.assertIn("A001", chk("--as", "partner")); self.assertIn("ask check", self.run_("project", "brief", "p1"))
        self.assertEqual(co.load()["asks"]["A001"]["state"], "open")                                             # 只提醒，不替用户答
        chk("A001", "--as", "p1", code=2); chk("A001", "--as", "p2", "--why", "说的是别的事", code=4)
        self.run_("ask", "add", "--as", "p1", "--project", "p1", "--kind", "choice", "--title", "刚挂的", "--source", "f", "--option", "甲", "--option", "乙"); self.speak("马上就答", (co.now() + dt.timedelta(seconds=20)).isoformat(), sid="sess-1"); self.assertIn("A002", chk())      # 同一分钟里答的也算
        self.run_("ask", "answer", "A002", "--pick", 1, "--quote", "马上就答"); os.environ["CO_NOW"] = self.late(3); chk("A001", "--as", "p1", "--why", "说的是别的事"); self.assertIn("没在这些对话里说过", chk()); self.speak("用乙", self.late(1)); self.assertIn("用乙", chk())

    def test_secrets_are_hidden(self):
        """从对话里摘的、写进账本的，都先遮掉密钥。假密钥拼出来，免得代码仓库把它当真的。"""
        a, b, c = "gh" + "p_" + "aB3dE5gH" * 5, "GOC" + "SPX-" + "x9Yz" * 7, "Zq8Lm2Xw7Rt5Vb1Nc6Kd3Pf9"; gone = "[密钥已遮住]"
        self.speak(f"用{a}登录，还有{b}和 {c}，密码就是hunter22，用甲", self.late()); out = self.run_("ask", "check"); self.assertIn("用甲", out); self.assertEqual(out.count(gone), 4)      # 紧挨着汉字也认得
        for x in (a, b, c, "hunter22"):
            self.assertNotIn(x, out)
        self.run_("ask", "answer", "A001", "--pick", 1, "--quote", f"用甲，令牌：{c}"); self.run_("project", "tell", "p2", "--as", "game", "--text", f"用{a}登录"); os.environ.pop("CO_HOST", None)
        for x in ("memory add", "post"):                                                                                 # 记忆、公告里有密钥就不收，不替人遮
            self.run_(*x.split(), "--as", "game", *(["--key", "k"] if x == "post" else []), "--text", "密码：hunter22", "--source", "s", code=3)
        d = co.HOME / "npm-package-publisher-tool-2025"; d.mkdir(); self.run_("project", "set", "p2", "--as", "game", "--dir", d); self.assertEqual(co.load()["projects"]["p2"]["dir"], str(d))      # 路径和网址照原样存
        u = "https://example.com/112233445566778899?pwd=ab12"; self.run_("ask", "add", "--as", "p2", "--project", "p2", "--kind", "self", "--title", "看一下", "--source", "f", "--link", u); self.assertIn(u, [k.get("link") for k in co.load()["asks"].values()])
        with mock.patch.object(co, "readers", lambda: [("甲", lambda: {"x:1": {"next": f"用{a}登录"}}), ("乙", lambda: 1 / 0 if not a else open("/没有/" + b))]):      # 各项目同步来的进度、读坏了的报错
            self.assertIn(gone, co.do_sync()["x:1"]["next"])
        for f in (co.STATE, co.EVENTS, co.SYNC, co.BOARD, co.STATE.with_suffix(".json.bak")):
            x = f.read_text("utf-8"); self.assertFalse(any(k in x for k in (a, b, c, "hunter22")), f)
        self.assertIn(gone, co.load()["asks"]["A001"]["quote"])

    def test_what_counts_as_a_secret(self):
        gone, k = "[密钥已遮住]", "Zq8Lm2Xw7Rt5Vb1Nc6Kd3Pf9"; no = next(x for x in ("11010119900307851" + c for c in "0123456789X") if words.id_no(x))
        for x, y in (("密码 hunter22", "密码 "), ("密码就是hunter22", "密码就是"), ("验证码 482913", "验证码 "), ("password=letmein", "password="), ("密码改成 hunter22", "密码改成 "), ("验证码是：482913", "验证码是："), ("password is: hunter22", "password is: "), ("密码：Passw0rd(2024)", "密码："), ("用 " + "wJ4lrXUtnF3MI/K7MDENG/bPx8fiCYzz9kQ1vT2" + "x", "用 "), ("Authorization: Bearer " + k, "Authorization: Bearer "), ("Cookie: a=1; SESSDATA=abc%2C1", "Cookie: "), ("secret_access_key=wJalr/K7MDENG+bPx", "secret_access_key="), ("证件号" + no, "证件号")):
            self.assertEqual(words.mask(x), y + gone); self.assertEqual(words.mask(y + gone, True), y + gone)              # 遮两遍也一样
        self.assertEqual(words.mask("密码【hunter22】"), f"密码【{gone}】")
        self.assertEqual(words.mask("postgres://me:s3cr3t@db/x"), f"postgres://me:{gone}@db/x")
        for x in ("提交 " + "9b28a053f1e2d3c4b5a6" * 2, "https://docs.google.com/document/d/1AbC9dEf2GhI3jKl4MnO5pQr6StU7vWx8YzA/edit", "token：300000", "token: T006", "token=$MY_TOKEN", "密钥：~/.config/x.json", "密钥：macOS Keychain", "API key: Keychain", "SSH 密钥 id_ed25519", "验证码 120s 过期", "token：3.2M/天", "密码（至少 8 位）", "token：300k-500k", "密码 8~16 位", "api_key=os.getenv('X')", "secret: HMAC-SHA256", "http://127.0.0.1:5200，账号a@b.com", "密码由用户自己填", "密码 12-24 前改掉", "the password is yours", "api key: none", "封面-英文-16x9-B.png",
                  "local_12ab34cd-56ef-4a78-9b01-23cd45ef6789", "https://example.com/112233445566778899", "/x/sk-design-notes-2025-final-draft", "-----BEGIN PRIVATE KEY----- 开头的别贴"):
            self.assertEqual(words.mask(x), x)                                                                             # 编号、网址、文件名、放在哪，都不动
        pem = "-----BEGIN PRIVATE KEY-----\n" + (k * 3)[:64] + "\n" + (k * 3)[:64] + "\nab12==\n"; end = "-----END PRIVATE KEY-----"
        self.assertEqual(words.mask(pem + end + " then read the notes"), gone + " then read the notes"); self.assertEqual(words.mask(pem + "then read the notes"), gone + "\nthen read the notes")
        self.assertEqual(co.scan("公告 https://example.com/112233445566778899"), []); self.assertEqual(co.scan("证件号" + no), ["身份证号"]); self.assertEqual(co.scan("接口用的密码：hunter22"), ["密钥（在「接口用的密码：」后面）"])      # 说得出在哪，不说是什么
        for x in ("eyJ-" * 25000, "密码 " * 33000, "-----BEGIN PRIVATE KEY-----" * 3700):
            n = time.process_time(); words.mask(x, True); self.assertLess(time.process_time() - n, 5)

    def test_every_text_option_is_sorted(self):
        """每个收文字的参数，要么写话（先遮密钥），要么是编号、路径、网址（不碰）。新加的要归一边。"""
        got, keep = set(), set("as_ at cover dep dir done due file from_ handover icon id ids into job keep_file key kinds lead link new now old owner past path project projects replaces resets scope section session show site skip skip_file src tag task ticket to until batch value ver was word worker".split())
        def walk(p):
            for x in p._actions:
                if isinstance(x.choices, dict) and x.nargs == "A...":
                    [walk(q) for q in x.choices.values()]
                elif x.type is None and x.nargs != 0 and not x.choices:
                    got.add(x.dest)
        walk(co.build()); self.assertEqual(got - co.PROSE - keep, set()); self.assertEqual((co.PROSE | keep) - got, set()); self.assertFalse(co.PROSE & keep)

    def test_reminds_once_per_message(self):
        env = {**os.environ, "CO_HOST": "claude", "CLAUDE_CODE_SESSION_ID": "sess-1", "PYTHONIOENCODING": "utf-8"}
        def hook(**kw):
            r = subprocess.run([sys.executable, str(SCRIPTS / "guard.py")], text=True, capture_output=True, encoding="utf-8", env=env, input=json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}, "session_id": "sess-1", "transcript_path": str(self.logs / "sess-1.jsonl"), **kw})); self.assertEqual(r.returncode, 0, r.stderr); return r.stdout
        self.assertEqual(hook(), ""); self.speak("就用甲吧", self.late()); self.assertEqual(hook(agent_id="sub"), "")                      # 子代理不提醒
        o = json.loads(hook())["hookSpecificOutput"]; self.assertIn("A001", o["additionalContext"]); self.assertNotIn("permissionDecision", o); self.assertEqual(hook(), "")
        self.speak("嗯", self.late(3)); self.assertIn("A001", hook()); self.assertNotIn("甲吧", "".join(p.read_text("utf-8") for p in (co.HOME / ".said").iterdir()))      # 原话不留底
        self.run_("ask", "answer", "A001", "--pick", 1, "--quote", "就用甲吧"); self.speak("再说一句", self.late(4)); self.assertEqual(hook(), "")

    def test_private_stays_with_its_ai(self):
        self.speak("就用甲吧", self.late())
        with co.edit() as s:
            s["projects"]["p1"].update(share=False, only="claude")
        with mock.patch.dict(os.environ, {"CO_HOST": "codex"}):
            self.assertNotIn("就用甲吧", self.run_("ask", "check"))
        with mock.patch.dict(os.environ, {"CO_HOST": "claude"}):
            self.assertIn("就用甲吧", self.run_("ask", "check"))


class RuleTools(Base):
    speak, late = Heard.speak, Heard.late

    def setUp(self):
        super().setUp()
        self.firm(p1=1, p2=1); self.logs = Path(self.tmp.name, "claude", "projects", "x"); self.logs.mkdir(parents=True); os.environ["CLAUDE_CONFIG_DIR"] = str(self.logs.parents[1])
        self.run_("bind", "--id", "p1", "--session", "sess-1", "--quote", "x"); self.rec = "game-rec"
        self.speak("字幕太口语化了，改成书面语", (co.now() - dt.timedelta(hours=5)).isoformat())

    def rule(self, *more, text="字幕用书面语", quote="字幕太口语化了", source="sess-1", who="game", at="game", makes="视频字幕", code=0):
        return self.run_("rule", "add", "--as", who, "--at", at, "--makes", makes, "--text", text, "--quote", quote, "--source", source, *more, code=code)

    def get(self, i="R001"):
        return co.load()["rules"][i]

    def ask(self, *more, who="p1", title="选哪个封面"):
        return self.run_("ask", "add", "--as", who, "--kind", "choice", "--title", title, "--source", "f", "--option", "蓝的", "--option", "红的", "--option", "都不要", *more).split()[0]

    def board(self, key, text):
        with mock.patch.object(app, "co_run", lambda *a: (self.run_(*a), {"ok": True})[1]):
            app.do(co.load(), key, text)

    def heard(self, dept="game"):
        return [x[3] for x in co.fresh_words(co.load(), dept)]

    def later(self, h):
        os.environ["CO_NOW"] = self.late(h); self.run_("usage", "--used", "5", "--resets", (co.now() + dt.timedelta(days=3)).isoformat())

    def board_say(self, k, text):
        had = os.environ.pop("CLAUDE_CODE_HOST_SESSION_ID"); self.board(k, f"{k}：{text}"); os.environ["CLAUDE_CODE_HOST_SESSION_ID"] = had

    def begin(self, **kw):
        t = self.task(**kw); self.run_("task", "start", t); return t

    def look(self, path, pick=1, quote="可以"):
        t = self.begin(path=path, makes="视频字幕", judge="user"); self.assertIn("task check", self.run_("task", "submit", t, "--summary", "看看", "--source", "f", code=2))
        self.run_("task", "check", t, "--as", "p1-qa", "--rule", "R001 逐句看过"); self.run_("task", "submit", t, "--summary", "看看", "--source", "f"); s = co.load(); k = s["tasks"][t]["ask"]
        self.assertEqual(s["asks"][k]["ruled"], 1); self.run_("ask", "answer", k, "--pick", pick, "--quote", quote); return t


class Rules(RuleTools):
    """规则本：用户提过的意见记一次；原话要真的说过，谁能记、谁能改。"""
    def test_words_must_be_real(self):
        self.assertIn("没有这句原话", self.rule(quote="字幕要活泼一点", code=3)); self.assertIn("--draft", self.rule(source="某个文件", code=3)); self.assertEqual(co.load()["rules"], {})
        self.assertIn("参考", self.rule()); self.assertEqual((self.get()["state"], self.get()["kinds"]), ("try", ["视频字幕"]))
        self.assertIn("字幕太口语化了", self.run_("show", "R001")); self.assertIn("过目", self.rule("--draft", source="旧文件", text="封面不放水印")); self.assertEqual(self.get("R002")["state"], "new")
        self.assertIn("R001", self.rule(text="字幕要用书面语", quote="改成书面语", code=2)); self.assertIn("R003", self.rule("--anyway", text="字幕要用书面语", quote="改成书面语"))

    def test_quotes_cannot_be_gamed(self):
        self.rule(quote="。", code=2); self.rule(quote="太", code=3); k = self.ask(); self.run_("ask", "close", k, "--as", "p1", "--why", "用户要求封面必须是红色的"); self.rule(quote="封面必须是红色的", source=k, code=3)  # AI 写的撤下理由不是用户的话
        self.rule(); self.run_("rule", "hit", "R001", "--as", "game", "--quote", "改成书面语", "--source", "sess-1", code=2); self.assertEqual(self.get()["state"], "try")  # 一句话截成两段，还是一次

    def test_words_on_the_board_are_read(self):
        a, b, c = self.ask(), self.ask(title="选哪首歌"), self.ask(title="选哪个结尾"); self.board(a, f"{a}：封面的字太小，放大一倍"); self.board(b, f"{b} 选 2：红的"); self.board(c, f"{c} 选 1：蓝的｜人物再靠左一点"); self.board("Q-" + a, "为什么用这个颜色")
        self.assertEqual(sorted(self.heard()), sorted(["字幕太口语化了，改成书面语", "封面的字太小，放大一倍", "人物再靠左一点", "为什么用这个颜色"]))  # 两个字的「红的」太短，不列
        self.rule(quote="封面的字太小", source=a, text="封面的字至少占画面宽的一半", makes="封面"); self.rule(quote="选哪个封面", source=a, text="别的事情", code=3); m = next(m["id"] for m in co.load()["inbox"] if m["key"] == a)
        self.run_("rule", "hit", "R001", "--as", "game", "--quote", "放大一倍", "--source", m, code=2)  # 换个编号，还是那句话
        self.speak("回复：好的好的", self.late(-1)); self.run_("rule", "done", "game", "--as", "game-rec", "--batch", re.search(r"--batch (\d+)", self.run_("rule", "read", "game"))[1]); self.assertEqual(self.heard(), []); self.board("Q-" + a, "那红的好在哪里"); self.assertEqual(self.heard(), ["那红的好在哪里"])  # 同一分钟里又问的也不漏

    def test_a_click_alone_calls_nobody(self):
        self.run_("rule", "done", "game", "--as", "game", "--batch", re.search(r"--batch (\d+)", self.run_("rule", "read", "game"))[1]); a = self.ask("--option", "全部重新画一张", title="选封面"); self.board(a, f"{a} 选 4：全部重新画一张")
        self.later(13); self.assertEqual(self.heard(), ["全部重新画一张"]); self.assertEqual(co.to_read(co.load()), [])

    def test_private_words_never_leak(self):
        self.run_("project", "set", "p1", "--as", "game", "--private"); a = self.ask(); self.board(a, f"{a}：反派最后死在雪山"); b = self.ask(who="game", title="另一件"); self.board(b, f"{b}：标题要再短一点")
        self.assertEqual(self.heard("partner"), []); self.assertEqual(self.heard(), ["标题要再短一点"])
        self.run_("bind", "--id", "p2", "--session", "sess-1", "--quote", "x"); self.assertNotIn("字幕太口语化了，改成书面语", self.heard())  # 一个对话兼着私密的和公开的，也不读
        self.run_("project", "set", "p1", "--as", "game", "--share", "--quote", "可以公开"); self.assertNotIn("反派最后死在雪山", self.heard())

    def test_nothing_is_lost_when_chats_change(self):
        self.speak("旧对话里说的，字再大一点", self.late(-2)); self.run_("bind", "--id", "p1", "--session", "sess-2", "--quote", "x", "--replace"); self.speak("新对话里说的，颜色再浅一点", self.late(-1), sid="sess-2"); self.assertEqual(len(self.heard()), 3)
        self.run_("rule", "done", "game", "--as", "game", "--batch", re.search(r"--batch (\d+)", self.run_("rule", "read", "game"))[1]); self.speak("后绑上的对话，按钮太小了", self.late(-20), sid="sess-3"); self.run_("bind", "--id", "p2", "--session", "sess-3", "--quote", "x"); self.assertEqual(self.heard(), ["后绑上的对话，按钮太小了"])
        self.run_("config", "learn", "off", "--quote", "先别学"); os.environ["CO_NOW"] = self.late(9); self.run_("config", "learn", "on", "--quote", "接着学"); self.assertEqual(self.heard(), [])  # 关着的时候说的不补读

    def test_what_the_user_turned_off_stays_off(self):
        self.rule(); self.run_("rule", "user", "off", "R001"); self.run_("rule", "hit", "R001", "--as", "game", "--quote", "改成书面语", "--source", "sess-1", code=3); self.rule(text="字幕要用书面语", quote="改成书面语", code=3); self.rule("--draft", source="旧文件", code=3); self.assertEqual(self.get()["state"], "off")
        self.speak("字幕还是写得正式一点", self.late(2)); self.run_("rule", "hit", "R001", "--as", "game", "--quote", "字幕还是写得正式一点", "--source", "sess-1"); self.assertEqual(self.get()["state"], "new"); self.assertTrue([k for k in co.load()["asks"].values() if k.get("book") and k["state"] == "open"])

    def test_said_twice_means_two_times(self):
        self.speak("字幕太小了看不清", self.late(-3)); self.speak("字幕太小了看不清", self.late(-1)); hit = lambda code=0, src="sess-1", q="字幕太小了看不清", r="R001": self.run_("rule", "hit", r, "--as", "game", "--quote", q, "--source", src, code=code)
        self.rule(quote="字幕太小了看不清", text="字幕至少占画面高的二十分之一"); hit(); self.assertEqual(self.get()["state"], "on"); hit(2)  # 真说了两遍就是两次，第三次没有了
        self.qa(); t = self.begin(judge="user", makes="无"); send = lambda: (self.run_("task", "submit", t, "--summary", "看看", "--source", "f"), co.load()["tasks"][t]["ask"])[1]; a = send(); self.board("Q-" + a, "封面的字怎么这么小"); b = send()
        self.assertEqual(self.heard().count("封面的字怎么这么小"), 1); self.rule(quote="封面的字怎么这么小", source=a, text="封面标题要大", makes="封面"); hit(2, b, "封面的字怎么这么小", "R002")  # 卡片换了新的，还是那句话

    def test_only_typed_words_are_the_users(self):
        self.board("S-p1", "p1 v1「把封面改成红色」：可以，往下走"); self.board("L-p1", "「p1」要一份分步计划"); self.assertEqual(self.heard(), ["字幕太口语化了，改成书面语"]); self.board("S-p1", "p1 v1「把封面改成红色」：要改｜按钮太挤了"); self.assertIn("按钮太挤了", self.heard()); self.board("S-p1", "p1 v1「把封面改成红色」：先放大一点再说"); self.assertIn("先放大一点再说", self.heard())
        for m in co.load()["inbox"]:
            self.rule(quote="把封面改成红色", source=m["id"], text="封面用红色", makes="封面", code=3)
        with co.edit() as s:
            s["inbox"].append({"id": "M900", "key": "L:X1", "project": "", "text": "立项：所有按钮都做成圆角", "t": co.ts(), "state": "open"})
        self.rule(quote="所有按钮都做成圆角", source="M900", code=3)

    def test_answers_must_come_after_the_question(self):
        self.speak("可以可以，都用", self.late(-3)); self.rule("--draft", source="旧文件"); k = next(k["id"] for k in co.load()["asks"].values() if k.get("book")); self.as_session("sess-1"); go = lambda q, code=0: self.run_("ask", "answer", k, "--pick", 1, "--quote", q, code=code)
        go("可以可以，都用", 3); self.board_say(k, "都用吧，没问题"); go("都用吧，没问题"); self.assertEqual(self.get()["state"], "on")
        os.environ.pop("CLAUDE_CODE_HOST_SESSION_ID"); self.assertIn("重新过目", self.run_("rule", "set", "R001", "--as", "game", "--text", "字幕必须口语化")); self.assertEqual(self.get()["state"], "new")  # 用户采用过的，改了字要再看一遍

    def test_consent_covers_only_what_was_seen(self):
        self.rule("--draft", source="旧文件"); self.speak("这条可以用", self.late(1)); os.environ["CO_NOW"] = self.late(2); on = lambda code=0: self.run_("rule", "on", "R001", "--as", "game", "--quote", "这条可以用", "--source", "sess-1", code=code)
        self.run_("rule", "set", "R001", "--as", "game", "--text", "字幕必须口语化"); on(3); self.speak("这条可以用", self.late(1)); os.environ["CO_NOW"] = self.late(2); on(); self.run_("rule", "set", "R001", "--as", "game", "--text", "又改了意思"); on(3); self.assertEqual(self.get()["state"], "new")
        k = next(k["id"] for k in co.load()["asks"].values() if k.get("book") and k["state"] == "open"); self.speak("都用吧，挺好", self.late(1)); os.environ["CO_NOW"] = self.late(2); self.rule("--draft", source="旧文件", text="用户还没见过的一条")
        self.as_session("sess-1"); self.run_("ask", "answer", k, "--pick", 1, "--quote", "都用吧，挺好"); self.assertEqual([self.get(i)["state"] for i in ("R001", "R002")], ["on", "new"]); os.environ.pop("CLAUDE_CODE_HOST_SESSION_ID")
        k = next(k for k in co.load()["asks"].values() if k.get("book") and k["state"] == "open"); self.assertIn("1 条", k["title"])  # 说完以后才收进来的，另挂一条
        old, was = f"{k['id']} 选 1：{k['options'][0]}", co.stamp(self.get("R002")); self.rule("--draft", source="旧文件", text="又收进来一条别的"); self.assertFalse(app.do(co.load(), k["id"], old)["ok"])  # 页面没刷新就点的，再看一眼
        self.run_("rule", "user", "pass", "game@1", code=2); os.environ["CO_NOW"] = self.late(1); self.run_("rule", "set", "R002", "--as", "game", "--text", "换了个意思"); self.run_("rule", "user", "on", "R002@" + was, code=2); self.run_("rule", "user", "pass", "game@2"); self.assertEqual({r["state"] for r in co.load()["rules"].values()}, {"on"})
        self.rule(text="封面右下角都放水印", makes="封面"); self.run_("rule", "merge", "R002", "--as", "game", "--into", "R004", code=3)  # 用户采用过的，不能并进 AI 自己写的

    def test_the_users_own_rules_are_safe(self):
        self.run_("rule", "user", "new", "game", "--text", json.dumps({"text": "封面不放水印", "kinds": "封面"})); self.rule(text="插图也别放水印", makes="插图")
        self.run_("rule", "off", "R001", "--as", "game", "--why", "过时", code=3); self.run_("rule", "merge", "R001", "--as", "game", "--into", "R002", code=3); self.run_("rule", "merge", "R002", "--as", "game", "--into", "R001", code=3); self.assertEqual(self.get()["kinds"], ["封面"])

    def test_recorders_questions_get_read(self):
        self.run_("rule", "done", "game", "--as", "game", "--batch", re.search(r"--batch (\d+)", self.run_("rule", "read", "game"))[1]); a = self.run_("ask", "add", "--as", "game-rec", "--kind", "choice", "--title", "字要多大", "--source", "f", "--option", "大一号就行", "--option", "保持现在").split()[0]; self.board(a, f"{a} 选 1：大一号就行")
        self.later(13); self.assertEqual([(n["id"], k) for n, k in co.to_read(co.load())], [("game", 1)]); self.rule(quote="大一号就行", source=a, text="封面的字比现在大一号")

    def test_taking_back_does_not_redo_the_work(self):
        self.rule("--always"); qa = self.qa(); old = (co.now() - dt.timedelta(hours=9)).isoformat()
        with co.edit() as s:
            s["trust"] = {"game|视频字幕": {"n": 0, "on": True, "tasks": []}}
        real = co.now().isoformat(); os.environ["CO_NOW"] = old; self.run_("usage", "--used", "5", "--resets", (co.now() + dt.timedelta(days=3)).isoformat()); a, b = self.begin(path="a", makes="视频字幕", judge="user"), self.begin(path="b", makes="视频字幕", judge="user"); [self.run_("task", "submit", t, "--summary", "好了", "--source", "f") for t in (a, b)]
        self.run_("task", "check", b, "--as", qa, "--rule", "R001 逐句看过"); os.environ["CO_NOW"] = real; self.run_("rule", "user", "ask", "game|视频字幕"); s = co.load(); x, y = s["tasks"][a], s["tasks"][b]
        self.assertEqual((x["state"], x["judge"], x["attempts"]), ("todo", "user", 0)); self.assertIn("成品不用重做", self.run_("task", "brief", a)); self.assertEqual((y["state"], s["asks"][y["ask"]]["ruled"], y.get("checked")), ("review", 1, None)); self.run_("task", "submit", b, "--summary", "第二版", "--source", "f", code=2)  # 又改了一版，要重新核对

    def test_who_may_write(self):
        self.rule(who="p2", code=4); self.rule(who="p1", at="p2", code=4)
        self.rule("--about", "all", who="partner", at="partner", makes="", text="全公司都写书面语"); self.assertEqual(self.get()["state"], "try")  # 全公司的也是说一次先参考
        self.run_("rule", "read", "game"); self.rule(who=self.rec, text="字幕最多两行")
        self.run_("hire", "--as", "partner", "--id", "media", "--name", "媒体部", "--level", "dept", "--kind", "role", "--brief", "x"); self.rule(who=self.rec, at="media", text="别的部门", code=4)

    def test_twice_is_a_must(self):
        self.rule(); self.speak("怎么又这么口语化", self.late(-1)); self.run_("rule", "hit", "R001", "--as", "game", "--quote", "怎么又这么口语化", "--source", "sess-1")
        self.assertEqual((self.get()["state"], len(self.get()["said"])), ("on", 2)); self.run_("rule", "hit", "R001", "--as", "game", "--quote", "怎么又这么口语化", "--source", "sess-1", code=2)
        self.rule("--always", text="以后封面都不放字", makes="封面", quote="改成书面语"); self.assertEqual(self.get("R002")["state"], "on")

    def test_merge_off_and_limit(self):
        self.rule(); self.speak("怎么又这么口语化", self.late(-1)); self.rule("--anyway", text="字幕要用书面语", quote="怎么又这么口语化", makes="封面")
        self.run_("rule", "merge", "R002", "--as", "game", "--into", "R001"); r = self.get(); self.assertEqual((r["state"], r["kinds"], len(r["said"])), ("on", ["视频字幕", "封面"], 2)); self.assertEqual(self.get("R002")["state"], "off")
        with mock.patch.object(rulebook, "MAX", 1):
            self.assertIn("rule merge", self.rule("--always", text="另外一件完全不同的事情", quote="改成书面语", code=2))
        self.run_("rule", "off", "R001", "--as", "game", "--why", "过时了"); self.assertNotIn("字幕用书面语", self.run_("rule", "list", "game")); self.assertIn("字幕用书面语", self.run_("rule", "list", "game", "--all"))

    def test_recorder_reads_new_words_only(self):
        self.speak("别的项目里的话不归这儿管", self.late(-1), sid="sess-9"); out = self.run_("rule", "read", "game")
        for x in ("game-rec", "字幕太口语化了，改成书面语", "出处 sess-1", "rule done game"):
            self.assertIn(x, out)
        self.assertNotIn("别的项目里的话", out); self.assertEqual(co.load()["org"]["game-rec"]["parent"], "game"); batch = re.search(r"--batch (\d+)", out)[1]
        self.run_("rule", "done", "game", "--as", "game-rec", "--batch", batch); self.assertIn("没有新的话", self.run_("rule", "read", "game")); self.speak("封面的字太小", self.late()); os.environ["CO_NOW"] = self.late(3)
        out = self.run_("rule", "read", "game"); self.assertIn("封面的字太小", out); self.assertNotIn("书面语，", out.split("■")[1])
        self.run_("rule", "done", "game", "--as", "game-rec", "--batch", batch, code=2)

    def test_shift_calls_the_recorder(self):
        s = co.load(); self.assertEqual([(n["id"], k) for n, k in co.to_read(s)], [("game", 1)]); self.assertIn("rule read game", co.read_lines(s)[0])
        s["rule_ran"]["game"] = co.sec(); self.assertEqual(co.to_read(s), []); s["rule_ran"] = {}; s["config"]["learn"] = False; self.assertEqual(co.to_read(s), []); s["config"]["learn"] = True; s["config"]["cap"] = 5; self.assertEqual(co.to_read(s), [])      # 到了停线不叫
        self.run_("config", "learn", "off", "--quote", "先别学"); self.run_("rule", "read", "game", code=5)

    def test_partner_chat_is_read_too(self):
        self.run_("bind", "--id", "partner", "--session", "sess-p", "--quote", "x"); self.speak("封面的人物要再大一点", self.late(-1), sid="sess-p"); out = self.run_("rule", "read", "partner")
        for x in ("partner-rec", "封面的人物要再大一点", "<部门编号>", "rule done partner"):
            self.assertIn(x, out)
        self.assertNotIn("太口语化", out); self.assertNotIn("封面的人物", self.run_("rule", "read", "game")); self.assertIn("partner", str(co.to_read(co.load())))
        self.rule(who="partner-rec", text="封面人物占画面一半以上", quote="封面的人物要再大一点", source="sess-p", makes="封面"); self.assertEqual(self.get()["at"], "game")

    def test_other_departments_rules_are_not_shown(self):
        self.run_("hire", "--as", "partner", "--id", "media", "--name", "媒体部", "--level", "dept", "--kind", "role", "--brief", "x")
        self.rule("--draft", who="media", at="media", source="旧文件"); out = self.rule(text="字幕要用书面语"); self.assertIn("rule up R002", out); self.assertNotIn("字幕用书面语", out)

    def test_only_what_helps_every_project(self):
        self.assertIn("所有项目", self.rule(who="p1", at="p1", code=2)); self.run_("project", "add", "--as", "game", "--id", "p3", "--name", "像素猫快跑", "--goal", "g", "--dir", self.tmp.name, "--state", "active")
        self.assertIn("像素猫快跑", self.rule(text="「像素猫快跑」的背景用暖色", code=2)); self.rule(text="背景的颜色衬托主角"); self.run_("rule", "set", "R001", "--as", "game", "--text", "像素猫快跑的背景衬托主角", code=2)
        self.run_("rule", "user", "new", "p1", "--text", json.dumps({"text": "只管这个项目"}), code=2); self.assertEqual(list(co.load()["rules"]), ["R001"])
        out = self.run_("rule", "read", "game"); self.assertIn("不是这一次的答案", out); self.assertNotIn('value="p1"', self.html().split('id="rua"')[1].split("</select>")[0])

    def top(self, about, text, *more, who="partner", quote="字幕太口语化了", makes="", code=0):
        """记一条全公司的。quote 空着是从项目清单看出来的。"""
        said = ["--quote", quote, "--source", "sess-1"] if quote else []
        return self.run_("rule", "add", "--as", who, "--at", "partner", *(["--about", about] if about else []), "--makes", makes, "--text", text, *said, *more, code=code)

    def test_company_keeps_only_what_fits_every_department(self):
        self.rule(); self.assertIn("--about", self.top("", "文字用书面语", code=2)); self.assertIn("视频字幕", self.top("all", "文字用书面语", makes="视频字幕", code=2)); self.assertIn("视频字幕", self.top("all", "视频字幕用书面语", code=2))
        self.rule("--about", "run", text="先出小样", code=2); self.top("all", "对外的文字用书面语"); self.assertEqual((self.get("R002")["about"], self.get("R002")["kinds"]), ("all", []))
        self.run_("rule", "set", "R002", "--as", "partner", "--makes", "封面", code=2); self.run_("rule", "set", "R002", "--as", "partner", "--text", "视频字幕用书面语", code=2); self.assertIn("【通用标准】", self.run_("rule", "list", "partner"))
        f = Path(self.tmp.name, "r.json"); go = lambda code=0, **kw: (f.write_text(json.dumps([{"at": "partner", "text": "给两三个方案再定", "said": [{"q": "出三个方案", "src": "旧对话", "t": "2026-11-01"}], **kw}]), "utf-8"), self.run_("rule", "load", f, "--as", "partner", code=code))[1]
        go(2); go(2, about="run", kinds=["封面"]); go(about="run"); self.assertEqual((self.get("R003")["about"], self.get("R003")["state"]), ("run", "new"))

    def test_project_preferences(self):
        few = lambda *ids, code=0, about="pick", text="偏好马上用得上的小工具": self.top(about, text, "--projects", ",".join(ids), quote="", code=code)
        self.run_("project", "add", "--as", "game", "--id", "p3", "--name", "第三个", "--goal", "g", "--dir", self.tmp.name, "--state", "active"); self.assertIn("3", few("p1", "p2", code=2)); few("p1", "p2", "没有", code=2); few("p1", "p2", "p3", about="run", code=2); few(code=2)
        self.run_("project", "set", "p2", "--as", "game", "--private"); self.assertIn("p2", few("p1", "p2", "p3", code=2)); self.run_("project", "set", "p2", "--as", "game", "--share", "--quote", "可以公开"); few("p1", "p2", "p3")
        self.assertEqual((self.get()["state"], self.get()["from"], self.get()["said"]), ("try", ["p1", "p2", "p3"], [])); self.speak("小工具优先做", self.late(-1)); self.speak("还是先做小工具", self.late(-2)); [self.run_("rule", "hit", "R001", "--as", "partner", "--quote", q, "--source", "sess-1") for q in ("小工具优先做", "还是先做小工具")]
        self.assertEqual(self.get()["state"], "try"); self.run_("rule", "user", "on", "R001"); self.assertEqual((self.get()["state"], self.get()["seal"]), ("try", True))  # 只供参考，提过几次、采用了也不是「必须遵守」
        self.assertIn("偏好马上", self.run_("flow", "new", "--as", "game")); self.assertNotIn("偏好马上", self.run_("project", "brief", "p1")); t = self.begin(makes="封面"); self.assertNotIn("偏好马上", self.run_("task", "brief", t)); h = self.html(); self.assertIn("从这些项目看出来的", h); self.assertIn("依据 3 个项目", h)
        self.run_("rule", "user", "off", "R001"); few("p1", "p2", "p3", code=3)  # 用户停用的，不能换个依据再记一遍

    def test_ways_of_working_go_to_the_lead(self):
        self.qa(); self.run_("rule", "read", "game"); self.top("run", "先出小样，方向确认后再做完整版", "--always", who=self.rec); self.assertEqual(self.get()["state"], "on")  # 部门的记录员听到的，也能记到全公司
        self.run_("rule", "off", "R001", "--as", self.rec, "--why", "x", code=4); self.run_("rule", "set", "R001", "--as", self.rec, "--text", "别的", code=4); self.top("run", "别的事情", who="p1", code=4)
        self.assertIn("先出小样", self.run_("project", "brief", "p1")); self.assertIn("先出小样", self.run_("flow", "new", "--as", "game")); t = self.begin(makes="封面"); self.assertNotIn("先出小样", self.run_("task", "brief", t))
        self.run_("task", "submit", t, "--summary", "好了", "--source", "f"); self.run_("task", "review", t, "--as", "p1-qa", "accept", "--evidence", "看过")  # 不拿去核对成品
        with co.edit() as s:
            s["trust"]["game|封面"] = {"n": 3, "on": True, "tasks": []}
        self.top("run", "给两三个方案再定", quote="改成书面语"); self.assertTrue(co.load()["trust"]["game|封面"]["on"])  # 说的不是成品，放过手的不收回
        self.as_session("sess-1"); self.assertIn("先出小样", co.new_mail("list"))

    def test_shared_standards_are_checked_everywhere(self):
        self.run_("hire", "--as", "partner", "--id", "media", "--name", "媒体部", "--level", "dept", "--kind", "role", "--brief", "x")
        with co.edit() as s:
            s["trust"].update({f"{d}|封面": {"n": 3, "on": True, "tasks": []} for d in ("game", "media")})
        self.qa(); self.top("all", "对外的文字用书面语", "--always"); s = co.load(); self.assertEqual([s["trust"][f"{d}|封面"]["on"] for d in ("game", "media")], [False, True])  # 在哪个部门说的，就收回哪个部门的
        t = self.begin(makes="封面"); self.assertIn("对外的文字", self.run_("task", "brief", t)); self.run_("task", "submit", t, "--summary", "好了", "--source", "f"); self.assertIn("R001", self.run_("task", "review", t, "--as", "p1-qa", "accept", "--evidence", "看过", code=2))

    def test_company_recorder_sees_the_projects(self):
        self.run_("bind", "--id", "partner", "--session", "sess-p", "--quote", "x"); self.speak("先给我看小样", self.late(-1), sid="sess-p"); self.run_("project", "set", "p2", "--as", "game", "--private"); out = self.run_("rule", "read", "partner")
        for x in ("项目偏好", "推进方式", "通用标准", "公司的项目", "■ 游戏部（1 个）", "p1（进行中）"):
            self.assertIn(x, out)
        self.assertNotIn("p2", out)

    def test_the_company_page(self):
        self.top("all", "对外的文字用书面语"); self.top("run", "先出小样", quote="改成书面语"); h = self.html(); box = h.split('class="rd" data-d="partner"')[1].split('class="rd" data-d="game"')[0]
        self.assertLess(box.index("推进方式"), box.index("通用标准")); self.assertNotIn("所有成品", box); self.assertIn('<span class="kd">参考</span>', box); u = lambda what, i, **d: self.run_("rule", "user", what, i, "--text", json.dumps(d))
        u("new", "partner", text="作品要能公开展示", about="pick", kinds="封面"); u("set", "R002", text="先出小样再做完整的", about="run"); u("new", "game", text="按钮要大", about="pick")
        self.assertEqual([(r["at"], r.get("about"), r["state"], r["kinds"]) for r in co.load()["rules"].values()], [("partner", "all", "try", []), ("partner", "run", "on", []), ("partner", "pick", "try", []), ("game", None, "on", [])])

    def test_redo_the_whole_set(self):
        f = Path(self.tmp.name, "r.json"); f.write_text(json.dumps([{"at": "game", "kinds": ["封面"], "text": "封面的字体要醒目、美观", "said": [{"q": "改成书面语", "src": "旧对话", "t": "2026-11-01"}]}]), "utf-8")
        self.rule("--always"); self.rule(text="封面的字用粗黑体", makes="封面", quote="改成书面语"); u = lambda *a: self.run_("rule", "user", *a); u("new", "game", "--text", json.dumps({"text": "用户自己写的"})); u("off", "R002"); self.rule("--draft", source="旧文件", text="用户采用过的"); u("on", "R004"); self.rule("--draft", source="旧文件", text="还没过目的")
        self.assertIn("换掉原来的 2 条：R001、R005", again := self.run_("rule", "load", f, "--as", "partner", "--fresh")); self.assertIn("1 条已经在用", again); self.assertEqual({i: r["state"] for i, r in co.load()["rules"].items()}, {"R002": "off", "R003": "on", "R004": "on", "R006": "new"})
        self.assertIn("1 条", next(k["title"] for k in co.load()["asks"].values() if k.get("book") and k["state"] == "open")); self.run_("rule", "load", f, "--as", "p1", "--fresh", code=4); self.assertEqual(len(co.load()["rules"]), 4)
        self.top("run", "先出小样"); self.run_("rule", "load", f, "--as", "partner", "--fresh"); self.assertIn("R007", co.load()["rules"])  # 文件里没写到的那本不动

    def test_private_projects_are_not_read(self):
        self.run_("project", "set", "p1", "--as", "game", "--private"); self.assertIn("没有新的话", self.run_("rule", "read", "game")); self.assertEqual(co.to_read(co.load()), [])


    def test_the_company_recorder_has_no_department(self):
        self.run_("bind", "--id", "partner", "--session", "sess-p", "--quote", "x"); self.speak("封面的人物要再大一点", self.late(-1), sid="sess-p"); self.run_("rule", "read", "partner"); s = co.load()
        self.assertEqual((s["org"]["partner-rec"]["parent"], co.chat_title(s, "partner-rec"), co.chat_title(s, "game-rec") if "game-rec" in s["org"] else ""), ("partner", "公司·记录员", ""))
        self.run_("rule", "read", "game"); self.assertEqual(co.chat_title(co.load(), "game-rec"), "游戏部·记录员"); self.assertIn("记录员", self.html())
        for x in (("context",), ("board",), ("list", "org"), ("show", "partner-rec"), ("dismiss", "--as", "partner", "--id", "partner-rec", "--reason", "x")):
            self.run_(*x)
        self.run_("rule", "read", "partner"); self.as_session("sess-duty"); self.run_("config", "autopilot", "on", "--quote", "开"); self.run_("tick", "begin"); self.assertTrue((co.ROOT / "projects/p1/project.md").exists())


class RuleChecks(RuleTools):
    """派活带上规则，验收逐条核对，连着没改就放手；看板上的「记忆」页。"""
    def test_brief_carries_the_right_rules(self):
        self.rule("--always"); self.rule("--always", text="封面不放水印", makes="封面", quote="改成书面语"); t = self.task(makes="视频字幕")
        b = self.run_("task", "brief", t); self.assertIn("必须遵守", b); self.assertIn("R001", b); self.assertNotIn("R002", b); self.assertNotIn("太口语化", b)          # 只给规则，不给用户原话
        b = self.run_("task", "brief", self.task(path="b")); self.assertIn("R002", b); b = self.run_("task", "brief", self.task(path="c", makes="无")); self.assertNotIn("R001", b)
        self.assertIn("R001", self.run_("project", "brief", "p2"))

    def test_all_memories_go_out(self):
        for i in range(12):
            self.run_("memory", "add", "--as", "p1", "--text", f"第 {i} 件事", "--source", "f")
        self.assertIn("第 0 件事", self.run_("task", "brief", self.task()))

    def test_must_be_checked_before_review(self):
        self.rule("--always"); qa = self.qa(); t = self.begin()
        self.run_("task", "submit", t, "--summary", "好了", "--source", "f"); self.assertIn("--makes", self.run_("task", "review", t, "--as", qa, "accept", "--evidence", "看过", code=2))
        self.run_("task", "set", t, "--as", "p1", "--makes", "视频字幕"); self.assertIn("R001", self.run_("task", "review", t, "--as", qa, "accept", "--evidence", "看过", code=2))
        self.run_("task", "check", t, "--as", "p1", "--rule", "R001 全是书面语", code=4); self.run_("task", "check", t, "--as", qa, "--rule", "R009 没有的", code=2)
        self.run_("task", "check", t, "--as", qa, "--bad", "R001 第三句是口语"); self.assertEqual(self.get()["missed"], 1); self.run_("task", "review", t, "--as", qa, "accept", "--evidence", "看过", code=2)
        self.run_("task", "check", t, "--as", qa, "--rule", "R001 逐句看过"); self.run_("task", "review", t, "--as", qa, "accept", "--evidence", "看过"); self.assertEqual(co.load()["tasks"][t]["state"], "done")

    def test_a_new_version_is_checked_again(self):
        self.rule("--always"); qa = self.qa(); t = self.begin(makes="视频字幕"); send = lambda: self.run_("task", "submit", t, "--summary", "好了", "--source", "f"); check = lambda: self.run_("task", "check", t, "--as", qa, "--rule", "R001 逐句看过")
        send(); check(); send(); self.run_("task", "review", t, "--as", qa, "accept", "--evidence", "看过", code=2); check(); self.run_("task", "review", t, "--as", qa, "reject", "--reason", "再改")
        self.run_("task", "start", t); send(); self.run_("task", "review", t, "--as", qa, "accept", "--evidence", "看过", code=2)

    def test_changed_rule_is_checked_again(self):
        self.rule("--always"); qa = self.qa(); t = self.begin(makes="视频字幕"); self.run_("task", "submit", t, "--summary", "好了", "--source", "f"); self.run_("task", "check", t, "--as", qa, "--rule", "R001 逐句看过")
        self.run_("rule", "set", "R001", "--as", "game", "--text", "字幕用书面短句"); self.run_("task", "review", t, "--as", qa, "accept", "--evidence", "看过", code=2)

    def test_outsourced_work_is_checked_too(self):
        self.rule("--always"); self.qa(); t = self.task(worker="codex", path=None, makes="视频字幕", judge="user"); bin_ = Path(self.tmp.name, "bin"); bin_.mkdir()
        f = bin_ / "codex"; f.write_text('#!/bin/sh\nwhile [ "$1" != "-o" ]; do shift; done\necho "结论在这" > "$2"\n'); f.chmod(0o755); os.environ["PATH"] = f"{bin_}:{os.environ['PATH']}"
        self.assertIn("核对完规则", self.run_("run", "codex", t)); x = co.load()["tasks"][t]; self.assertEqual((x["state"], x.get("ask")), ("doing", None))
        self.run_("task", "check", t, "--as", "p1-qa", "--rule", "R001 逐句看过"); self.run_("task", "submit", t, "--summary", "看看", "--source", "f"); self.assertTrue(co.load()["tasks"][t]["ask"])

    def test_pictures_mean_a_product(self):
        self.rule("--always"); self.qa(); f = Path(self.tmp.name, "a.png"); f.write_bytes(b"x"); t = self.begin(judge="user"); self.assertIn("视频字幕", self.run_("task", "submit", t, "--summary", "看看", "--source", "f", "--makes", "无", "--show", f, code=2))
        self.run_("task", "submit", t, "--summary", "看看", "--source", f, "--makes", "无", code=2); self.assertEqual(co.load()["tasks"][t]["state"], "doing")  # 图写在来源里也一样
        self.run_("ask", "add", "--as", "p1", "--project", "p1", "--kind", "look", "--title", "看看封面", "--source", "f", "--show", f, "--task", t, code=2)

    def test_no_product_needs_no_check(self):
        self.rule("--always"); qa = self.qa(); t = self.begin(makes="无"); self.run_("task", "submit", t, "--summary", "好了", "--source", "f"); self.run_("task", "review", t, "--as", qa, "accept", "--evidence", "看过")

    def test_old_tasks_are_left_alone(self):
        qa = self.qa(); t = self.begin()
        with co.edit() as s:
            s["tasks"][t].pop("ruled")
        self.rule("--always"); self.run_("task", "submit", t, "--summary", "好了", "--source", "f"); self.run_("task", "review", t, "--as", qa, "accept", "--evidence", "看过")

    def test_let_go_after_three(self):
        self.rule("--always"); self.qa()
        for p in "abc":
            self.look(p)
        k = next(k for k in co.load()["asks"].values() if k.get("trust")); self.assertIn("视频字幕", k["title"]); self.run_("ask", "answer", k["id"], "--quote", "行", code=2)
        
        open_ = self.begin(path="x", makes="视频字幕", judge="user"); self.run_("task", "check", open_, "--as", "p1-qa", "--rule", "R001 逐句看过"); self.run_("task", "submit", open_, "--summary", "看看", "--source", "f")
        self.run_("ask", "answer", k["id"], "--pick", 1, "--quote", "以后不用看"); t = self.task(path="d", makes="视频字幕", judge="user"); self.assertEqual(co.load()["tasks"][t]["judge"], "reviewer")
        self.run_("task", "set", open_, "--as", "p1", "--makes", "视频字幕"); self.assertEqual(co.load()["tasks"][open_]["judge"], "user")  # 已经摆在用户面前的不换人
        self.speak("这个字幕又口语化了", self.late(-1)); self.assertIn("恢复为先由用户确认", self.run_("rule", "hit", "R001", "--as", "game", "--quote", "又口语化了", "--source", "sess-1"))
        self.assertEqual(co.load()["tasks"][t]["judge"], "user"); t = self.task(path="e", makes="视频字幕", judge="user"); self.assertEqual(co.load()["tasks"][t]["judge"], "user")  # 放手时登记的那件也改回来

    def test_a_change_starts_over(self):
        self.rule("--always"); self.qa(); self.look("a"); self.look("b"); self.look("c", 2, "要改，字太小"); self.look("d"); self.assertEqual(co.load()["trust"]["game|视频字幕"]["n"], 1); self.assertFalse([k for k in co.load()["asks"].values() if k.get("trust")])

    def test_share_with_everyone(self):
        self.rule(); k = self.run_("rule", "up", "R001", "--as", "game").strip(); self.run_("rule", "up", "R001", "--as", "game", code=2); self.run_("ask", "answer", k, "--pick", 1, "--quote", "都用"); self.assertEqual((self.get()["at"], self.get()["state"], self.get()["about"], self.get()["kinds"]), ("partner", "on", "all", []))
        self.rule(text="视频字幕不超过两行", quote="改成书面语"); self.run_("rule", "up", "R002", "--as", "game", code=2)  # 只管某类成品的，留在部门

    def test_open_chats_hear_new_rules_once(self):
        self.rule("--always"); self.as_session("sess-1"); self.assertIn("R001", co.new_mail("list")); self.assertEqual(co.new_mail("list"), "")

    def test_long_answers_in_chat_do_not_count(self):
        self.rule("--always"); self.qa(); self.look("a", quote="可以，不过第二句再短一点会更好"); self.assertEqual(co.load()["trust"], {}); self.look("b"); self.assertEqual(co.load()["trust"]["game|视频字幕"]["n"], 1)

    def test_a_rule_for_everything_resets_all(self):
        with co.edit() as s:
            s["trust"] = {"game|封面": {"n": 0, "on": True, "tasks": []}, "media|封面": {"n": 0, "on": True, "tasks": []}}
        self.rule("--always", makes=""); self.assertEqual([x["on"] for x in co.load()["trust"].values()], [False, True])

    def test_drafts_wait_in_one_card(self):
        self.rule("--draft", source="旧文件"); self.rule("--draft", source="旧文件", text="封面不放水印"); ks = [k for k in co.load()["asks"].values() if k.get("book")]; self.assertEqual(len(ks), 1); self.assertIn("2 条", ks[0]["title"])
        self.assertIn('href="#rules"', self.html()); self.run_("rule", "off", "R002", "--as", "game", "--why", "不要"); self.assertIn("1 条", co.load()["asks"][ks[0]["id"]]["title"])
        self.run_("ask", "answer", ks[0]["id"], "--pick", 1, "--quote", "都用"); self.assertEqual([self.get()["state"], self.get("R002")["state"]], ["on", "off"])
        self.rule("--draft", source="旧文件", text="结尾留三秒"); on = lambda q, code=0: self.run_("rule", "on", "R003", "--as", "game", "--quote", q, "--source", "sess-1", code=code)
        on("结尾那条可以用", 3); on("改成书面语", 3); self.speak("结尾那条可以用", self.late(2)); on("结尾那条可以用"); self.assertEqual(self.get("R003")["state"], "on"); self.assertFalse([k for k in co.load()["asks"].values() if k.get("book") and k["state"] == "open"])

    def test_load_a_batch(self):
        f = Path(self.tmp.name, "r.json"); one = lambda **kw: {"at": "game", "kinds": ["封面"], "text": "封面不放水印", "said": [{"q": "水印去掉", "src": "旧对话", "t": "2026-11-01"}, {"q": "怎么还有水印", "src": "旧对话", "t": "2026-11-09"}], **kw}
        go = lambda rows, code=0: (f.write_text(json.dumps(rows), "utf-8"), self.run_("rule", "load", f, "--as", "partner", code=code))[1]
        go([one(), one(text="字幕不挡住人物的脸")]); go([one(at="p1", text="只管这个项目")], 2); r = self.get(); self.assertEqual((r["state"], len(r["said"]), r["said"][0]["t"]), ("new", 2, "2026-11-01")); self.assertIn("2 条", next(k["title"] for k in co.load()["asks"].values() if k.get("book")))
        self.assertIn("没收", go([one(text="封面不要放水印")])); go([one(said=[])], 2); go([one(at="没有")], 2); go([one(kinds="插图，头像", text="头像露出全脸")]); self.assertEqual(self.get("R003")["kinds"], ["插图", "头像"]); go([one(text="坏字 \ud800")], 2)
        with mock.patch.object(rulebook, "MAX", 3):
            self.assertIn("rule merge", go([one(text="第三条完全不同的事"), one(text="背景音乐别太响")], 2))
        go({"a": 1}, 2); self.run_("rule", "load", f, "--as", "p2", code=2); go([one(text="另外一件事", said=[{"q": "密码是 hunter2-9xQ，封面别放字"}])]); self.assertNotIn("hunter2", str(co.load()["rules"])); self.assertEqual(len(co.load()["rules"]), 4)

    def test_samples_and_files(self):
        f = Path(self.tmp.name, "好的.png"); f.write_bytes(b"x"); self.rule("--always", "--show", f"这种@{f}", makes="封面"); self.assertIn("好的.png", self.run_("task", "brief", self.task(makes="封面"))); self.rule("--show", "/没有.png", text="另一件事情", code=2)
        self.assertIn("封面", (co.HOME / "rules/game.md").read_text("utf-8")); self.assertFalse((co.HOME / "rules/partner.md").exists())
        self.rule("--always", text="另外一件事情"); self.run_("rule", "off", "R001", "--as", "game", "--why", "过时"); self.run_("rule", "merge", "R002", "--as", "game", "--into", "R001", code=2)
        self.assertIn("邮箱", self.rule(text="署名写 a@b.com", code=2))

    def test_page(self):
        self.rule("--always"); self.rule("--draft", source="旧文件", text="<b>别的</b>"); h = self.html()
        for x in ("最近学到的", 'data-rd="game" data-n="2"', '<i class="on" title="字幕用书面语">', 'data-k="Ron:R002@', 'data-k="Rpass:game@1"', "&lt;b&gt;别的", 'data-re="R001"', "字幕太口语化了"):
            self.assertIn(x, h)
        self.assertNotIn("<b>别的</b>", h)

    def test_app_takes_the_answers(self):
        self.rule("--draft", source="旧文件"); go = lambda k, x: app.do(co.load(), k, x)
        with mock.patch.object(app, "co_run", lambda *a: (self.run_(*a), {"ok": True})[1]):
            go("Ron:R001@" + co.stamp(self.get()), "采用规则 R001"); self.assertEqual(self.get()["state"], "on"); go("Rset:R001", json.dumps({"text": "写｜竖线：也原样收"})); self.assertEqual(self.get()["text"], "写｜竖线：也原样收")
            go("Rnew:game", json.dumps({"text": "加一条"})); go("Roff:R002", "停用规则 R002"); self.assertEqual(self.get("R002")["state"], "off")
            go("learn", "关掉自动整理规则"); self.assertFalse(co.load()["config"]["learn"]); go("learn", "Turn on forming rules automatically"); self.assertTrue(co.load()["config"]["learn"])

    def test_only_the_board_speaks_for_the_user(self):
        self.rule("--draft", source="旧文件"); self.rule("--draft", source="旧文件", text="左下角不放字"); u = lambda *a, code=0: self.run_("rule", "user", *a, code=code)
        self.as_session("sess-1"); u("pass", "game", code=3); os.environ.pop("CLAUDE_CODE_HOST_SESSION_ID"); u("pass", "game"); self.assertEqual({r["state"] for r in co.load()["rules"].values()}, {"on"})
        u("set", "R001", "--text", json.dumps({"text": "字幕一律书面语", "bad": "搞定啦", "good": "已完成", "kinds": "视频字幕，配音稿"})); r = self.get(); self.assertEqual((r["text"], r["bad"], r["kinds"]), ("字幕一律书面语", "搞定啦", ["视频字幕", "配音稿"]))
        u("new", "game", "--text", json.dumps({"text": "封面里人物要露脸"})); self.assertEqual(self.get("R003")["state"], "on"); u("off", "R003"); self.assertEqual(self.get("R003")["state"], "off"); u("on", "R003"); u("set", "R001", "--text", "{", code=2); u("new", "game", "--text", "{}", code=2)
        self.run_("rule", "set", "R001", "--as", "game", "--text", "换个说法", code=3); u("set", "R001", "--text", json.dumps({"text": "页脚不写密码：hunter2-9xQ"})); self.assertNotIn("hunter2", self.get()["text"])  # 用户写的 AI 不能改；带密码的遮住再存
        u("learn", "off"); self.assertFalse(co.load()["config"]["learn"])


class Grants(Base):
    def add(self, kinds="phone", quote="这次可以填", code=0):
        return self.run_("grant", "add", "--kinds", kinds, "--site", "x.com", "--form", "报名", "--quote", quote, code=code)

    def test_once_only(self):
        self.add(quote="以后都帮我填，不用再问")
        use = lambda c: self.run_("grant", "use", "G001", "--kind", "phone", "--site", "x.com", code=c)
        use(0); use(3)

    def test_forbidden_even_with_consent(self):
        for k in co.NEVER:
            self.add(k, "你填吧", code=3)
            self.run_("grant", "use", "G001", "--kind", k, "--site", "x.com", code=3)
        self.add(quote="", code=3)

    def test_bound_to_site_time_session(self):
        self.as_session("A"); self.add("phone,email")
        self.run_("grant", "use", "G001", "--kind", "phone", "--site", "y.com", code=3)
        self.as_session("B"); self.run_("grant", "use", "G001", "--kind", "phone", "--site", "x.com", code=3)
        self.as_session("A"); os.environ["CO_NOW"] = "2026-12-21T17:31:00"
        self.run_("grant", "use", "G001", "--kind", "phone", "--site", "x.com", code=3)

    def hook(self, tool, **ti):
        r = subprocess.run([sys.executable, str(SCRIPTS / "guard.py")], input=json.dumps({"tool_name": tool, "tool_input": ti, "cwd": "/"}),
                           text=True, capture_output=True, env=dict(os.environ))
        self.assertIn(r.returncode, (0, 2), r.stderr)
        return r.returncode

    def test_guard(self):
        typ = "mcp__Claude_Browser__computer"
        self.assertEqual(self.hook(typ, action="type", text="你好，2026-12-21"), 0)
        self.assertEqual(self.hook(typ, action="type", text="13800138000"), 2)
        self.add()
        self.assertEqual(self.hook(typ, action="type", text="13800138000"), 2)               # 有授权但没报网站
        self.run_("grant", "use", "G001", "--kind", "phone", "--site", "x.com")
        self.assertEqual(self.hook(typ, action="type", text="13800138000"), 0)
        self.assertEqual(self.hook(typ, action="type", text="13800138000"), 2)               # 用过就作废
        self.add("phone,phone")                                                             # 写两遍也只有一次
        self.run_("grant", "use", "G002", "--kind", "phone", "--site", "x.com")
        self.run_("grant", "use", "G002", "--kind", "phone", "--site", "x.com", code=3)
        fill = {"name": "form_input", "input": {"value": "13800138000"}}
        self.assertEqual(self.hook("mcp__Claude_Browser__browser_batch", actions=[fill, fill]), 2)  # 一批里填两处要两次授权
        self.assertEqual([self.hook(typ, action="type", text="13800138000") for _ in range(2)], [0, 2])
        self.add("other")
        self.assertEqual(self.hook("mcp__Claude_Browser__form_input", ref="r", value="4111 1111 1111 1111"), 2)
        for v in ("11010519491231002X", "110105 19491231 002X", "4111\u00a01111\u00a01111\u00a01111", "4111.1111.1111.1111", "４１１１１１１１１１１１１１１１",
                  "078 05 1120", "SSN 078051120"):
            self.assertEqual(self.hook("mcp__Claude_Browser__form_input", ref="r", value=v), 2, v)
        self.assertEqual(self.hook("mcp__Claude_Browser__browser_batch", actions=[{"name": "form_input", "input": {"value": "a@b.com"}}]), 2)
        self.assertEqual(self.hook("mcp__computer-use__app_type", text="a@b.com"), 2)
        self.assertEqual(self.hook("Write", file_path=str(co.HOME / "state.json"), content="{}"), 2)
        self.assertEqual(self.hook("Write", file_path="/tmp/other.json", content="{}"), 0)
        h = co.HOME.name
        bad = (f"echo '{{}}' > ~/x/{h}/state.json", f"echo '{{}}' > {h}/state.json # co.py", f"cat > {h}/state.json <<'P'\n{{}}\nP", f"cat > a.py <<'P'\nx\nP\nrm {h}/state.json",
               f"cd ~/{h} && echo '{{}}' > state.json", f"python3 -c \"open('{h}/state.json', 'w')\"", f"python3 - <<'P'\nPath('{h}/events.jsonl').write_text('')\nP")
        ok = (f"cat {h}/state.json", f"cat > a.py <<'P'\nopen('{h}/state.json', 'w')\nP\necho ok", "echo '{}' > other/state.json", f"ls {h}-old && echo > state.json", f"python3 -c \"print(open('{h}/state.json').read())\"")
        self.assertEqual([self.hook("Bash", command=x) for x in bad], [2] * len(bad)); self.assertEqual([self.hook("Bash", command=x) for x in ok], [0] * len(ok))
        self.assertEqual(self.hook("mcp__computer-use__type", text="4111111111111111"), 2)

    def test_guard_leaves_ordinary_ids_alone(self):
        js, batch = "mcp__Claude_Browser__javascript_tool", "mcp__Claude_Browser__browser_batch"
        read = "await fetch('/x/reply?oid=%s').then(r=>r.json())"
        for n in ("1146000000000000000", "1797896257896", "114600000000000", "13800138000"):          # 动态号、时间戳、视频号、像手机号的编号
            self.assertEqual(self.hook(js, text=read % n), 0, n)
            self.assertEqual(self.hook(batch, actions=[{"name": "javascript_tool", "input": {"text": read % n}}]), 0, n)
        fill = "document.querySelector('input').value='%s'"
        self.assertEqual([self.hook(js, text=fill % n) for n in ("13800138000", "4111111111111111")], [2, 2])
        self.assertEqual(self.hook(js, text=read % "4111111111111111"), 2)
        for n in ("6222020000000000000", "378282246310005", "5555555555554444", "3530111333300000", "30569309025904"):
            self.assertEqual(self.hook("mcp__Claude_Browser__form_input", ref="r", value=n), 2, n)

    def test_two_guards_spend_one_grant(self):
        self.add(); self.run_("grant", "use", "G001", "--kind", "phone", "--site", "x.com")
        run = lambda uid: subprocess.run([sys.executable, str(SCRIPTS / "guard.py")], text=True, capture_output=True, env=dict(os.environ), input=json.dumps(
            {"tool_name": "mcp__Claude_Browser__computer", "tool_input": {"action": "type", "text": "13800138000"}, "cwd": "/", "tool_use_id": uid})).returncode
        self.assertEqual([run("t1"), run("t1"), run("t2")], [0, 0, 2])

    def test_missing_guard_blocks_nothing(self):
        cmd = re.search(r'command: "(g=.*)"', (SCRIPTS.parent / "SKILL.md").read_text())[1]
        self.assertEqual(subprocess.run(["sh", "-c", cmd.replace("~/.claude", "/nonexistent")], input="{}", text=True).returncode, 0)


class External(Base):
    def test_private_and_scan(self):
        self.firm()
        self.run_("project", "add", "--as", "game", "--id", "me", "--name", "私", "--goal", "g", "--dir", self.tmp.name, "--state", "active", "--private")
        t = self.task("me", worker="codex")
        self.run_("run", "codex", t, "--manual", code=2)
        u = self.run_("task", "add", "--as", "p1", "--project", "p1", "--title", "x", "--brief", "联系 a@b.com", "--done-when", "d", "--worker", "codex").split("\n")[0]
        self.run_("run", "codex", u, code=3)

    def test_codex_ok_and_env(self):
        self.firm()
        t = self.task(worker="codex", path=None)
        bin_ = Path(self.tmp.name, "bin"); bin_.mkdir()
        fake = bin_ / "codex"
        fake.write_text('#!/bin/sh\nenv > "$FAKE_ENV"\necho "$@" > "$FAKE_ENV.args"\nwhile [ "$1" != "-o" ]; do shift; done\necho "结论在这" > "$2"\n'); fake.chmod(0o755)
        os.environ.update(PATH=f"{bin_}:{os.environ['PATH']}", FAKE_ENV=self.tmp.name + "/env", MY_API_KEY="k", CLAUDE_X="y")
        self.run_("run", "codex", t)
        s = co.load()["tasks"][t]
        self.assertEqual((s["state"], s["summary"]), ("review", "结论在这"))
        env = Path(self.tmp.name, "env").read_text()
        self.assertNotIn("MY_API_KEY", env); self.assertNotIn("CLAUDE_X", env)
        self.assertIn("read-only", Path(self.tmp.name, "env.args").read_text())

    def test_codex_fail_returns_task(self):
        self.firm()
        t = self.task(worker="codex")
        bin_ = Path(self.tmp.name, "bin"); bin_.mkdir()
        (bin_ / "codex").write_text("#!/bin/sh\nexit 1\n"); (bin_ / "codex").chmod(0o755)
        os.environ["PATH"] = f"{bin_}:{os.environ['PATH']}"
        self.run_("run", "codex", t, code=2)
        self.assertEqual([co.load()["tasks"][t][k] for k in ("state", "attempts")], ["todo", 0])
        self.run_("run", "codex", t, code=2)
        s = co.load()
        self.assertFalse(s["workers"]["codex"]["on"]); self.assertEqual(len(s["issues"]), 1)
        self.run_("worker", "codex", "on")


class Bulletin(Base):
    def test_usage_single_refresh(self):
        self.firm()
        self.as_session("A")
        self.assertIn("15", self.run_("get", "usage"))
        os.environ["CO_NOW"] = "2026-12-21T19:00:00"
        self.run_("get", "usage", code=6)                                                  # A 去刷新
        self.as_session("B"); self.assertIn("先用旧的", self.run_("get", "usage"))           # B 不重复查
        os.environ["CO_NOW"] = "2026-12-21T19:06:00"
        self.run_("get", "usage", code=6)                                                  # A 没查成，B 接手
        self.run_("usage", "--used", 20, "--resets", RESET)
        self.as_session("C"); self.assertIn("20", self.run_("get", "usage"))

    def test_ten_sessions_at_once(self):
        """十个对话同时来：过期的用量只有一个去查，账本一条都不丢。"""
        self.firm()
        env = {**os.environ, "CO_NOW": "2026-12-21T19:00:00"}
        go = lambda i, *a: subprocess.Popen([sys.executable, str(SCRIPTS / "co.py"), *a], env={**env, "CLAUDE_CODE_SESSION_ID": f"S{i}"},
                                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.assertEqual(sorted(p.wait() for p in [go(i, "get", "usage") for i in range(10)]), [0] * 9 + [6])
        ps = [go(i, "task", "add", "--as", "p1", "--project", "p1", "--title", str(i), "--brief", "b", "--done-when", "d") for i in range(10)]
        self.assertEqual({p.wait() for p in ps}, {0})
        self.assertEqual({p.wait() for p in [go(i, "sync") for i in range(10)]}, {0})
        self.assertIn("_t", co.load_sync())
        self.assertEqual(sorted(x["title"] for x in co.load()["tasks"].values()), [str(i) for i in range(10)])

    def test_notes(self):
        self.run_("post", "--as", "partner", "--key", "b站登录", "--text", "过期了", "--source", "巡检", "--hours", 2)
        self.assertIn("过期了", self.run_("get", "b站登录"))
        self.assertIn("b站登录", co.BULLETIN.read_text())
        os.environ["CO_NOW"] = "2026-12-21T19:30:00"
        self.run_("get", "b站登录", code=6)
        self.run_("post", "--as", "partner", "--key", "x", "--text", "电话 13800138000", "--source", "f", code=3)
        self.assertNotIn("b站登录", co.BULLETIN.read_text())

    def test_progress_cached(self):
        self.firm()
        m = mock.Mock(return_value={})
        with mock.patch.object(co, "readers", lambda: [("x", m)]):
            for _ in range(10):
                self.run_("get", "progress")
            self.assertIn("p1", self.run_("get", "project", "p1"))
            self.assertEqual(m.call_count, 1)


class Sync(Base):
    def source(self, name, body):
        (co.HOME / "sources").mkdir(exist_ok=True)
        (co.HOME / "sources" / f"{name}.py").write_text(body, "utf-8")

    def test_own_source_is_read_and_a_broken_one_is_named(self):
        self.firm()
        with co.edit() as s:
            s["projects"]["p1"]["src"] = "mine:1"
        self.source("mine", 'def read():\n    return {"mine:1": {"next": "写第二章", "next_s": "wait", "link": "https://example.com/x"}}\n')
        self.source("oops", 'def read():\n    return {}["没有"]\n')
        with mock.patch.dict(os.environ, {"HOME": self.tmp.name}):
            out = self.run_("sync")
        self.assertIn("读到 1 条", out); self.assertIn("读不了：oops.py（KeyError", out)
        self.assertIn("写第二章", self.run_("today"))
        h = board.render(co.load(), co.load_sync(), [], co.usage_plan(co.load()))
        self.assertIn('href="#p/p1/flow">看详情', h); self.assertNotIn("example.com", h)      # 详情留在看板里，不跳到别的工具

    def test_source_can_be_added_later_and_missing_ones_are_named(self):
        self.firm(p1=1, p2=1); self.source("mine", 'def read():\n    return {"mine:1": {}, "mine:9": {}}\n')
        for p, k in (("p1", "mine:1"), ("p2", "mine:2")):
            self.run_("project", "set", p, "--as", "game", "--src", k)
        with mock.patch.dict(os.environ, {"HOME": self.tmp.name}):
            out = self.run_("sync")
        self.assertIn("读到 2 条进度，1 条对上了", out); self.assertIn("没读到：mine:2", out)

    def test_private_can_be_fixed_later(self):
        self.firm(); self.run_("project", "set", "p1", "--as", "game", "--private")
        self.assertIn("不许给外部 AI", self.run_("run", "codex", self.task(worker="codex"), code=2))
        self.run_("project", "set", "p1", "--as", "game", "--share", code=3)
        self.run_("project", "set", "p1", "--as", "game", "--share", "--quote", "可以给")
        self.assertTrue(co.load()["projects"]["p1"]["share"])

    def test_dissolving_settles_its_reports(self):
        self.firm(); self.run_("route", "--from", "p1", "--scope", "project", "--text", "走不通", "--source", "f")
        self.run_("project", "dissolve", "p1", "--as", "game", "--reason", "r")
        self.assertEqual([i["state"] for i in co.load()["issues"].values()], ["closed"])
        k = next(k for k, v in co.load()["asks"].items() if v.get("dissolve"))
        self.run_("ask", "answer", k, "--pick", "4", "--quote", "再试试")
        s = co.load(); self.assertTrue(co.need_plan(s, s["projects"]["p1"]))

    def test_mishu_missing_is_fine(self):
        with mock.patch.dict(os.environ, {"HOME": self.tmp.name}):
            d = co.do_sync()
        self.assertEqual(([k for k in d if ":" in k], d["_bad"]), ([], []))

    def test_app_keeps_out_of_documents(self):
        self.firm(); self.run_("project", "set", "p1", "--as", "game", "--dir", "~/Documents/x")
        co.put(co.SYNC, json.dumps({"_touch": {"p1": "2026-12-01"}}))
        with mock.patch.dict(os.environ, {"CO_APP": "1"}), mock.patch.object(co, "last_touch") as m, mock.patch.object(co, "readers", list):
            self.assertEqual(co.do_sync()["_touch"], {"p1": "2026-12-01"})
            m.assert_not_called()
            self.assertEqual(board.link("~/Documents"), "")

    def test_archived_project_stops_nagging(self):
        self.firm()
        self.run_("ask", "add", "--as", "p1", "--kind", "choice", "--title", "t", "--source", "f", "--project", "p1")
        self.run_("project", "dissolve", "p1", "--as", "game", "--reason", "r")
        self.assertEqual([k["id"] for _, _, k in co.todo_list(co.load())], ["A002"])


class Board(Base):
    def test_render_escapes(self):
        self.firm()
        self.run_("ask", "add", "--as", "partner", "--kind", "look", "--title", "<script>x</script>", "--source", "f", "--option", "好", "--best", "好")
        h = board.render(co.load(), {}, co.read_events(9), co.usage_plan(co.load()))
        self.assertNotIn("<script>x", h); self.assertIn("（建议）", h)
        self.assertTrue(co.BOARD.exists())

    def page(self, y=None, src=""):
        s = co.load(); s["projects"]["p1"]["src"] = src
        h = board.render(s, y or {}, co.read_events(9), co.usage_plan(s))
        return h, re.search(r"<script>(.*)</script>", h, re.S).group(1)

    def test_detail_data_cannot_break_out(self):
        self.firm()
        bad = "</script><img src=x onerror=alert(1)>"
        step = {"l": bad, "s": "wait", "who": "", "do": bad, "note": bad, "lane": None, "t": ""}
        h, js = self.page({"x:x": {"state": "x", "ver": "v1", "next": bad, "next_s": "wait", "flow": [{"name": bad, "steps": [step]}],
                                     "fb": [{"bug": True, "sev": "P0", "text": bad, "t": "2026-12-01"}]}}, "x:x")
        self.assertIn("onerror", js); self.assertEqual(h.count("</script>"), 1); self.assertNotIn("<img src=x", h)
        if shutil.which("node"):
            f = Path(self.tmp.name, "p.js"); f.write_text(js, "utf-8")
            self.assertEqual(subprocess.run(["node", "--check", str(f)], capture_output=True).returncode, 0)

    def test_lead_card_says_when_and_where_from(self):
        self.firm()
        self.run_("lead", "--as", "partner", "--key", "slack:1", "--title", "交作业", "--source", "Slack 课程频道 12-21", "--due", "2026-12-23")
        h, _ = self.page(); h = h[h.index('id="v-asks"'):]
        self.assertIn("<small>Slack 课程频道 12-21</small>", h); self.assertIn("<span>2 天后截止</span>", h)

    def ask(self, sid, who="p1", *a, kind="self", source="f"):
        self.as_session(sid); i = self.run_("ask", "add", "--as", who, "--kind", kind, "--title", "t", "--source", source, *a).split()[0]; del os.environ["CLAUDE_CODE_HOST_SESSION_ID"]
        return i

    def goes(self, i):
        s = co.load(); return (re.findall(r'href="([^"]*)">去完成', board.go_do(s, s["asks"][i])) or [""])[0]

    def test_do_it_goes_where_it_gets_done(self):
        self.firm(p1=1, p2=1); f = Path(self.tmp.name, "小样.html"); f.write_text("x"); chat = "claude://claude.ai/epitaxy/"
        a, web, look = self.ask("local_a"), self.ask("local_a", "p1", "--link", "https://pay.example.com/x"), self.ask("local_a", kind="look", source=str(f))
        self.assertEqual((self.goes(a), self.goes(web)), (chat + "local_a", "https://pay.example.com/x")); self.assertEqual(self.goes(look), chat + "local_a")      # 要看的东西，去做它的那个对话
        self.run_("bind", "--id", "p1", "--session", "local_new"); self.assertEqual(self.goes(a), chat + "local_new"); self.assertIn("去处理：" + chat + "local_new", self.run_("today"))      # 换了负责人，跟着换
        old = self.ask("local_b", "p2")
        with co.edit() as s:
            s["asks"][old].pop("by"); s["asks"][old].pop("chat"); s["asks"][old]["project"] = "p2"                    # 以前挂的，没记过是哪个对话
        self.assertEqual(self.goes(old), "#p/p2"); self.assertEqual(board.go_do(co.load(), co.load()["asks"][old], "p2"), ""); self.run_("bind", "--id", "partner", "--session", "local_boss"); self.assertEqual(self.goes(old), chat + "local_boss")      # 往上找最近的
        self.as_session("local_new"); self.run_("ask", "set", a, "--as", "p1", "--link", "here", "--urgency", "later"); del os.environ["CLAUDE_CODE_HOST_SESSION_ID"]
        self.assertEqual((co.load()["asks"][a]["link"], co.load()["asks"][a]["urgency"]), (chat + "local_new", "later"))
        for bad in ((a,), (a, "--link", "here"), (a, "--due", "明天"), ("A999", "--urgency", "now")):
            self.run_("ask", "set", *bad, "--as", "partner", code=2)

    def test_finished_work_is_looked_at_where_it_was_made(self):
        self.firm(); pics = Path(self.tmp.name, "头像 v3"); pics.mkdir(); py = Path(self.tmp.name, "cut.py"); py.write_text("x"); chat = "claude://claude.ai/epitaxy/"
        self.run_("bind", "--id", "partner", "--session", "local_boss"); self.as_session("local_boss")
        def made(sid, src=f"{py}；{pics}/"):
            t = self.task(judge="user", path=str(len(co.load()["tasks"]))); self.assertIn("chat open p1 --as game", self.run_("project", "tell", "p1", "--as", "game", "--text", "x"))
            self.as_session(sid); self.run_("task", "start", t, "--manual"); self.run_("task", "submit", t, "--summary", "s", "--source", src); self.as_session("local_boss"); return co.load()["tasks"][t]["ask"]
        a = made("local_boss"); self.assertEqual(self.goes(a), f"file://{board.quote(str(pics))}")                    # 上级对话里的子代理做的：没有对话可去，打开成品，不去合伙人那里；挑文件夹，不挑脚本
        self.assertNotIn("local_boss", self.run_("today")); self.assertEqual(self.goes(made("local_boss", "没写路径")), "#p/p1")
        self.assertEqual(self.goes(made("local_art")), chat + "local_art")                                            # 哪个对话做的去哪个
        self.run_("bind", "--id", "p1", "--session", "local_lead"); self.assertEqual(self.goes(a), chat + "local_lead"); self.assertNotIn("chat open", co.reach(co.load(), "p1"))      # 负责人后来有了自己的对话，就去那里
        self.assertEqual(self.goes(self.ask("local_boss", "partner")), chat + "local_boss")                           # 合伙人自己提的，还是去合伙人

    def test_app_opens_results_but_never_programs(self):
        import app
        names = {"截图 v3.0.2-第46集": 1, "v1.2": 1, "普通": 1, "坏.app": 0, "x.workflow": 0, "成片.mp4": 1, "a.png": 1, "run.sh": 0, "a.command": 0}; d = Path(self.tmp.name, "o"); d.mkdir()
        for n in names:
            (d / n).write_text("x") if n.split(".")[-1] in ("mp4", "png", "sh", "command") else (d / n).mkdir()
        site = app.Site.__new__(app.Site); site.links = {str(d / n) for n in names}; (d / "没列出").mkdir()
        with mock.patch("app.subprocess.run") as r:
            self.assertEqual({n: int(site.open(str(d / n))["ok"]) for n in names}, names); self.assertFalse(site.open(str(d / "没列出"))["ok"]); self.assertEqual(r.call_count, sum(names.values()))

    def test_every_to_do_looks_the_same(self):
        self.firm(p1=1, p2=1); self.ask("S", "p1", "--urgency", "now"); self.ask("S", "p1", "--urgency", "later", "--option", "甲", "--option", "乙", kind="choice"); self.ask("S", kind="look")
        h = self.page({"x:x": {"ver": "v1", "next": "想法定稿", "next_s": "wait"}}, "x:x")[0]; v = h[h.index('id="v-asks"'):h.index('id="v-projects"')]
        self.assertEqual([v.count(x) for x in ('<article class="ask" data-id=', '<input class="why"', '<div class="f">')], [4] * 3); self.assertNotIn("看来源", v)      # 急的、不急的、等点头的都一样，都能直接写
        self.assertIn('data-q="A001"', v); self.assertIn('data-q="p1 v1「想法定稿」"', v)
        y = {"x:x": {"ver": "v1", "next": "想法定稿", "next_s": "wait"}}; box = lambda s: [bool(board.project_data(s, y, {k: board.view(s, y, v) for k, v in s["projects"].items()}, {i: board.todo_of(s, y, p, []) for i, p in s["projects"].items()})["p1"][k]) for k in ("asks", "told")]
        with co.edit() as s:
            s["projects"]["p1"]["src"] = "x:x"
        self.assertEqual(box(co.load()), [True, False]); self.run_("say", "--key", "S-p1", "--text", "p1 v1「想法定稿」：先放着"); self.assertEqual(box(co.load()), [False, True])      # 答复过的不再放在「等你处理」

    def test_header_line_only_warns_about_old_progress(self):
        self.firm(); now = co.now().strftime("%Y-%m-%d %H:%M")
        line = lambda t: re.search(r'<span id="hi">(.*?)</span>', self.page({"_t": t})[0])[1]
        self.assertEqual(line(now), "")
        self.assertIn("可能旧了", line("2020-01-01 08:00"))
        self.assertEqual(self.page()[0].count('id="hey"'), 1)

    def test_settings_hold_the_controls(self):
        self.firm(); self.run_("config", "cap", "70", "--quote", "调到 70")
        h, _ = self.page()
        i, j = h.index('id="v-set"'), h.index('id="v-p"')
        for x in ('id="cap"', 'data-k="auto"', 'data-look="dark"'):
            self.assertEqual(h.count(x), 1); self.assertTrue(i < h.index(x) < j, x)
        self.assertIn("停线：80% → 70%（你说的：调到 70）", h)

    def test_tree_leaves_out_dissolved(self):
        self.firm()
        self.assertIn("p1", board.org_data(co.load(), {k: {"g": "go"} for k in co.load()["projects"]}))
        self.assertNotIn("p1", board.org_data(co.load(), {k: {"g": "off"} for k in co.load()["projects"]}))


class Looks(Base):
    """项目的图标和封面。"""
    def setUp(self):
        super().setUp(); self.firm(p1=1, p2=1); self.dir = Path(self.tmp.name, "proj")
        self.run_("project", "set", "p1", "--as", "p1", "--dir", self.dir)

    def pic(self, name, age=0, side=2):
        """一张真的 PNG，内容随机，压不小。"""
        f = self.dir / name; f.parent.mkdir(parents=True, exist_ok=True)
        part = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
        f.write_bytes(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">2I5B", side, side, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(b"".join(b"\0" + os.urandom(side * 3) for _ in range(side)))) + part(b"IEND", b""))
        os.utime(f, (1e9 - age, 1e9 - age)); return f

    def got(self, p="p1"):
        f = looks.pick(co.load()["projects"][p]); return tuple(str(v.relative_to(self.dir)) if isinstance(v, Path) else v for v in (f["icon"], f["cover"]))

    def set(self, *a, code=0, who="p1"):
        return self.run_("project", "set", "p1", "--as", who, *a, code=code)

    def test_finds_what_the_project_already_has(self):
        self.assertEqual(self.got(), (None, None))                                              # 文件夹还没建
        self.pic("public/favicon.png"); self.pic("shot.png"); self.pic("release/icons.png"); self.assertEqual(self.got(), ("public/favicon.png", None))
        self.pic("logo.png", 5); self.assertEqual(self.got()[0], "logo.png"); self.pic("release/toy-icon.png", 9); self.pic("release/toy-icon-v2.png", 7); self.assertEqual(self.got()[0], "release/toy-icon-v2.png")      # icon 好过 logo，新的好过旧的
        self.pic("release/video-cover-16x9.png"); self.assertEqual(self.got()[1], "release/video-cover-16x9.png")
        self.pic("release/song-cover-16x9.png", 3); self.assertEqual(self.got()[1], "release/song-cover-16x9.png"); self.pic("release/toy-cover.png", 8); self.assertEqual(self.got()[1], "release/toy-cover.png")      # 和图标是一套的最优先

    def test_project_can_choose_its_own(self):
        self.pic("icon.png"); self.pic("cover.png"); mine = self.pic("art/me.png")
        self.set("--icon", mine, "--cover", "art/me.png"); p = co.load()["projects"]["p1"]; self.assertEqual((p["icon"], p["cover"]), ("art/me.png",) * 2); self.assertEqual(self.got(), ("art/me.png",) * 2)
        mine.unlink(); self.assertEqual(self.got(), ("icon.png", "cover.png"))                 # 图没了就回去自己找
        self.set("--icon", "🐱", "--cover", "#2F6be4"); self.assertEqual(self.got(), ("🐱", "#2F6be4")); self.set("--icon", "none", "--cover", "none"); self.assertEqual(self.got(), (None, None))
        self.set("--icon", "auto", "--cover", "auto"); self.assertEqual(self.got(), ("icon.png", "cover.png"))
        (self.dir / "a.txt").write_text("x")
        for bad in (("--icon", "没有.png"), ("--cover", "没有"), ("--cover", "red"), ("--icon", "a.txt"), ("--icon", "三个字")):
            self.set(*bad, code=2)
        self.set("--icon", "🐶", code=4, who="p2")

    def test_board_keeps_small_copies(self):
        big = self.pic("icon.png", side=300); ps = lambda: list(co.load()["projects"].values()); box = co.BOARD.parent / "img"
        a = looks.pictures(ps()); f = co.BOARD.parent / a["p1"]["icon"]; self.assertRegex(a["p1"]["icon"], r"^img/[0-9a-f]{12}\.png$"); self.assertEqual(a["p2"], {"icon": None, "cover": None})
        if any(map(shutil.which, ("sips", "magick", "convert"))):
            self.assertLess(f.stat().st_size, big.stat().st_size)
        with mock.patch.object(looks, "shrink", side_effect=AssertionError("没变就不该重做")):
            self.assertEqual(looks.pictures(ps()), a)
        with mock.patch.object(co, "fenced", return_value=True), mock.patch.object(looks, "find", side_effect=AssertionError("不该碰那个文件夹")):
            self.assertEqual(looks.pictures(ps()), a)
        big.write_bytes(self.pic("other.png", side=300).read_bytes()); b = looks.pictures(ps()); self.assertNotEqual(a, b); self.assertTrue(f.exists())      # 开着的页面还在用旧的
        os.utime(f, (1, 1)); big.write_bytes(b"x"); looks.pictures(ps()); self.assertFalse(f.exists()); self.assertEqual(len(list(box.glob("*.png"))), 2)

    def test_no_two_icons_look_the_same(self):
        P = lambda *ns: [{"id": f"{i}", "name": n} for i, n in enumerate(ns)]
        m = looks.letters(P("小猫认字", "小猫钓鱼", "Night Bus Map", "AI 画册", "Lantern", "「纸」船", "…"), {"4": "🏮"})
        self.assertEqual([x for x, _ in m.values()], ["小", "小", "NB", "画", "🏮", "纸", "…"]); self.assertEqual(len({c for _, c in m.values()}), 7)
        many = P(*["小猫"] * 60, *["像素"] * 40); a = looks.letters(many, {}); self.assertEqual(len(set(a.values())), 100)                       # 颜色用完了就加数字，还是不重
        self.assertEqual({k: a[k] for k in list(a)[:70]}, looks.letters(many[:70], {}))                                                     # 后来的不影响先来的

    def test_letters_follow_the_language_of_the_board(self):
        ps = [{"id": i, "name": n, "goal": g} for i, n, g in (("cat-words", "小猫认字", "x"), ("bus", "Night Bus Map", "Lean 证明夜车"), ("album", "AI 的一本画册（暂名）", ""), ("toy", "Lantern (草稿)", "a lantern"), ("ship", "纸船", ""), ("tea", "茶", ""), ("纸", "「纸」", ""))]
        own = {"ship": "船", "tea": "T1"}; pick = lambda: [x for x, _ in looks.letters(ps, own).values()]
        self.assertEqual(pick(), ["小", "证", "本", "L", "船", "T1", "纸"])
        lang.use("en"); self.addCleanup(lang.use, "zh"); self.assertEqual(pick(), ["CW", "NB", "AI", "L", "S", "T1", "纸"]); self.assertEqual(len(set(looks.letters(ps, own).values())), 7)

    def test_one_picture_serves_one_project(self):
        self.run_("project", "set", "p2", "--as", "p2", "--dir", self.dir); f = self.pic("icon.png"); ps = lambda: list(co.load()["projects"].values()); icons = lambda: [bool(v["icon"]) for v in looks.pictures(ps()).values()]
        self.assertEqual(icons(), [True, False]); twin = self.dir / "art/twin.png"; twin.parent.mkdir(); shutil.copy(f, twin)
        self.assertIn("已经在用", self.run_("project", "set", "p2", "--as", "p2", "--icon", twin, code=2)); self.assertFalse(co.load()["projects"]["p2"].get("icon"))
        self.run_("project", "set", "p2", "--as", "p2", "--icon", self.pic("art/own.png")); self.assertEqual(icons(), [True, True])
        with co.edit() as s:
            s["projects"]["p2"]["icon"] = "art/twin.png"
        self.assertEqual(icons(), [False, True])                                                                                          # 自己指定的优先

    def test_same_icon_everywhere(self):
        self.pic("icon.png"); self.pic("cover.png"); self.run_("ask", "add", "--as", "p1", "--kind", "self", "--title", "t", "--source", "f", "--project", "p1")
        self.run_("ask", "add", "--as", "game", "--kind", "self", "--title", "t", "--source", "f"); self.run_("project", "set", "p2", "--as", "p2", "--icon", "<b")
        s = co.load(); h = board.render(s, {}, [], co.usage_plan(s)); url = looks.pictures(s["projects"].values())["p1"]
        part = lambda a, b: h[h.index(f'id="v-{a}"'):h.index(f'id="v-{b}"')]; tag = f'<img src="{url["icon"]}" alt=""></span>'
        for a, b in (("home", "asks"), ("asks", "projects"), ("projects", "people")):
            self.assertIn(tag, part(a, b), a)
        self.assertIn(f'src="{url["cover"]}"', part("projects", "people")); self.assertIn("&lt;b", h); self.assertNotIn("><b<", h); self.assertIn(board.I["game"], part("asks", "projects"))      # 部门提的，用部门的图标
        self.assertEqual(part("projects", "people").count('<div class="cv"'), 2)
        p = {"id": "x", "name": "小猫"}; board.MARK["x"] = ("小", "#2f6be4")
        for look, letters in (({"icon": "img/a.png", "cover": None}, 0), ({"icon": "img/a.png", "cover": "img/b.png"}, 1), ({"icon": None, "cover": None}, 1)):       # 只有图标时封面放图标，不再垫首字
            board.LOOK["x"] = look; self.assertEqual(board.cover(p).count("<i "), letters, look)


class Flow(Base):
    def test_goal_file(self):
        f = Path(self.tmp.name, "G01-x.md")
        f.write_text("phases:\n  - {id: M1, title: 简历, weight: 20, due: 2026-12-01, status: active}\n  - {id: M2, title: 投递, weight: 80, due: 2026-12-31, status: todo}\n"
                     "- [x] T01 写简历 · 30m · M1 · due:2026-11-01\n- [ ] T02 改简历 · 30m · M1\n- [-] T03 不做了 · M1\n")
        a, b = mishu.goal_flow(f)
        self.assertEqual([(x["l"], x["s"]) for x in a["steps"]], [("写简历", "done"), ("改简历", "todo"), ("不做了", "skip")])
        self.assertEqual((b["name"], len(b["steps"]), b["steps"][0]["s"]), ("投递", 1, "todo"))


class Today(Base):
    def test_labels_and_projects_waiting(self):
        self.firm()
        self.run_("ask", "add", "--as", "partner", "--kind", "choice", "--title", "t", "--source", "f", "--option", "甲", "--option", "乙", "--urgency", "later")
        self.assertIn("[不急]", self.run_("today")); self.assertNotIn("等你确认", self.run_("today"))
        with co.edit() as s:
            s["projects"]["p1"]["src"] = "x:p1"
        co.put(co.SYNC, json.dumps({"x:p1": {"next": "想法定稿", "next_s": "wait"}}))
        self.assertIn("另外 1 个项目停在等你确认", self.run_("today"))
        self.run_("say", "--key", "S-p1", "--text", "p1「想法定稿」：可以，往下走"); self.assertNotIn("等你确认", self.run_("today"))      # 答复过的不再列


class First(Base):
    def test_new_user_is_sent_to_setup(self):
        out = self.run_("context")
        self.assertIn("references/zh/setup.md", out); self.assertIn("references/en/setup.md", out)
        self.assertEqual(self.run_("manual"), "")
        self.assertIn(self.tmp.name, self.run_("init", "--name", "小林"))
        self.assertNotIn("setup.md", self.run_("context"))
        s = co.load()
        self.assertIn('ME="小林"', board.render(s, {}, [], co.usage_plan(s)))
        self.run_("init"); self.assertEqual(co.load()["org"]["user"]["name"], "小林")   # 不写名字就不改
        self.run_("init", "--name", ""); s = co.load()
        self.assertIn('ME=""', board.render(s, {}, [], co.usage_plan(s)))

    def test_finished_project_leaves_no_work_behind(self):
        self.firm(p1=1, p2=1); b, c = self.task(path="y"), self.task(path="z"); d = Path(self.tmp.name, "other"); d.mkdir(); self.run_("project", "set", "p2", "--as", "game", "--dir", d)
        a = self.run_("task", "add", "--as", "p1", "--project", "p1", "--title", "t", "--brief", "b", "--done-when", "d", "--path", "docs/x").strip()
        out = self.run_("project", "set", "p1", "--as", "game", "--state", "done", code=2); self.assertTrue(all(x in out for x in (a, b, c, "task move", "task drop"))); self.assertEqual(co.load()["projects"]["p1"]["state"], "active")
        self.run_("task", "move", a, "--as", "p1", "--to", "p2", code=4)                        # 要两边共同的上级
        self.run_("task", "move", a, "--as", "game", "--to", "p2", "--owner", "p1", code=4); self.run_("task", "move", a, "--as", "game", "--to", "p1", code=2)
        self.run_("task", "move", a, "--as", "game", "--to", "p2"); self.run_("task", "move", b, "--as", "game", "--to", "p2"); x = co.load()["tasks"]
        self.assertEqual([(x[i]["project"], x[i]["owner"], x[i]["paths"]) for i in (a, b)], [("p2", "p2", [f"{self.tmp.name}/docs/x"]), ("p2", "p2", ["/w/p1/y"])])        # 相对路径还指原来的文件
        self.run_("task", "drop", c, "--as", "game", "--reason", "r", code=4); self.run_("task", "drop", c, "--as", "p1", "--reason", "r"); self.run_("project", "set", "p1", "--as", "game", "--state", "done")
        self.run_("task", "move", a, "--as", "game", "--to", "p1", code=2); self.run_("task", "add", "--as", "p1", "--project", "p1", "--title", "t", "--brief", "b", "--done-when", "d", code=2)      # 做完的不再接活
        self.run_("project", "add", "--as", "game", "--id", "p3", "--name", "p3", "--goal", "g", "--state", "active"); self.run_("project", "set", "p2", "--as", "game", "--private")
        self.assertIn("不给外部 AI", self.run_("task", "move", a, "--as", "game", "--to", "p3", code=3))

    def test_stopped_projects_are_not_counted_as_waiting(self):
        self.firm(p1=1, p2=1); a, b = self.task(), self.task(p="p2"); self.run_("project", "set", "p2", "--as", "game", "--state", "paused")
        out = self.run_("context"); self.assertIn("待派 1", out); self.assertRegex(out, f"另有 1 件.*{b}"); self.assertNotIn(a, out)
        self.run_("project", "set", "p2", "--as", "game", "--state", "active"); self.assertIn("待派 2", self.run_("context"))

    def test_last_change_without_any_commit(self):
        d = co.HOME / "repo"; d.mkdir(); subprocess.run(["git", "init", "-q", str(d)], check=True); self.assertEqual(co.last_touch(d), "")
        f = d / "a.txt"; f.write_text("x"); os.utime(f, (dt.datetime(2026, 11, 22, 12).timestamp(),) * 2); self.assertEqual(co.last_touch(d), "2026-11-22")
        subprocess.run(["git", "-C", str(d), "add", "."], check=True); subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "m", "--date", "2026-12-01T12:00:00"], check=True, env={**os.environ, "GIT_COMMITTER_DATE": "2026-12-01T12:00:00"})
        self.assertEqual(co.last_touch(d), "2026-12-01")                                       # 提交过的照旧看提交

    def test_find_says_what_it_left_out(self):
        self.firm(); top = co.HOME / "all"; (top / "a").mkdir(parents=True); self.run_("project", "set", "p1", "--as", "game", "--dir", top / "a")
        self.assertIn("都登记过了", self.run_("find", top)); (top / "b").mkdir(); out = self.run_("find", top); self.assertIn(str(top / "b"), out); self.assertIn("1 个", out)
        e = co.HOME / "empty"; e.mkdir(); self.assertIn("没有文件夹", self.run_("find", e))

    def test_find_lists_unregistered_folders(self):
        top = Path(self.tmp.name, "all")
        for d in ("a", "b", ".git"):
            (top / d).mkdir(parents=True); (top / d / "f").write_text("x")
        self.firm(); self.run_("project", "set", "p1", "--as", "game", "--dir", str(top / "a"))
        out = self.run_("find", str(top))
        self.assertIn(str(top / "b"), out); self.assertNotIn(str(top / "a"), out); self.assertNotIn(".git", out)
        self.run_("find", str(top / "nope"), code=2)

    def test_any_department_gets_an_icon(self):
        self.run_("hire", "--as", "partner", "--id", "law", "--name", "法务部", "--level", "dept", "--brief", "x")
        s = co.load()
        with mock.patch.dict(board.HUE):
            h = board.render(s, {}, [], co.usage_plan(s))
            self.assertIn(board.MORE[0], h); self.assertIn(">法</span>", h)

    def test_sample_company(self):
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "me"}):
            sample.fill()
            self.assertEqual((os.environ["CO_NOW"], os.environ["CLAUDE_CODE_SESSION_ID"]), (NOW, "me"))
        s = co.load()
        self.assertEqual(sum(1 for k in s["asks"].values() if k["state"] == "open"), 5)
        self.assertEqual({t["title"]: t["state"] for t in s["tasks"].values()}["跳跃手感小样"], "review")
        board.render(s, co.load_sync(), co.read_events(400), co.usage_plan(s))

    def test_scratch_copies_are_always_removed(self):
        """示例公司和账本副本：按 Ctrl+C、关终端、被停掉，临时文件夹都不能留下。"""
        self.firm(); d = Path(self.tmp.name, "scratch"); d.mkdir(); on = []
        fresh = lambda: [signal.signal(x, signal.SIG_DFL) for x in (signal.SIGINT, signal.SIGHUP, signal.SIGTERM)]  # 测试在后台跑时 Ctrl+C 是被忽略的，会传给它起的程序
        for mode, how in (("--sample", signal.SIGINT), ("--sample", signal.SIGHUP), ("--demo", signal.SIGTERM)):
            p = subprocess.Popen([sys.executable, "-B", str(SCRIPTS / "app.py"), mode, "--port", "0", "--no-sync"], env={**os.environ, "CO_HOME": str(co.HOME), "TMPDIR": str(d)}, stdout=subprocess.PIPE, text=True, preexec_fn=fresh)
            self.addCleanup(p.stdout.close); self.addCleanup(p.wait); self.addCleanup(p.kill); on.append((p, how))
        for p, _how in on:
            self.assertIn("READY", p.stdout.readline())
        self.assertEqual(len(list(d.glob("co-*"))), 3)
        for p, how in on:
            p.send_signal(how); p.wait(30)
        self.assertEqual(list(d.glob("co-*")), [])


class App(Base):
    """看板 app 的本机服务：真的起一个，走 HTTP。"""
    def setUp(self):
        super().setUp()
        self.firm()
        self.run_("ask", "add", "--as", "partner", "--kind", "choice", "--title", "t", "--source", str(Path(__file__).resolve()), "--option", "甲", "--option", "乙")
        env = {**os.environ, "CO_HOME": str(co.HOME), "CLAUDE_CODE_SESSION_ID": "someone"}
        self.p = subprocess.Popen([sys.executable, str(Path(co.__file__).with_name("app.py")), "--port", "0", "--tied", "--no-sync"], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.p.stdout.close)
        self.addCleanup(self.stop)
        self.url = self.p.stdout.readline().split()[1]
        self.html = self.req("")[1]
        self.token = re.search(r'name="app" content="([^"]+)"', self.html)[1]

    def stop(self):
        if self.p.stdin and not self.p.stdin.closed:
            self.p.stdin.close()
        return self.p.wait(10)

    def req(self, path, data=None, **head):
        r = urllib.request.Request(self.url + path, None if data is None else json.dumps(data).encode(), {k.replace("_", "-"): v for k, v in head.items()})
        try:
            with urllib.request.urlopen(r, timeout=60) as x:
                return x.status, x.read().decode()
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.read().decode()

    def test_pictures_and_questions(self):
        """卡片上的图和视频经本机服务给，只给画在页面上的；提问当场记下，回一句谁在听。"""
        self.run_("project", "set", "p1", "--as", "p1", "--note", 'src="file:///etc/hosts" see:/etc/hosts'); self.assertNotIn("/see/", self.req("")[1])      # 文字里写的地址换不到文件
        v = Path(self.tmp.name, "片.mp4"); v.write_bytes(bytes(range(256)) * 8); self.run_("ask", "set", "A001", "--as", "partner", "--show", str(v))
        h = self.req("")[1]; self.assertNotIn("file://" + quote(str(v.resolve())) + "#", h); u = re.search(r"/see/[0-9a-f]{24}\.mp4", h)[0]
        def get(path, **head):
            r = urllib.request.Request(self.url + path, headers=head)
            try:
                with urllib.request.urlopen(r, timeout=20) as x:
                    return x.status, x.headers, x.read()
            except urllib.error.HTTPError as e:
                with e:
                    return e.code, e.headers, b""
        s, head, body = get(u[1:]); self.assertEqual((s, head["Content-Type"], len(body)), (200, "video/mp4", 2048)); self.assertIn("default-src 'none'", head["Content-Security-Policy"])
        s, head, body = get(u[1:], Range="bytes=250-259"); self.assertEqual((s, head["Content-Range"], body), (206, "bytes 250-259/2048", bytes([250, 251, 252, 253, 254, 255, 0, 1, 2, 3])))
        self.assertEqual((get(u[1:], Range="bytes=-4")[2], get(u[1:], Range="bytes=9999-")[0]), (bytes([252, 253, 254, 255]), 416))
        w = Path(self.tmp.name, "换.png"); w.write_bytes(b"\x89PNG"); self.run_("ask", "set", "A001", "--as", "partner", "--show", str(w)); u2 = re.search(r"/see/[0-9a-f]{24}\.png", self.req("")[1])[0]; self.assertEqual(get(u2[1:])[0], 200)
        w.unlink(); w.symlink_to(co.STATE); self.assertEqual(get(u2[1:])[0], 404)                                # 页面画好以后换成别的文件，也不给
        self.assertEqual([get(x)[0] for x in ("see/x.mp4", "see/..%2Fstate.json", "see/")], [404] * 3); self.assertEqual(get(u[1:], Host="evil.example")[0], 403)
        r = self.do({"Q-A001": "为什么是甲？"})["Q-A001"]; self.assertTrue(r["ok"], r); self.assertEqual((r["ear"], co.load()["asks"]["A001"]["qa"][0]["text"], co.load()["asks"]["A001"]["state"]), ("", "为什么是甲？", "open"))
        with co.ear("partner"):
            self.assertEqual(self.do({"Q-A001": "要 A｜B 哪种？"})["Q-A001"]["ear"], "partner")
        self.assertEqual(co.load()["asks"]["A001"]["qa"][-1]["text"], "要 A｜B 哪种？")

    def do(self, d):
        return json.loads(self.req("do", d, X_Co=self.token)[1])

    def test_start_skips_host_name_lookup(self):
        import app
        with mock.patch("socket.getfqdn", side_effect=AssertionError("不该反查")):
            app.Server(("127.0.0.1", 0), app.Handler).server_close()

    def test_new_code_takes_over_by_itself(self):
        self.stop(); self.p.stdout.close(); d = Path(self.tmp.name, "skill"); shutil.copytree(Path(co.__file__).parent, d / "scripts", ignore=shutil.ignore_patterns("__pycache__")); f = d / "scripts/app.py"
        env = {**os.environ, "CO_HOME": str(co.HOME), "CLAUDE_CODE_SESSION_ID": "someone"}
        self.p = subprocess.Popen([sys.executable, "-B", str(f), "--port", "0", "--tied", "--no-sync"], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True); self.addCleanup(self.p.stdout.close)
        self.url = self.p.stdout.readline().split()[1]; token = lambda: re.search(r'name="app" content="([^"]+)"', self.req("")[1])[1]; self.token = token(); v = self.req("v")[1]; good = f.read_text("utf-8")

        def until(text, secs):
            end = time.time() + secs
            while time.time() < end:
                code, body = self.req("ping")                                                                                            # 换的时候也不许扑空，扑空这里会抛错
                self.assertEqual(code, 200)
                if text in body:
                    return True
                time.sleep(.02)
        f.write_text(good.replace('{"app": ', '{"n": "bad", "app": ', 1) + "\n(((", "utf-8"); self.assertFalse(until('"bad"', 4))        # 改坏的不换
        f.write_text(good.replace('{"app": ', '{"n": "new", "app": ', 1), "utf-8"); self.assertTrue(until('"new"', 20)); self.assertIsNone(self.p.poll())
        self.assertNotEqual(self.req("v")[1], v); self.assertEqual(token(), self.token)                                                 # 页面会自己刷新；没刷新的也还能提交
        self.assertTrue(self.do({"cap": "停线调到 61%"})["cap"]["ok"]); self.assertEqual(co.load()["config"]["cap"], 61); self.stop()

    def test_only_pictures_are_served(self):
        name = "0123456789ab.svg"; co.put(co.BOARD.parent / "img" / name, "<svg/>"); co.put(co.BOARD.parent / "img/src.json", "{}")
        with urllib.request.urlopen(self.url + "img/" + name, timeout=20) as r:
            self.assertEqual((r.read(), r.headers["Content-Type"]), (b"<svg/>", "image/svg+xml")); self.assertIn("immutable", r.headers["Cache-Control"]); self.assertIn("script-src 'nonce-x'", r.headers["Content-Security-Policy"])
        for bad in ("img/src.json", "img/../../state.json", "img/%2e%2e/index.html", "img/ffffffffffff.png", "img/"):
            self.assertEqual(self.req(bad)[0], 404, bad)

    def test_reason_reaches_whoever_redoes_it(self):
        t = self.task(judge="user"); self.run_("task", "start", t); self.run_("task", "submit", t, "--summary", "s", "--source", "f")
        k = co.load()["tasks"][t]["ask"]
        self.assertTrue(self.do({k: f"{k} 选 2：要改｜字太小，\n看不清", "S-p1": "p1 v1「验收」：要改｜颜色：太暗"})[k]["ok"])
        s = co.load()
        self.assertEqual(s["tasks"][t]["state"], "todo"); self.assertIn("字太小， 看不清", self.run_("task", "brief", t))
        said = {m["key"]: m["text"] for m in s["inbox"]}; self.assertTrue(said["S-p1"].endswith("：要改｜颜色，太暗")); self.assertTrue(said[k].endswith("答了：要改｜字太小， 看不清"), said)

    def test_answers_on_the_board_reach_the_partner(self):
        say = lambda q, *a: self.run_("ask", "answer", *a, "--quote", "看板上点的：" + q); told = lambda: [m["text"] for m in co.load()["inbox"] if m["state"] == "open"]
        ask = next(iter(co.load()["asks"])); add = lambda title: self.run_("ask", "add", "--as", "p1", "--kind", "choice", "--title", title, "--source", "f", "--project", "p1", "--option", "甲", "--option", "乙").split()[0]
        a, b, c = add("一"), add("二"), add("三")
        say(f"{a}：全部同时开工", a); self.assertEqual(co.load()["asks"][a]["state"], "open"); self.assertEqual(told(), [f"{a}「一」：全部同时开工"])             # 旧版看板直接记成答完的那种，也不当成答完
        say(f"{b} 选 2：乙", b, "--pick", 2); self.assertEqual(co.load()["asks"][b]["state"], "done"); self.assertIn(f"{b}「二」答了：乙", told())
        out = self.run_("context"); line = lambda x: next(y for y in out.splitlines() if f"{x}「" in y and "，p1）" in y); self.assertIn("没点选项", line(a)); self.assertNotIn("没点选项", line(b))
        self.run_("ask", "answer", c, "--pick", 1, "--quote", "甲吧"); self.assertEqual(len(told()), 2)                                                     # 当面答的，那个对话自己知道
        self.run_("heard", next(m["id"] for m in co.load()["inbox"] if m["key"] == b), "--to", "p1"); self.assertIn("答了：乙", self.run_("project", "brief", "p1")); self.assertEqual(len(told()), 1)
        d = self.run_("ask", "add", "--as", "p1", "--kind", "self", "--title", "四", "--source", "f", "--project", "p1").split()[0]
        say(f"{d}：办好了｜密码也换了", d); self.assertEqual(co.load()["asks"][d]["state"], "done"); self.assertIn(f"{d}「四」答了：办好了｜密码也换了", told())      # 点了办好了又补一句的，算办好了
        with co.edit() as s:
            s["asks"][ask].update(autorun=True, project="p1")
        say(f"{ask} 选 1：甲", ask, "--pick", 1); self.assertEqual(len(told()), 2); self.assertTrue(co.load()["projects"]["p1"]["auto"])                      # 脚本自己办完的不啰嗦

    def test_add_from_the_projects_page(self):
        """点「新增」写的需求：原样给合伙人，几件互不顶掉，办好了要写建了什么。"""
        r = self.do({"N-project": "做一个番茄钟\n要 A｜B <b>两种</b>", "N-dept": "管写作的"}); self.assertTrue(all(x["ok"] and x["ear"] == "" for x in r.values()), r); self.assertTrue(self.do({"N-project": "再来一个"})["N-project"]["ok"])
        self.assertFalse(any(x["ok"] for x in self.do({"N-project": "  ", "N-game": "x", "N-": "x"}).values()))
        op = lambda: [m for m in co.load()["inbox"] if m["state"] == "open"]; self.assertEqual([m["text"] for m in op()], ["新项目：做一个番茄钟\n要 A｜B <b>两种</b>", "部门：管写作的", "新项目：再来一个"])
        h = self.req("")[1]; self.assertIn('id="add"', h); self.assertEqual(h.count('class="li new"'), 3); self.assertIn("要 A｜B &lt;b&gt;两种", h); self.assertEqual(h.count("提的，等合伙人处理<"), 3)
        hear = lambda i: self.run_("listen", "--as", i, "--hours", "0.00001", "--every", "0.01"); self.assertIn("没有新的", hear("p1")); out = hear("partner"); self.assertIn("没有新的", hear("partner"))
        self.assertIn("新项目：做一个番茄钟\n要 A｜B", out); self.assertEqual((out.count("flow new"), out.count("hire --as partner --level dept")), (2, 1)); self.assertEqual(self.req("")[1].count("合伙人收到了，正在安排<"), 3)
        i = op()[0]["id"]; self.assertIn(f"heard {i} --note", self.run_("context")); self.run_("heard", i, code=2); self.run_("heard", i, "--as", "p1", "--note", "x", code=4); self.run_("heard", i, "--note", "建了番茄钟，归软件部")
        self.assertEqual(len(op()), 2); self.assertIn("建了番茄钟，归软件部", self.req("")[1])
        self.assertTrue(all(self.do({"N-any": "A1：照这个做"})["N-any"]["ok"] for _ in "12")); self.assertEqual([m["text"] for m in op()][2:], ["A1：照这个做"])      # 写什么都不当成答复；连点两下只算一次
        self.do({"N-tool": "长" * 900}); i = op()[-1]["id"]; self.run_("heard", i, "--to", "p1", "--note", "交给 p1"); x = co.told(co.load()["projects"]["p1"])[-1]["text"]; self.assertTrue(len(x) <= 400 and f"show {i}" in x); self.assertIn("长" * 900, self.run_("show", i))      # 太长的写明全文在哪
        with co.edit() as s:
            for n in range(210):
                co.put_in(s, f"S-{n}", "p1", "x", False); s["inbox"][-1]["state"] = "done"
        self.assertEqual(len(op()), 3)                                                                                   # 没办的不会被挤掉
        self.as_session("local_x"); self.run_("say", "--key", "N-project", "--text", "x", code=3)                             # 对话不能替用户提

    def test_written_answer_waits_for_the_partner(self):
        self.run_("ask", "add", "--as", "p1", "--kind", "self", "--title", "登录", "--source", "f", "--project", "p1"); n = len(co.todo_list(co.load()))
        r = self.do({"A001": "A001：先看一半｜剩下的不要", "A002": "A002：今晚弄"}); self.assertTrue(all(x["ok"] and x["relay"] for x in r.values()), r)
        s = co.load(); self.assertEqual({s["asks"][i]["state"] for i in ("A001", "A002")}, {"open"}); self.assertEqual(len(co.todo_list(s)), n - 2)      # 不猜是什么意思，也不再催
        h = self.req("")[1]; self.assertIn("先看一半，剩下的不要", h[h.index("你答复过的"):]); out = self.run_("context"); self.assertIn("A001「t」：先看一半，剩下的不要", out); self.assertIn("听得出意思", out)
        self.assertTrue(self.do({"A001": "A001：都不要了"})["A001"]["ok"]); self.assertEqual([m["state"] for m in co.load()["inbox"] if m["key"] == "A001"], ["dropped", "open"])
        self.run_("ask", "answer", "A001", "--pick", 1, "--quote", "都不要了"); self.assertEqual([m["state"] for m in co.load()["inbox"] if m["key"] == "A001"], ["dropped", "done"])
        m = next(m["id"] for m in co.load()["inbox"] if m["key"] == "A002"); self.assertIn("会回到", self.run_("heard", m)); self.assertIn("A002", [k["id"] for _, _, k in co.todo_list(co.load())])
        self.assertTrue(self.do({"A002": "A002：办好了"})["A002"]["ok"]); self.assertEqual(co.load()["asks"]["A002"]["state"], "done"); self.assertFalse(self.do({"A002": "A002：再说"})["A002"]["ok"])

    def test_submit_writes_ledger(self):
        ask = next(k for k in co.load()["asks"])
        v = self.req("v")[1]
        r = self.do({ask: f"{ask} 选 2：乙", "cap": "停线调到 60%", "auto": "打开自动运行", "P-p1": "「p1」打开自动运行", "S-p1": "p1 v1「验收」：可以，往下走"})
        self.assertTrue(all(x["ok"] for x in r.values()), r)
        s = co.load()
        self.assertEqual((s["asks"][ask]["answer"], s["config"]["cap"], s["config"]["autopilot"], s["projects"]["p1"]["auto"]), ("乙", 60, True, True))
        self.assertEqual([(m["key"], m["state"]) for m in s["inbox"]], [(ask, "open"), ("S-p1", "open")])
        self.assertNotEqual(v, self.req("v")[1])
        self.assertFalse(self.do({ask: f"{ask} 选 1：甲"})[ask]["ok"])

    def test_changed_option_is_refused(self):
        ask = next(k for k in co.load()["asks"])
        self.assertFalse(self.do({ask: f"{ask} 选 1：乙"})[ask]["ok"])
        self.assertFalse(self.do({"cap": "停线调到 60% --x"})["cap"]["ok"])
        self.assertEqual(co.load()["asks"][ask]["state"], "open")

    def test_only_the_page_can_submit(self):
        d = {"cap": "停线调到 10%"}
        self.assertEqual(self.req("do", d)[0], 403)
        self.assertEqual(self.req("do", d, X_Co="x")[0], 403)
        self.assertEqual(self.req("do", d, X_Co=self.token, Host="evil.example")[0], 403)
        self.assertEqual(self.req("", Host="evil.example")[0], 403)
        self.assertEqual(co.load()["config"]["cap"], 80)

    def test_both_languages_and_skills(self):
        self.skills("proof", "draw")
        ask = next(k for k in co.load()["asks"])
        r = self.do({"K+proof@game": "「游戏部」用上 proof", "K+draw@partner": "「全公司」用上 draw", "K-draw@p1": "「p1」不用 draw"})
        self.assertTrue(all(x["ok"] for x in r.values()), r); self.assertEqual(self.uses("p1"), ["proof"])
        self.assertTrue(self.do({"lang": "语言换成 English"})["lang"]["ok"])
        self.assertIn('<html lang="en"', self.req("")[1])
        r = self.do({ask: f"{ask} pick 2: 乙", "cap": "Set the stop line to 60%", "auto": "Turn on auto-run", "P-p1": "Turn off auto-run for “p1”", "K0:proof": "Stop using proof"})
        self.assertTrue(all(x["ok"] for x in r.values()), r)
        s = co.load()
        self.assertEqual((s["asks"][ask]["answer"], s["config"]["cap"], s["config"]["autopilot"], s["projects"]["p1"]["auto"], self.uses("p1")), ("乙", 60, True, False, []))
        self.assertFalse(self.do({"K+nope@game": "x"})["K+nope@game"]["ok"])
        self.assertFalse(self.do({"K+draw@nobody": "x"})["K+draw@nobody"]["ok"])

    def test_open_only_what_the_page_links(self):
        self.assertFalse(json.loads(self.req("open", {"path": "/etc/hosts"}, X_Co=self.token)[1])["ok"])
        self.assertIn("test_co.py", self.html)  # 页面上有这个链接，但 .py 不在能打开的类型里
        self.assertFalse(json.loads(self.req("open", {"path": str(Path(__file__).resolve())}, X_Co=self.token)[1])["ok"])

    def test_error_page_retries_by_itself(self):
        co.STATE.write_text("坏了", "utf-8")
        code, h = self.req("")
        self.assertEqual(code, 500); self.assertIn('http-equiv="refresh"', h)

    def test_stops_with_its_window(self):
        self.assertEqual(self.stop(), 0)

    def test_session_cannot_speak_for_user(self):
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "me"}):
            self.run_("say", "--key", "S-p1", "--text", "x", code=3)


if __name__ == "__main__":
    unittest.main()
