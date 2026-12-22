# -*- coding: utf-8 -*-
"""wrapup.py: 项目结束后收拾它的文件夹：打包源码、移到废纸篓、解压回来。
不碰账本。从不直接删文件：移走只有「废纸篓」一条路，移不了就报错，原样留着。"""
import os
import shutil
import stat
import subprocess
import sys
import unicodedata
import zipfile
from pathlib import Path

from lang import _

BIG = 20 << 20   # git 忽略的文件，超过这么大就不带：多半是成片、中间产物
HIST = 100 << 20  # 提交历史不超过这么大就一起带
JUNK = {"node_modules", ".venv", "venv", "__pycache__", ".next", ".nuxt", ".turbo", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".gradle", "DerivedData", "Pods"}  # 能重新装、重新生成的
OURS = {"Desktop", "Documents", "Downloads", "Library", "Movies", "Music", "Pictures", "Public", "Applications"}


class Bad(Exception):
    pass


def human(n):
    for u in ("B", "KB", "MB"):
        if n < 1000:
            return f"{n:.0f} {u}"
        n /= 1000
    return f"{n:.1f} GB"


def git(d, *a):
    try:
        r = subprocess.run(["git", "-C", str(d), *a], capture_output=True, timeout=90)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.decode("utf-8", "surrogateescape") if r.returncode == 0 else None


def weigh(d):
    n = 0
    for root, _dirs, names in os.walk(d):
        for x in names:
            try:
                n += os.lstat(os.path.join(root, x)).st_size
            except OSError:
                pass
    return n


def unsafe(d, keep):
    """这个文件夹能不能整个移走。能就返回空，不能就说为什么。keep：[(名字, 路径)]，里面不能有它们。"""
    if d.is_symlink():
        return _("它只是个替身，真正的文件夹在 {}", os.path.realpath(d))
    r, home = d.resolve(), Path.home().resolve()
    if r in (home, *home.parents) or r.parent == home and r.name in OURS:
        return _("这是系统的文件夹，不是一个项目的")
    for name, x in keep:
        x = Path(x).expanduser().resolve()
        if r in (x, *x.parents):
            return _("{}也在里面", name)
    out = [x[9:] for x in (git(r, "worktree", "list", "--porcelain") or "").splitlines() if x.startswith("worktree ")] if (r / ".git").exists() else []
    if far := [x for x in out if Path(x).exists() and r not in (Path(x).resolve(), *Path(x).resolve().parents)]:
        return _("它还有工作副本在别处，先处理掉：{}", _("、").join(far))
    return ""


def files(d, extra=(), skip=()):
    """分成要带的和不带的：([(相对路径, 大小, 改动时间)], [(相对路径, 大小)])。
    git 管着的全带；没管着的也带，只有太大的忽略文件、装得回来的依赖和太大的提交历史不带。extra 点名要带，skip 点名不带。"""
    flat = lambda x: unicodedata.normalize("NFC", x)
    names = lambda *a: {flat(x) for x in (git(d, "ls-files", "-z", *a) or "").split("\0") if x}
    ours, off, take, left = names(), names("-o", "-i", "--exclude-standard"), [], []
    among = lambda rel, xs: any(rel == x or rel.startswith(x + "/") for x in xs)
    want, drop = lambda rel: among(rel, extra), lambda rel: among(rel, skip)
    fail = lambda e: (_ for _ in ()).throw(e)  # 读不了的文件夹不能当它是空的
    for root, dirs, fs in os.walk(d, onerror=fail):
        at = lambda x: os.path.relpath(os.path.join(root, x), d)
        for x in dirs[:]:
            rel, full = at(x), os.path.join(root, x)
            if os.path.islink(full):
                dirs.remove(x)
                fs.append(x)
            elif drop(rel):
                dirs.remove(x)
                left.append((rel, weigh(full)))
            elif rel == ".git" and not want(rel) and (n := weigh(full)) > HIST or x in JUNK and not want(rel) and not any(o.startswith(flat(rel) + "/") for o in ours):
                dirs.remove(x)
                left.append((rel, n if rel == ".git" else weigh(full)))
        for x in fs:
            rel, st = at(x), os.lstat(os.path.join(root, x))
            if x == ".DS_Store" or not (stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode)):
                continue
            if drop(rel) or st.st_size > BIG and flat(rel) in off and not want(rel):
                left.append((rel, st.st_size))
            else:
                take.append((rel, st.st_size, st.st_mtime_ns))
    return take, sorted(left, key=lambda x: -x[1])


def pack(d, out, head, extra=(), skip=()):
    """打成一个 zip，读一遍确认没坏、没漏才算数。返回登记用的几个数。"""
    extra, skip = [os.path.normpath(x) for x in extra], [os.path.normpath(x) for x in skip]
    if miss := [x for x in extra + skip if os.path.isabs(x) or x.startswith("..") or not (d / x).exists()]:
        raise Bad(_("项目文件夹里没有：{}", _("、").join(miss)))
    take, left = files(d, extra, skip)
    if not take:
        raise Bad(_("里面没有能打包的文件"))
    out.parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(out.parent).free < sum(n for _r, n, _m in take) + (1 << 30):
        raise Bad(_("磁盘空间不够"))
    note = [*head, "", _("解压出来就是原来的文件夹 {}。", d.name)]
    if left:
        note += ["", _("没有带上的（太大的产物、装得回来的依赖、点名不带的），一共 {}：", human(sum(n for _r, n in left)))] + [f"  {human(n):>9}  {r}" for r, n in left]
    if any(r == ".git" for r, _n in left):
        note += ["", _("提交历史太大没带，只留清单："), (git(d, "log", "--all", "--format=%h %cs %s") or "").strip()]
    tmp = out.with_name(out.name + ".part")
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
            z.writestr(_("归档说明.txt"), "\n".join(note) + "\n")
            for rel, _n, _m in take:
                f, name = d / rel, f"{d.name}/{rel}"
                if f.is_symlink():
                    i = zipfile.ZipInfo(name)
                    i.create_system, i.external_attr = 3, (stat.S_IFLNK | 0o777) << 16
                    z.writestr(i, os.readlink(f))
                else:
                    z.write(f, name)
        with zipfile.ZipFile(tmp) as z:
            got = {i.filename: i.file_size for i in z.infolist()}
            bad = z.testzip()
        if bad or len(got) != len(take) + 1:
            raise Bad(_("打出来的包不完整"))
        for rel, n, m in take:
            st = os.lstat(d / rel)
            if (st.st_size, st.st_mtime_ns) != (n, m) or not stat.S_ISLNK(st.st_mode) and got.get(f"{d.name}/{rel}") != n:
                raise Bad(_("打包的时候 {} 还在变，等它停下来再来", rel))
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)
    return {"file": str(out), "size": out.stat().st_size, "n": len(take), "left": left[:20], "left_size": sum(n for _r, n in left)}


def unpack(f, to):
    """把包里的文件夹解到 to。to 不能已经有东西。"""
    if to.exists():
        raise Bad(_("{} 已经有东西了", to))
    tmp = to.with_name(to.name + ".part")
    if tmp.exists():
        raise Bad(_("{} 已经有东西了", tmp))
    tmp.mkdir(parents=True)
    with zipfile.ZipFile(f) as z:
        for i in z.infolist():
            mode = i.external_attr >> 16
            if "/" not in i.filename:
                continue  # 归档说明
            if stat.S_ISLNK(mode):
                p = tmp / i.filename
                p.parent.mkdir(parents=True, exist_ok=True)
                os.symlink(z.read(i).decode(), p)
            else:
                p = z.extract(i, tmp)
                if mode & 0o777:
                    os.chmod(p, mode & 0o777)
    inner = next(x for x in tmp.iterdir() if x.is_dir())
    os.replace(inner, to)
    tmp.rmdir()


def trash(p):
    """移到废纸篓，用户随时能放回来。清空由用户自己做。"""
    mac = sys.platform == "darwin"
    try:
        if mac and Path("/usr/bin/trash").exists() or not mac and shutil.which("gio"):
            r = subprocess.run(["/usr/bin/trash", str(p)] if mac else ["gio", "trash", str(p)], capture_output=True, text=True, timeout=600)
            why = r.stderr.strip() if r.returncode else ""
        elif mac:
            to, n = Path.home() / ".Trash" / p.name, 1
            while to.exists():
                n += 1
                to = to.with_name(f"{p.name} {n}")
            os.rename(p, to)
            why = ""
        else:
            why = _("这台电脑没有能用的废纸篓")
    except (OSError, subprocess.TimeoutExpired) as e:
        why = str(e)
    if why or os.path.lexists(p):
        raise Bad(_("移不到废纸篓：{}", why or p))
