# -*- coding: utf-8 -*-
"""示例公司：编出来的几个部门和项目，给第一次来的人看看板长什么样，也用来截图和试改动。

app.py --sample 会调用它，账本写在临时文件夹里，关掉就没了。单独用：CO_HOME=<空文件夹> python3 sample.py
"""
import contextlib
import datetime as dt
import io
import json
import os

import co

DEPTS = {"game": "游戏部", "software": "软件部", "media": "内容部", "life": "生活部"}
PROJECTS = [  # 部门, 编号, 名字, 目标, 状态, 规模, 权重, 自动跑, 几天前动过
    ("game", "cat", "像素猫快跑", "做一个三分钟一局的跑酷小游戏", "active", "teams", 3, True, 0),
    ("game", "farm", "口袋农场", "手机上的放置种田游戏", "idea", "solo", 1, False, 6),
    ("software", "photos", "照片整理脚本", "把十年的照片按时间和地点分好", "active", "split", 2, True, 1),
    ("software", "split", "合租记账", "四个人分摊房租水电的小网页", "live", "solo", 1, False, 9),
    ("software", "resume", "个人主页", "把作品放到一个网页上", "active", "solo", 1, False, 3),
    ("software", "widget", "天气小组件", "桌面上看未来三小时的雨", "active", "solo", 1, False, 12),
    ("media", "dinner", "十分钟晚饭", "每周一期做菜短视频", "active", "split", 2, True, 2),
    ("media", "blog", "读书笔记", "每月写一篇长文", "active", "solo", 1, False, 4),
    ("life", "move", "搬家", "月底前搬完，不丢东西", "active", "solo", 1, False, 0),
]
DEPT = {p[1]: p[0] for p in PROJECTS}


def do(*a):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = co.main([str(x) for x in a])
    if code:
        raise RuntimeError(f"示例没建成：{a} {err.getvalue()}")
    return out.getvalue().strip()


def fill():
    real = dt.datetime.now().replace(microsecond=0)
    keep = {k: os.environ.get(k) for k in ("CO_NOW", "CO_NO_BOARD", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_HOST_SESSION_ID")}
    for k in keep:
        os.environ.pop(k, None)
    os.environ["CO_NO_BOARD"] = "1"
    day = lambda n: (real - dt.timedelta(days=n)).date().isoformat()
    at = lambda **kw: os.environ.update(CO_NOW=(real - dt.timedelta(**kw)).isoformat())
    try:
        build(real, day, at)
    finally:
        for k, v in keep.items():
            os.environ.pop(k, None) if v is None else os.environ.update({k: v})


def build(real, day, at):
    at(days=20)
    do("init", "--name", "小林")
    for i, n in DEPTS.items():
        do("hire", "--as", "partner", "--id", i, "--name", n, "--level", "dept", "--kind", "role", "--brief", f"管{n[:2]}的项目")
    for dept, i, name, goal, state, size, weight, auto, _ in PROJECTS:
        do("project", "add", "--as", dept, "--id", i, "--name", name, "--goal", goal, "--state", state, *(["--private"] if dept == "life" else []))
        do("project", "set", i, "--as", dept, "--size", size, "--weight", weight)
        if auto:
            do("project", "set", i, "--as", dept, "--auto", "on", "--quote", "示例")
    for boss, i, name in (("cat", "cat-art", "美术组"), ("cat", "cat-code", "程序组")):
        do("hire", "--as", boss, "--id", i, "--name", name, "--level", "team", "--brief", name)
    for boss, i, name in (("cat-art", "drawer", "画动作的"), ("cat-code", "coder", "写关卡的"), ("photos", "tester", "写检查程序的"), ("dinner", "cutter", "剪片子的")):
        do("hire", "--as", boss, "--id", i, "--name", name, "--level", "staff", "--brief", name)

    # 这一周的用量，一天记一次
    reset = real + dt.timedelta(days=2, hours=6)
    for n, used in ((4.5, 4), (3.5, 13), (2.5, 21), (1.5, 34), (0.5, 41), (0, 46)):
        at(days=n)
        do("usage", "--used", used, "--resets", reset.isoformat())

    def task(p, title, state="", judge="machine", note="检查都过了", days=1):
        at(days=days)
        t = do("task", "add", "--as", p, "--project", p, "--title", title, "--brief", title, "--done-when", "照简报做完", "--judge", judge, "--path", f"/sample/{p}/{title}")
        if state:
            do("task", "start", t, "--manual")
        if state in ("done", "review"):
            do("task", "submit", t, "--summary", note, "--source", "示例", "--tokens", 180000)
        if state == "done":
            do("task", "review", t, "--as", DEPT[p], "accept", "--evidence", note)
        return t

    task("cat", "跑道和障碍能随机生成", "done", days=3, note="连着生成 500 局，没有一局跳不过去")
    task("cat", "猫的跑步动作", "done", days=2, note="八帧，首尾接得上")
    task("cat", "跳跃手感小样", "review", "user", "两种跳法都能试玩")
    task("cat", "金币音效", "doing", days=0)
    task("cat", "手机竖屏适配")
    task("photos", "按拍摄时间分文件夹", "done", days=2, note="三千张全部对上，没有漏")
    task("photos", "找出重复的照片", "doing", days=0)
    task("photos", "认出没有时间信息的老照片")
    task("resume", "首页排版", "done", days=3, note="手机和电脑上都不溢出")
    task("resume", "放上三个作品", "doing", days=0)
    task("blog", "列出这个月要写的书", "doing", days=0)
    task("dinner", "番茄滑蛋：粗剪", "done", days=1, note="1 分 40 秒，步骤齐")
    task("dinner", "番茄滑蛋：字幕", "doing", days=0)

    at(hours=5)
    do("ask", "add", "--as", "life", "--kind", "self", "--title", "搬家公司的定金要你本人付，付了才留车", "--source", "示例", "--project", "move", "--due", day(0))
    do("ask", "add", "--as", "dinner", "--kind", "choice", "--title", "下一期做哪道菜？", "--source", "示例", "--project", "dinner",
       "--option", "葱油拌面", "--option", "可乐鸡翅", "--option", "先歇一周", "--best", "葱油拌面")
    do("project", "dissolve", "widget", "--as", "software", "--reason", "系统自带的天气已经能看未来三小时的雨，没有缺口了", "--source", "示例")
    do("post", "--as", "partner", "--key", "素材网站", "--text", "免费音效每天只能下 20 个，今天的用完了", "--source", "示例", "--hours", "12")
    co.put(co.SYNC, json.dumps({"_t": co.ts(real), "_touch": {p[1]: day(p[8]) for p in PROJECTS}}, ensure_ascii=False))


if __name__ == "__main__":
    if co.STATE.exists() or "CO_HOME" not in os.environ:
        raise SystemExit("要用 CO_HOME 指一个空文件夹")
    fill()
    co.draw()
    print(co.BOARD)
