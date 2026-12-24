#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""app.py: 看板 app 背后的本机服务。平时由「螃蟹公司.app」带起来，窗口关了它就停。

只听 127.0.0.1。页面自己不改账本：用户点「提交」，这里逐条换成 co.py 命令去记。
代码更新后它自己换成新的，端口、口令和排队的请求都接着用，不用退出重开。
  --tied      跟着打开它的程序走，对方退出就停
  --demo      用账本的临时副本，端口 4791。AI 要试点按钮只能用这个，真看板只给用户点
  --sample    示例公司，端口 4792。内容都是编的。按 Ctrl+C 或关掉终端，数据就没了
  --open      起好以后用默认浏览器打开，给编不了看板 app 的电脑用
"""
import argparse
import atexit
import datetime as dt
import hashlib
import html
import json
import mimetypes
import os
import re
import secrets
import shutil
import signal
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ai  # noqa: E402
from lang import _, langs  # noqa: E402
MINE = ("app.py", "co.py", "ai.py", "words.py", "rulebook.py", "lang.py", "lang.en.json")  # 起动时读进来就一直用着的，变了要整个换
OPENABLE = {".md", ".txt", ".html", ".json", ".pdf", ".png", ".jpg", ".jpeg", ".webp", ".csv", ".gif", ".svg", ".mp4", ".mov", ".mp3", ".wav", ".m4a"}
BUNDLE = re.compile(r"\.[A-Za-z][A-Za-z0-9]*")  # 名字像「某某.app」的文件夹是程序，点了会跑起来，不开；「v3.0.2-截图」这样的只是文件夹
SYNC_EVERY = 300


def run(*args, **more):
    """在单独的进程里跑 co.py 或画页面：代码更新后马上用新的，出错也不会拖垮服务。
    去掉会话号，因为这是用户本人在点。"""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "CODEX_THREAD", "ANTIGRAVITY"))} | {"CO_APP": "1"} | more
    r = subprocess.run([sys.executable, "-B", *map(str, args)], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60, env=env)
    return r.returncode, r.stdout, r.stderr.strip()


def co_run(*args):
    code, out, err = run(HERE / "co.py", *args)
    return {"ok": code == 0, "msg": (err.lstrip("✋ ") if code else _("记下了"))}


def do(s, k, text):
    """页面上的一条答复 → 一条账本命令。认不出来的不猜。"""
    whole = text.strip()
    if re.fullmatch(r"N-[a-z]+", k) and whole:  # 点「新增」写的需求，原样记。放最前面：里面写什么都不当成别的命令
        return co_run("say", "--key", k, f"--text={whole}")
    if (m := re.fullmatch(r"R(set|new):(\S+)", k)) and whole:  # 「记忆」页上改的、加的规则
        return co_run("rule", "user", m[1], m[2], f"--text={whole}")
    if m := re.fullmatch(r"R(on|off|pass|ask):(.+)", k):
        return co_run("rule", "user", m[1], m[2])
    if k == "learn":
        return co_run("rule", "user", "learn", "on" if re.match("打开|Turn on", text) else "off")
    text, more = text.partition("｜")[::2]  # 竖线后面是用户补的一句话
    more = re.sub(r"\s+", " ", more).strip()[:200]
    quote = "--quote=" + _("看板上点的：{}", text) + (f"｜{more}" if more else "")
    if k == "cap" and (m := re.fullmatch(r"(?:停线调到|Set the stop line to) (\d{1,3})%", text)):
        return co_run("config", "cap", m[1], quote)
    if k == "lang" and (code := next((c for c, n in langs().items() if text.endswith(n)), "")):
        return co_run("config", "lang", code, quote)
    turn = re.search(r"(打开|关掉)自动运行$|^Turn (on|off) auto-run", text)
    turn = turn and ("on" if turn[1] == "打开" or turn[2] == "on" else "off")
    if k == "auto" and turn:
        return co_run("config", "autopilot", turn, quote)
    pid = k[2:]
    if k.startswith("P-") and pid in s["projects"] and turn:
        return co_run("project", "set", pid, "--as", "partner", "--auto", turn, quote)
    if k.startswith("H-") and (to := next((x for x, n in ai.NAMES.items() if text.endswith(" " + n)), "")):
        return co_run("give", pid, "--as", "partner", "--to", to, quote)
    if m := re.fullmatch(r"K([-+])(.+)@([^@]+)", k):
        return co_run("skill", "use" if m[1] == "+" else "stop", m[2], "--as", "partner", "--at", m[3])
    if m := re.fullmatch(r"K([01]):(.+)", k):
        return co_run("skill", "on" if m[1] == "1" else "off", m[2])
    if m := re.fullmatch(r"(A\d+)(?: (?:选|pick) (\d+))?(?:：|: )(.+)", text, re.S):
        ask = s["asks"].get(m[1])
        if m[1] != k or not ask or ask["state"] != "open":
            return {"ok": False, "msg": _("这条已经处理过了")}
        if m[2] and ask["options"][int(m[2]) - 1:int(m[2])] != [m[3]]:
            return {"ok": False, "msg": _("这条的选项变了，看一眼再选")}
        if not m[2] and m[3] != _("办好了"):  # 没点选项，只写了字：不猜是哪个意思，交给合伙人
            return {**co_run("say", "--key", k, "--text=" + "，".join(filter(None, (m[3], more)))), "relay": True}
        return co_run("ask", "answer", k, *(["--pick", m[2]] if m[2] else []), quote)
    if re.fullmatch(r"Q-A\d+", k) and whole:  # 卡片上的提问，原样记
        return {**co_run("say", "--key", k, f"--text={whole}"), "asked": True}
    if k[:2] in ("S-", "L-") and pid in s["projects"]:
        return {**co_run("say", "--key", k, f"--text={text}" + ("｜" + more.replace("：", "，").replace(": ", ", ") if more else "")), "relay": True}
    return {"ok": False, "msg": _("没看懂这条")}


def ear(co, s, k):
    """这条话现在有谁在听：lead 是负责这件事的对话，partner 是合伙人，空的是没人在听。"""
    a = s["asks"].get(k[2:] if k.startswith("Q-") else k, {})
    try:
        who = co.ear_of(s, a.get("project") or (k[2:] if k[:2] in ("S-", "L-") else ""), a.get("by", ""))
    except OSError:
        return ""
    return who and ("partner" if who == "partner" else "lead")


def mine():
    """自己这份代码的样子，变了就是更新了。"""
    return "-".join(str(f.stat().st_mtime_ns) if (f := HERE / x).exists() else "0" for x in MINE)


class Site:
    def __init__(self, co, port, token=""):
        self.co, self.port, self.token = co, port, token or secrets.token_urlsafe(24)
        self.born, self.work, self.renew = mine(), threading.Lock(), False
        self.links, self.seen, self.synced, self.cache = set(), time.time(), 0, (None, "")
        self.media = {}  # 卡片上附的图、视频：网址里的名字 → 本机文件。只有画在页面上的才给看

    def page(self):
        mark = "see" + secrets.token_hex(12)  # 页面自己画的图和视频才带这个记号；文字里写的地址换不到文件
        code, html, err = run(__file__, "--render", CO_SEE=mark)
        if code:
            raise RuntimeError(err[-800:])
        self.links |= {unquote(x) for x in re.findall(r'file://([^"\\]+)', html)}
        html = re.sub(mark + r':([^"\\#]+)', lambda m: f"/see/{self.lend(unquote(m[1]))}", html)
        nonce = secrets.token_urlsafe(12)
        html = html.replace('<meta name="app" content="">', f'<meta name="app" content="{self.token}">', 1).replace("<script>", f'<script nonce="{nonce}">', 1)
        return html, nonce

    def lend(self, path):
        """给这个文件一个别人猜不到的名字。文件换了，名字也换，页面不会拿旧的顶。"""
        p = Path(path)
        try:
            stamp = p.stat().st_mtime_ns
        except OSError:
            stamp = 0
        name = hashlib.sha256(f"{self.token}{path}{stamp}".encode()).hexdigest()[:24] + p.suffix.lower()
        self.media[name] = path
        return name

    def version(self):
        """账本、进度或看板代码变了，这个值就变。进度文件只看内容，不看它几点读的。"""
        c, stamp = self.co, lambda p: p.stat().st_mtime_ns if p.exists() else 0
        if self.cache[0] != stamp(c.SYNC):
            try:
                d = json.loads(c.SYNC.read_text("utf-8"))
            except (OSError, ValueError):
                d = {}
            d.pop("_t", None)
            self.cache = (stamp(c.SYNC), hashlib.md5(json.dumps(d, sort_keys=True).encode()).hexdigest()[:10])
        return "-".join(map(str, (dt.date.today(), stamp(c.STATE), self.cache[1], stamp(HERE / "board.py"), stamp(HERE / "co.py"), stamp(HERE / "looks.py"), self.born)))

    def keep_fresh(self):
        """有人开着看板时，每 5 分钟读一次各项目的进度（只读）。"""
        while True:
            if time.time() - self.seen < 60 and time.time() - self.synced > SYNC_EVERY:
                self.synced = time.time()
                try:
                    run(HERE / "co.py", "sync")
                except (OSError, subprocess.SubprocessError):
                    pass
            time.sleep(2)

    def follow(self, srv):
        """代码更新了就停下来换成新的。改到一半的不换：要连着两次看都一样，而且能画出页面。"""
        last = bad = self.born
        while True:
            time.sleep(1)
            now = mine()
            if now == last and now not in (self.born, bad):
                try:
                    self.renew = run(__file__, "--render")[0] == 0 and mine() == now
                except (OSError, subprocess.SubprocessError):
                    pass
                if self.renew:
                    return srv.shutdown()
                bad = now
            last = now

    def open(self, path):
        p = Path(path)
        if path not in self.links or not p.exists() or not (p.suffix.lower() in OPENABLE or p.is_dir() and not BUNDLE.fullmatch(p.suffix)):
            return {"ok": False, "msg": _("打不开这个文件")}
        subprocess.run(["/usr/bin/open", str(p)], timeout=20)
        return {"ok": True}


class Handler(BaseHTTPRequestHandler):
    site = None

    def log_message(self, *a):
        pass

    def send(self, code, body, kind="application/json", nonce="", keep="no-store"):
        b = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)).encode()
        self.send_response(code)
        for k, v in {"Content-Type": kind if isinstance(body, bytes) else kind + "; charset=utf-8", "Content-Length": len(b), "Cache-Control": keep, "X-Frame-Options": "DENY",
                     "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                     "Content-Security-Policy": f"default-src 'none'; script-src 'nonce-{nonce or 'x'}'; style-src 'unsafe-inline'; img-src 'self' data:; media-src 'self'; connect-src 'self'; "
                                                "frame-ancestors 'none'; base-uri 'none'; form-action 'none'"}.items():
            self.send_header(k, str(v))
        self.end_headers()
        self.wfile.write(b)

    def mine(self):
        """别的网站把域名指到本机也进不来。"""
        if self.headers.get("Host") in (f"127.0.0.1:{self.site.port}", f"localhost:{self.site.port}"):
            return True
        self.send(403, {"msg": _("只在本机用")})

    def do_GET(self):
        if not self.mine():
            return
        path = self.path.split("?")[0]
        if path == "/ping":
            return self.send(200, {"app": self.site.co.SKILL, "home": str(self.site.co.HOME)})
        self.site.seen = time.time()
        if path == "/v":
            return self.send(200, {"v": self.site.version()})
        if m := re.fullmatch(r"/(img/[0-9a-f]{12}\.(png|jpe?g|webp|svg))", path):  # 项目的图标和封面，名字跟着内容变，可以一直缓存
            try:
                return self.send(200, (self.site.co.BOARD.parent / m[1]).read_bytes(), "image/" + {"jpg": "jpeg", "svg": "svg+xml"}.get(m[2], m[2]), keep="private, max-age=31536000, immutable")
            except OSError:
                return self.send(404, {"msg": _("没有这张图")})
        if path.startswith("/see/"):
            return self.see(self.site.media.get(path[5:]))
        if path != "/":
            return self.send(404, {"msg": _("没有这一页")})
        try:
            with self.site.work:
                page, nonce = self.site.page()
            self.send(200, page, "text/html", nonce)
        except (RuntimeError, OSError, subprocess.SubprocessError) as e:
            # 多半是看板代码正改到一半，过几秒自己再试
            self.send(500, f'<meta charset="utf-8"><meta http-equiv="refresh" content="3"><title>{_("螃蟹公司")}</title><pre style="padding:60px 30px;white-space:pre-wrap">{_("看板没画出来，3 秒后再试：")}\n{html.escape(str(e))}</pre>', "text/html")

    def see(self, path):
        """卡片上附的图和视频。视频要能跳着放，浏览器会一段一段地要。"""
        try:
            if not self.site.co.viewable(path or ""):  # 页面画好以后换过的，也不给
                raise FileNotFoundError
            f = open(path, "rb")
        except OSError:
            return self.send(404, {"msg": _("没有这个文件：{}", path or "")})
        with f:
            size = f.seek(0, 2)
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
            a, z = 0, size - 1
            if m and (m[1] or m[2]):
                a, z = (int(m[1]), min(int(m[2] or size - 1), size - 1)) if m[1] else (max(size - int(m[2]), 0), size - 1)
            else:
                m = None
            if m and a > z:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                return self.end_headers()
            self.send_response(206 if m else 200)
            for k, v in {"Content-Type": mimetypes.guess_type(path)[0] or "application/octet-stream", "Content-Length": z - a + 1, "Accept-Ranges": "bytes", "Cache-Control": "private, max-age=3600",
                         "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'",
                         **({"Content-Range": f"bytes {a}-{z}/{size}"} if m else {})}.items():
                self.send_header(k, str(v))
            self.end_headers()
            f.seek(a)
            left = z - a + 1
            try:
                while left > 0 and (b := f.read(min(left, 1 << 18))):
                    self.wfile.write(b)
                    left -= len(b)
            except (BrokenPipeError, ConnectionResetError):  # 拖进度条时浏览器会半路不要了
                self.close_connection = True

    def do_POST(self):
        if not self.mine():
            return
        # 页面里的口令别的网站读不到，所以别的网站没法替用户点
        if not secrets.compare_digest(self.headers.get("X-Co") or "", self.site.token):
            return self.send(403, {"msg": _("页面旧了，刷新一下")})
        n = int(self.headers.get("Content-Length") or 0)
        try:
            d = json.loads(self.rfile.read(n)) if 0 < n < 100_000 else None
        except ValueError:
            d = None
        if not isinstance(d, dict) or not all(isinstance(v, str) and len(v) < 2000 for v in d.values()):
            return self.send(400, {"msg": _("没看懂")})
        if self.path == "/open":
            return self.send(200, self.site.open(d.get("path", "")))
        if self.path == "/do":
            with self.site.work:
                s = self.site.co.load()
                return self.send(200, {k: {**do(self.site.co.load(), k, v), "ear": ear(self.site.co, s, k)} for k, v in d.items()})
        self.send(404, {"msg": _("没有这个")})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64  # 一页上好几张图和视频一起来要，默认只排 5 个，多了会被直接断开

    def __init__(self, addr, handler, fd=None):
        """fd 是换代码前留下来的门：接着用，这段时间里来的请求在门口排队，不会扑空。"""
        super().__init__(addr, handler, bind_and_activate=fd is None)
        if fd is not None:
            self.socket.close()
            self.socket = socket.socket(fileno=fd)
            self.socket.listen(self.request_queue_size)  # 旧代码开的门可能排得短
            self.server_address = self.socket.getsockname()
            self.server_name, self.server_port = self.server_address[:2]

    def server_bind(self):
        """自带的写法会反查本机域名，有的 Mac 上要等几十秒。这里用不到那个名字，跳过。"""
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def already(port, home):
    """这个端口上是不是已经开着同一本账的看板。"""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/ping", timeout=1) as r:
            return json.loads(r.read()).get("home") == str(home)
    except (OSError, ValueError, AttributeError):
        return False


def scratch(name):
    """临时账本的文件夹。按 Ctrl+C、关掉终端、被别的程序停掉，都会删干净。"""
    tmp = tempfile.mkdtemp(prefix=name)
    atexit.register(shutil.rmtree, tmp, ignore_errors=True)
    for x in (getattr(signal, k, None) for k in ("SIGTERM", "SIGHUP")):
        if x and signal.getsignal(x) == signal.SIG_DFL:  # 用 nohup 开的，关终端时照样留着
            signal.signal(x, lambda *_: sys.exit())
    return tmp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int)
    ap.add_argument("--lang", choices=langs(), help="示例公司用哪种语言")
    for x in ("tied", "demo", "sample", "open", "render", "no-sync"):
        ap.add_argument("--" + x, action="store_true")
    a = ap.parse_args()
    if a.render:
        import board
        import co
        s = co.load()
        return print(board.render(s, co.load_sync(), co.read_events(400), co.usage_plan(s)))
    tmp = None
    if a.sample:
        tmp = scratch("co-sample-")
        os.environ["CO_HOME"], os.environ["CO_NO_FILES"] = tmp, "1"  # 演示里点什么都不动真的文件夹
        import sample
        sample.fill(a.lang or "zh")
        os.environ["CO_SKILLS"] = str(sample.co.HOME / "skills")
        a.no_sync = True
    if a.demo:
        import co as real
        tmp = scratch("co-demo-")
        for f in (real.STATE, real.SYNC, real.EVENTS):
            if f.exists():
                shutil.copy2(f, tmp)
        os.environ["CO_HOME"], os.environ["CO_NO_FILES"] = tmp, "1"  # 演示里点什么都不动真的文件夹
        del sys.modules["co"]
    import co
    try:
        co.lost()
    except co.Stop as e:
        raise SystemExit(str(e))
    port = a.port if a.port is not None else 4791 if a.demo else 4792 if a.sample else 4780
    fd, _sep, token = os.environ.pop("CO_DOOR", "").partition(":")
    if port and not fd and already(port, co.HOME):
        return print(f"READY http://127.0.0.1:{port}/", flush=True)
    for q in (port, port + 1, port + 2, 0):
        try:
            srv = Server(("127.0.0.1", q), Handler, int(fd) if fd else None)
            break
        except OSError:
            continue
    Handler.site = site = Site(co, srv.server_address[1], token)
    if os.name == "posix" and not tmp:
        threading.Thread(target=site.follow, args=(srv,), daemon=True).start()
    if not a.no_sync:
        threading.Thread(target=site.keep_fresh, daemon=True).start()
    if a.tied:
        threading.Thread(target=lambda: (sys.stdin.buffer.read(), srv.shutdown()), daemon=True).start()
    print(f"READY http://127.0.0.1:{site.port}/", flush=True)
    if a.open and not fd:
        import webbrowser
        webbrowser.open(f"http://127.0.0.1:{site.port}/")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    if site.renew:
        site.work.acquire()  # 等手上这件办完
        os.set_inheritable(srv.fileno(), True)
        os.environ["CO_DOOR"] = f"{srv.fileno()}:{site.token}"
        os.execv(sys.executable, [sys.executable, "-B", *sys.argv])


if __name__ == "__main__":
    main()
