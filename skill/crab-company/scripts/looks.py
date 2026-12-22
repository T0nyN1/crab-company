# -*- coding: utf-8 -*-
"""looks.py: 每个项目的图标和封面，看板用它们让人一眼认出是哪个项目。

项目自己指定的优先（project set --icon / --cover）；没指定就在项目文件夹里找现成的；都没有，图标用名字的首字，封面用一块颜色。
任何两个项目的图标都不一样：首字相同的颜色一定不同，图片相同的只有一个用图。
原图不动。大图缩小后放在看板旁边的 img/ 里，原图没变就不重做。
"""
import colorsys
import contextlib
import hashlib
import itertools
import json
import re
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import co
import lang
from lang import _

KINDS = (".png", ".jpg", ".jpeg", ".webp", ".svg")
WHERE = ("", "release", "public", "assets", "static", "build", "docs", "docs/images")
NAMES = {"icon": r"(?<![a-z])(icon|logo|favicon|图标)(?![a-z])", "cover": r"(?<![a-z])(cover|banner|poster|封面|头图)(?![a-z])"}
SIZE = {"icon": (192, 60_000), "cover": (800, 160_000)}  # 缩到多大；原图不到这么多字节就直接用
PAINTS = ("#2f6be4", "#c2480a", "#0a7d5f", "#cb2a7b", "#5b3fd6", "#8a6300", "#0b7da0", "#84102c", "#55770a", "#a033cc", "#1b3670", "#6b4530", "#566270")  # 首字图标的颜色，两两分得开，白字看得清
COLOR = r"#[0-9a-fA-F]{6}"
HAN = "[\u3400-\u9fff]"


def home(p):
    return Path(p["dir"]).expanduser() if p.get("dir") else None


def find(d):
    """在项目文件夹里找现成的：文件名里带 icon、logo、cover、banner 之类的图。返回 {"icon": 路径或 None, "cover": …}。"""
    fs = []
    for w in WHERE:
        with contextlib.suppress(OSError):
            fs += [(f, f.stem.lower(), f.stat().st_mtime) for f in (d / w).iterdir() if f.suffix.lower() in KINDS and f.is_file()]
    pre = lambda k, n: re.split(NAMES[k], n)[0]
    # 图标：叫 icon 的好过 logo，好过 favicon；同样的拿最近改过的
    icon = max((x for x in fs if re.search(NAMES["icon"], x[1])), default=None,
               key=lambda x: ("favicon" not in x[1], "logo" not in x[1], x[0].suffix.lower() != ".svg", x[2]))
    mate = pre("icon", icon[1]) if icon else ""  # 封面和图标名字开头一样的，多半是一套
    cover = max((x for x in fs if re.search(NAMES["cover"], x[1])), default=None,
                key=lambda x: (bool(mate) and pre("cover", x[1]) == mate, not re.search("video|视频", x[1]), bool(re.search(r"16[x×_-]9", x[1])), x[2]))
    return {"icon": icon and icon[0], "cover": cover and cover[0]}


def pick(p):
    """这个项目用什么：图片路径、写明的字或颜色、没有就是 None。"""
    d, auto, out = home(p), None, {}
    for k in NAMES:
        v = p.get(k) or ""
        if v and v != "none" and not (k == "cover" and re.fullmatch(COLOR, v)):
            f = Path(v).expanduser()
            f = f if f.is_absolute() or not d else d / f
            v = f if f.suffix.lower() in KINDS and f.is_file() else v if k == "icon" and f.suffix.lower() not in KINDS else ""
        if not v and d:
            auto = auto or find(d)
            v = auto[k]
        out[k] = None if v in ("", "none") else v
    return out


def check(p, k, v):
    """用户给的图标或封面能不能用，返回记进账本的写法。"""
    if v in ("", "auto"):
        return ""
    if v == "none" or k == "cover" and re.fullmatch(COLOR, v):
        return v
    d, f = home(p), Path(v).expanduser()
    f = next((x for x in ([f] if f.is_absolute() else [Path.cwd() / f, *([d / f] if d else [])]) if x.is_file()), None)
    if not f:
        if k == "icon" and (len(v) <= 2 or len(v) <= 8 and not any(c.isalnum() or c in "./\\" for c in v)):
            return v  # 一两个字，或一个表情
        raise co.Stop(2, _("找不到这张图：{}", v) + (_("。封面也可以写颜色，像 #2f6be4") if k == "cover" else _("。图标也可以写一两个字，或一个表情")))
    if f.suffix.lower() not in KINDS:
        raise co.Stop(2, _("图片要 png、jpg、webp 或 svg"))
    f = f.resolve()
    with contextlib.suppress(ValueError, AttributeError):
        return str(f.relative_to(d.resolve()))  # 记相对路径，项目文件夹挪了也找得到
    return str(f)


def shrink(src, box, name, k):
    """做一张小图，返回文件名。没有能缩图的工具就原样拷一份。"""
    px, small = SIZE[k]
    if src.suffix.lower() != ".svg" and src.stat().st_size > small:
        out = box / (name + (".png" if k == "icon" else ".jpg"))
        for cmd in (["sips", "-s", "format", "png" if k == "icon" else "jpeg", "-Z", str(px), str(src), "--out", str(out)],
                    ["magick", str(src), "-resize", f"{px}x{px}>", str(out)], ["convert", str(src), "-resize", f"{px}x{px}>", str(out)]):
            if shutil.which(cmd[0]):
                with contextlib.suppress(OSError, subprocess.SubprocessError):
                    subprocess.run(cmd, check=True, capture_output=True, timeout=30)
                    if out.stat().st_size:
                        return out.name
    out = box / (name + src.suffix.lower())
    shutil.copyfile(src, out)
    return out.name


def pictures(ps):
    """{项目: {"icon": 小图、字或 None, "cover": 小图、颜色或 None}}，小图写成相对看板的网址。"""
    box, out, jobs = co.BOARD.parent / "img", {}, {}
    try:
        old = json.loads((box / "src.json").read_text("utf-8"))
    except (OSError, ValueError):
        old = {}
    man, ps = {}, list(ps)
    for p in ps:
        out[p["id"]] = {"icon": None, "cover": None}
        if p.get("dir") and co.fenced(home(p)):  # 这时候不能碰那个文件夹，用上次做好的
            for k in NAMES:
                if had := old.get(f"{p['id']}/{k}"):
                    man[f"{p['id']}/{k}"] = had
                elif p.get(k) and not Path(p[k]).suffix and p[k] != "none":
                    out[p["id"]][k] = p[k]
            continue
        for k, v in pick(p).items():
            if not isinstance(v, Path):
                out[p["id"]][k] = v
                continue
            with contextlib.suppress(OSError):
                st = v.stat()
                sig = f"{v}|{st.st_mtime_ns}|{st.st_size}|{SIZE[k][0]}"
                had = old.get(f"{p['id']}/{k}")
                if isinstance(had, list) and had[0] == sig and (box / had[1]).exists():
                    man[f"{p['id']}/{k}"] = had
                else:
                    jobs[p["id"], k] = (v, sig)
    if jobs:
        box.mkdir(parents=True, exist_ok=True)

        def do(job):
            (i, k), (src, sig) = job
            with contextlib.suppress(OSError):
                name = hashlib.md5(src.read_bytes() + k.encode()).hexdigest()[:12]  # 名字跟着内容走，同一张图名字就一样
                return f"{i}/{k}", [sig, next((f.name for f in box.glob(name + ".*")), "") or shrink(src, box, name, k)]
        with ThreadPoolExecutor(6) as pool:
            man.update(x for x in pool.map(do, jobs.items()) if x)
    if man != old:
        co.put(box / "src.json", json.dumps(man, ensure_ascii=False, indent=1))
        for f in box.iterdir():  # 换下来的小图留一小时，开着的页面还在用
            with contextlib.suppress(OSError):
                if f.name != "src.json" and f.name not in {x[1] for x in man.values()} and time.time() - f.stat().st_mtime > 3600:
                    f.unlink()
    mine = {p["id"]: bool(p.get("icon")) for p in ps}
    seen = set()
    for key, (_sig, f) in sorted(man.items(), key=lambda x: not mine[x[0].rsplit("/", 1)[0]]):  # 自己指定的先挑
        i, k = key.rsplit("/", 1)
        if k == "cover" or f not in seen:
            out[i][k] = "img/" + f
            seen.add(f)
    return out


def same_icon(p, others):
    """别的项目里谁已经在用同一张图做图标。"""
    f = pick(p)["icon"]
    if isinstance(f, Path):
        for q in others:
            g = pick(q)["icon"]
            if q["id"] != p["id"] and isinstance(g, Path) and g.stat().st_size == f.stat().st_size and g.read_bytes() == f.read_bytes():
                return q


def letter(p, own=""):
    """一个项目用哪个字，跟着看板的语言走。
    中文：名字里第一个汉字，名字没有汉字就看目标。别的语言：前两个词的首字母，名字不是字母开头就看编号。
    own 是项目自己写明的字或表情，写的是汉字时只在中文看板上用。"""
    n, zh = p["name"], lang.now == "zh"
    if own and (zh or not re.search(HAN, own)):
        return own
    if zh:
        for t in (n, p.get("goal") or ""):
            if c := re.search(HAN, re.sub(r"（[^）]*）|\([^)]*\)|[的一]", "", t)):  # 括号里多半是「暂名」这类备注；「一」单放着像一条横线
                return c[0]
    w = re.findall(r"[A-Za-z0-9]+", n if re.match(r"[A-Za-z]", n) or zh else p["id"])
    if not w:
        return next((c for c in n if c.isalnum()), n[:1])
    return w[0] if len(w) == 1 and w[0].isupper() and len(w[0]) < 4 else "".join(x[0] for x in w[:2]).upper()


def letters(ps, own):
    """没有图标时用什么：{项目: (字, 颜色)}。own 是各项目自己写明的字或表情。
    颜色按登记的先后轮着拿，字一样的一定拿到不同的颜色，新加项目不会让别人的变样。"""
    out, used = {}, set()
    for i, p in enumerate(ps):
        m = letter(p, own.get(p["id"]))
        every = ((m + str(k or ""), PAINTS[(i + j) % len(PAINTS)]) for k in itertools.chain([0], itertools.count(2)) for j in range(len(PAINTS)))
        out[p["id"]] = next(x for x in every if x not in used)
        used.add(out[p["id"]])
    return out


def paint(color):
    """一块渐变色。"""
    h, _l, s = colorsys.rgb_to_hls(*(int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    c = lambda h, l: "#" + "".join(f"{round(x * 255):02x}" for x in colorsys.hls_to_rgb(h % 1, l, min(s, .72)))
    return f"linear-gradient(125deg,{c(h, .4)},{c(h + .08, .26)})"
