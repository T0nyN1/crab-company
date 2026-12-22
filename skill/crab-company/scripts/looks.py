# -*- coding: utf-8 -*-
"""looks.py: 每个项目的图标和封面，看板用它们让人一眼认出是哪个项目。

项目自己指定的优先（project set --icon / --cover）；没指定就在项目文件夹里找现成的；都没有，图标用名字里的字，封面用一块颜色。
原图不动。大图缩小后放在看板旁边的 img/ 里，原图没变就不重做。
"""
import colorsys
import contextlib
import hashlib
import json
import re
import shutil
import subprocess
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import co
from lang import _

KINDS = (".png", ".jpg", ".jpeg", ".webp", ".svg")
WHERE = ("", "release", "public", "assets", "static", "build", "docs", "docs/images")
NAMES = {"icon": r"(?<![a-z])(icon|logo|favicon|图标)(?![a-z])", "cover": r"(?<![a-z])(cover|banner|poster|封面|头图)(?![a-z])"}
SIZE = {"icon": (192, 60_000), "cover": (800, 160_000)}  # 缩到多大；原图不到这么多字节就直接用
COLOR = r"#[0-9a-fA-F]{6}"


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
    man = {}
    for p in ps:
        out[p["id"]] = {"icon": None, "cover": None}
        if p.get("dir") and co.fenced(home(p)):  # 这时候不能碰那个文件夹，用上次做好的
            got = {k: old.get(f"{p['id']}/{k}") for k in NAMES}
            man.update({f"{p['id']}/{k}": v for k, v in got.items() if v})
            out[p["id"]] = {k: "img/" + v if v else p.get(k) if p.get(k) and not Path(p[k]).suffix and p[k] != "none" else None for k, v in got.items()}
            continue
        for k, v in pick(p).items():
            if not isinstance(v, Path):
                out[p["id"]][k] = v
                continue
            with contextlib.suppress(OSError):
                st = v.stat()
                name = hashlib.md5(f"{v}|{st.st_mtime_ns}|{st.st_size}|{SIZE[k]}".encode()).hexdigest()[:12]
                had = old.get(f"{p['id']}/{k}", "")
                if had.startswith(name) and (box / had).exists():
                    man[f"{p['id']}/{k}"] = had
                else:
                    jobs[p["id"], k] = (v, name)
    if jobs:
        box.mkdir(parents=True, exist_ok=True)

        def do(job):
            (i, k), (src, name) = job
            with contextlib.suppress(OSError):
                return f"{i}/{k}", shrink(src, box, name, k)
        with ThreadPoolExecutor(6) as pool:
            man.update(x for x in pool.map(do, jobs.items()) if x)
    if man != old:
        co.put(box / "src.json", json.dumps(man, ensure_ascii=False, indent=1))
        for f in box.iterdir():  # 换下来的小图留一小时，开着的页面还在用
            with contextlib.suppress(OSError):
                if f.name != "src.json" and f.name not in man.values() and time.time() - f.stat().st_mtime > 3600:
                    f.unlink()
    for key, f in man.items():
        i, k = key.rsplit("/", 1)
        out[i][k] = "img/" + f
    return out


def marks(ps):
    """没有图标的项目用哪个字：拼写文字取前两个词的首字母，中文取头一个和别的项目不一样的字。"""
    out, names = {}, [p["name"] for p in ps]
    for p in ps:
        n = p["name"]
        w = re.findall(r"[A-Za-z0-9]+", n) if re.match(r"[A-Za-z]", n) else []
        same = [x for x in names if x != n and x[:1] == n[:1]]
        c = next((c for i, c in enumerate(n) if c.isalnum() and c != "的" and all(x[i:i + 1] != c for x in same)), "")
        out[p["id"]] = ((w[0] if len(w) == 1 and w[0].isupper() and len(w[0]) < 4 else "".join(x[0] for x in w[:2]).upper()) if w
                        else c or next((c for c in n if c.isalnum()), n[:1]))
    return out


def paint(color, seed=""):
    """一块渐变色。seed 让同一个部门的项目颜色也有差别。"""
    h, _l, s = colorsys.rgb_to_hls(*(int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    h += (zlib.crc32(seed.encode()) % 7 - 3) * 12 / 360 if seed else 0
    c = lambda h, l: "#" + "".join(f"{round(x * 255):02x}" for x in colorsys.hls_to_rgb(h % 1, l, min(s, .72)))
    return f"linear-gradient(125deg,{c(h, .4)},{c(h + .08, .26)})"
