# -*- coding: utf-8 -*-
"""示例公司：编出来的几个部门和项目，给第一次来的人看看板长什么样，也用来截图和试改动。

app.py --sample 会调用它，账本写在临时文件夹里，关掉就没了。单独用：CO_HOME=<空文件夹> python3 sample.py
"""
import contextlib
import datetime as dt
import io
import json
import os
from pathlib import Path

import co
from lang import _

DEPTS = {"game": "游戏部", "software": "软件部", "media": "内容部", "life": "生活部"}
PROJECTS = [  # 部门, 编号, 名字, 目标, 状态, 规模, 权重, 自动跑, 几天前动过
    ("game", "cat", "像素猫快跑", "做一个三分钟一局的跑酷小游戏", "active", "teams", 3, True, 0),
    ("game", "farm", "口袋农场", "手机上的放置种田游戏", "idea", "solo", 1, True, 6),
    ("software", "photos", "照片整理脚本", "把十年的照片按时间和地点分好", "active", "split", 2, True, 1),
    ("software", "split", "合租记账", "四个人分摊房租水电的小网页", "live", "solo", 1, True, 9),
    ("software", "resume", "个人主页", "把作品放到一个网页上", "active", "solo", 1, True, 3),
    ("software", "widget", "天气小组件", "桌面上看未来三小时的雨", "active", "solo", 1, True, 12),
    ("media", "dinner", "十分钟晚饭", "每周一期做菜短视频", "active", "split", 2, True, 2),
    ("media", "blog", "读书笔记", "每月写一篇长文", "active", "solo", 1, True, 4),
    ("life", "move", "搬家", "月底前搬完，不丢东西", "active", "solo", 1, False, 0),  # 这个留着自己来，关掉自动跑
]
SKILLS = {"game-studio": "做游戏的一整套：原型、打包、上架、收反馈", "web-testing": "改完页面用真浏览器从头点一遍", "brand-voice": "对外的文字用同一种口气",
          "recipe-video": "做菜视频的分镜和剪辑", "spreadsheet": "读写表格、画图"}
DEPT = {p[1]: p[0] for p in PROJECTS}
PICS = Path(__file__).with_name("pics")  # 几个项目配了图标和封面，剩下的看默认的样子；读书笔记和口袋农场用表情和颜色
LOOKS = {"blog": ("📚", "#8a4fd0"), "farm": ("🌱", "#3f8f4a")}


def do(*a):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = co.main([str(x) for x in a])
    if code:
        raise RuntimeError(_("示例没建成：{} {}", a, err.getvalue()))
    return out.getvalue().strip()


def fill(code="zh"):
    real = dt.datetime.now().replace(microsecond=0)
    keep = {k: os.environ.get(k) for k in ("CO_NOW", "CO_NO_BOARD", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_HOST_SESSION_ID", "CO_SKILLS")}
    for k in keep:
        os.environ.pop(k, None)
    os.environ.update(CO_NO_BOARD="1", CO_SKILLS=str(co.HOME / "skills"))
    day = lambda n: (real - dt.timedelta(days=n)).date().isoformat()
    at = lambda **kw: os.environ.update(CO_NOW=(real - dt.timedelta(**kw)).isoformat())
    try:
        build(real, day, at, code)
    finally:
        for k, v in keep.items():
            os.environ.pop(k, None) if v is None else os.environ.update({k: v})


def build(real, day, at, code):
    at(days=20)
    do("init", "--lang", code)
    do("init", "--name", _("小林"))
    for i, what in SKILLS.items():
        co.put(co.HOME / "skills" / i / "SKILL.md", f"---\nname: {i}\ndescription: {_(what)}\n---\n")
    for i, n in DEPTS.items():
        do("hire", "--as", "partner", "--id", i, "--name", _(n), "--level", "dept", "--kind", "role", "--brief", _("管{0}的项目", n[:2], _(n)))
    for dept, i, name, goal, state, size, weight, auto in (p[:8] for p in PROJECTS):
        do("project", "add", "--as", dept, "--id", i, "--name", _(name), "--goal", _(goal), "--state", state, *(["--private"] if dept == "life" else []))
        do("project", "set", i, "--as", dept, "--size", size, "--weight", weight)
        if look := LOOKS.get(i) or [f for f in (PICS / f"{i}-icon.svg", PICS / f"{i}-cover.svg") if f.exists()]:
            do("project", "set", i, "--as", dept, "--icon", look[0], "--cover", look[1])
        if not auto:
            do("project", "set", i, "--as", dept, "--auto", "off", "--quote", _("示例"))
    do("project", "set", "cat", "--as", "cat", "--ver", "v1", "--ver-title", _("能玩的第一版"))
    do("skill", "use", "brand-voice", "--as", "partner")
    do("skill", "use", "game-studio", "--as", "game")
    do("skill", "use", "web-testing", "--as", "software")
    do("skill", "stop", "web-testing", "--as", "software", "--at", "photos")
    for boss, i, name in (("cat", "cat-art", _("美术组")), ("cat", "cat-code", _("程序组"))):
        do("hire", "--as", boss, "--id", i, "--name", name, "--level", "team", "--brief", name)
    for boss, i, name in (("cat-art", "drawer", _("画动作的")), ("cat-code", "coder", _("写关卡的")), ("photos", "tester", _("写检查程序的")), ("dinner", "cutter", _("剪片子的")), ("resume", "resume-qa", _("审查员"))):
        do("hire", "--as", boss, "--id", i, "--name", name, "--level", "staff", "--brief", name)

    # 这一周的用量，一天记一次
    reset = real + dt.timedelta(days=2, hours=6)
    for n, used in ((4.5, 4), (3.5, 13), (2.5, 21), (1.5, 34), (0.5, 41), (0, 46)):
        at(days=n)
        do("usage", "--used", used, "--resets", reset.isoformat())

    CHECK = {"cat": "coder", "photos": "tester", "dinner": "cutter", "resume": "resume-qa"}  # 谁来验收：组里没动手的那个人

    def task(p, title, state="", judge="machine", note=_("检查都过了"), days=1, more=()):
        at(days=days)
        t = do("task", "add", "--as", p, "--project", p, "--title", title, "--brief", title, "--done-when", _("照简报做完"), "--judge", judge, "--path", f"/sample/{p}/{title}")
        if state:
            do("task", "start", t, "--manual")
        if state in ("done", "review"):
            do("task", "submit", t, "--summary", note, "--source", _("示例"), "--tokens", 180000, *more)
        if state == "done":
            do("task", "review", t, "--as", CHECK[p], "accept", "--evidence", note)
        return t

    task("cat", _("想法和玩法定稿"), "done", days=16, note=_("三分钟一局，只用一个键"))
    task("cat", _("第一版原型"), "done", days=13, note=_("三个关卡从头玩到尾，没有卡住的地方"))
    task("cat", _("放到网页上给朋友试"), "done", days=9, note=_("五个人玩过，记下七条意见"))
    at(days=4)
    do("project", "set", "cat", "--as", "cat", "--ver", "v2", "--ver-title", _("无尽模式，手机上也能玩"))
    task("cat", _("跑道和障碍能随机生成"), "done", days=3, note=_("连着生成 500 局，没有一局跳不过去"))
    task("cat", _("猫的跑步动作"), "done", days=2, note=_("八帧，首尾接得上"))
    task("cat", _("跳跃手感小样"), "review", "user", _("两种跳法都能试玩"))
    task("cat", _("金币音效"), "doing", days=0)
    task("cat", _("手机竖屏适配"))
    task("photos", _("按拍摄时间分文件夹"), "done", days=2, note=_("三千张全部对上，没有漏"))
    task("photos", _("找出重复的照片"), "doing", days=0)
    task("photos", _("认出没有时间信息的老照片"))
    task("resume", _("首页排版"), "done", days=3, note=_("手机和电脑上都不溢出"))
    task("resume", _("放上三个作品"), "doing", days=0)
    task("blog", _("列出这个月要写的书"), "doing", days=0)
    task("dinner", _("番茄滑蛋：粗剪"), "done", days=1, note=_("1 分 40 秒，步骤齐"))
    task("dinner", _("番茄滑蛋：字幕"), "doing", days=0)

    cover = task("dinner", _("番茄滑蛋：封面"), "review", "user", _("两张都是 16:9，字还没加"), days=0,
                 more=("--option", _("俯拍一锅") + f"@{PICS / 'dinner-a.svg'}", "--option", _("近景一盘") + f"@{PICS / 'dinner-b.svg'}", "--best", _("近景一盘")))
    look = co.load()["tasks"][cover]["ask"]
    at(hours=4)
    do("say", "--key", "Q-" + look, "--text", _("缩到手机上那么小，还看得清吗？"))
    at(hours=3)
    do("ask", "reply", look, "--as", "dinner", "--text", _("看得清。近景那张缩到拇指大小，还能认出番茄和蛋；俯拍那张只看得出一口锅，所以建议近景。"))

    # 用户提过的意见，记成规则
    def rule(at_, text, *quotes, makes="", bad="", good="", days=(6, 2), always=False, about=""):
        dept = "partner" if about else co.dept_of(co.load(), at_)
        for n, q in enumerate(quotes):
            at(days=days[n])
            do("say", "--key", "S-" + at_, "--text", f"{at_}：{_('要改')}｜{q}")
            m = co.load()["inbox"][-1]["id"]
            if n:
                do("rule", "hit", rid, "--as", dept, "--quote", q, "--source", m)
            else:
                do("rule", "add", "--as", dept, "--at", dept, "--makes", makes, "--text", text, "--bad", bad, "--good", good, "--quote", q, "--source", m, *(["--always"] if always else []), *(["--about", about] if about else []))
                rid = max(co.load()["rules"])

    rule("dinner", _("字幕写完整的短句，不用网络用语"), _("字幕太随意了，别写“绝绝子”这种"), _("怎么又是网络用语，写正常的句子"), makes=_("视频字幕"), bad=_("这个蛋绝绝子"), good=_("蛋液六成熟时关火"))
    rule("dinner", _("封面只放一样东西，缩到手机上也认得出"), _("封面以后都要大一点，只放一盘菜"), makes=_("视频封面"), always=True, days=(4,))
    rule("dinner", _("开头先给最吸引人的画面，再讲过程"), _("开头能不能先看到做好的菜"), makes=_("视频剪辑"), days=(1,))
    rule("dinner", _("配乐衬托人声，不抢注意力"), _("音乐太吵了，听不清在说什么"), makes=_("视频配乐"), days=(2,))
    rule("cat", _("按钮的文字让人一眼看出按下去会发生什么"), _("“确定”是要确定什么？写清楚"), makes=_("游戏内文字"), bad=_("确定"), good=_("再来一局"), days=(3,))
    rule("cat", _("配色柔和，同一屏的主色不超过三种"), _("颜色太花了，看着累"), _("这一关又花了，收一收"), makes=_("游戏画面"), days=(5, 1))
    rule("cat", _("先出小样，方向确认后再做完整版"), _("先做一小段给我看看"), about="run", days=(5,))
    at(days=3)
    do("say", "--key", "S-dinner", "--text", f"dinner：{_('要改')}｜{_('先给我看个样子，再往下做')}")
    do("rule", "hit", max(co.load()["rules"]), "--as", "partner", "--quote", _("先给我看个样子，再往下做"), "--source", co.load()["inbox"][-1]["id"])
    rule("resume", _("文字让外行也看得懂，不堆术语"), _("这段介绍外行看不懂"), about="all", days=(2,))
    do("rule", "add", "--as", "partner", "--at", "partner", "--about", "pick", "--text", _("偏好自己马上用得上的小工具和小作品，做完放到网上"), "--projects", "cat,photos,resume")

    at(hours=5)
    do("ask", "add", "--as", "move", "--kind", "self", "--title", _("搬家公司的定金要你本人付，付了才留车"), "--source", _("示例"), "--project", "move", "--due", day(0))
    do("ask", "add", "--as", "dinner", "--kind", "choice", "--title", _("下一期做哪道菜？"), "--source", _("示例"), "--project", "dinner",
       "--option", _("葱油拌面"), "--option", _("可乐鸡翅"), "--option", _("先歇一周"), "--best", _("葱油拌面"))
    do("project", "dissolve", "widget", "--as", "software", "--reason", _("系统自带的天气已经能看未来三小时的雨，没有缺口了"), "--source", _("示例"))
    do("post", "--as", "partner", "--key", _("素材网站"), "--text", _("免费音效每天只能下 20 个，今天的用完了"), "--source", _("示例"), "--hours", "12")
    co.put(co.SYNC, json.dumps({"_t": co.ts(real), "_touch": {p[1]: day(p[8]) for p in PROJECTS}}, ensure_ascii=False))


if __name__ == "__main__":
    if co.STATE.exists() or "CO_HOME" not in os.environ:
        raise SystemExit(_("要用 CO_HOME 指一个空文件夹"))
    fill()
    co.draw()
    print(co.BOARD)
