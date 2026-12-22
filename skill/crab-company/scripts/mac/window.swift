// 螃蟹公司.app：一个只装看板的窗口。打开时带起 app.py，窗口关了就一起停。
// 用哪个 python、哪份 app.py 写在 Info.plist 里，由 co.py app 编译时填。
import Cocoa
import WebKit

final class App: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate {
    var win: NSWindow!
    var web: WKWebView!
    let server = Process(), hold = Pipe(), out = Pipe(), err = Pipe()

    func applicationDidFinishLaunching(_ n: Notification) {
        menu()
        let c = WKWebViewConfiguration()
        c.userContentController.addUserScript(WKUserScript(source: "document.documentElement.classList.add('native')", injectionTime: .atDocumentStart, forMainFrameOnly: true))
        web = WKWebView(frame: .zero, configuration: c)
        web.navigationDelegate = self
        web.uiDelegate = self
        win = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1240, height: 860),
                       styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView], backing: .buffered, defer: false)
        win.title = "螃蟹公司"
        win.titleVisibility = .hidden
        win.titlebarAppearsTransparent = true
        win.isReleasedWhenClosed = false
        win.minSize = NSSize(width: 940, height: 620)
        win.contentView = web
        win.center()
        win.setFrameAutosaveName("board")
        win.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        start()
    }

    func start() {
        let info = Bundle.main.infoDictionary ?? [:]
        guard let py = info["CoPython"] as? String, let script = info["CoScript"] as? String else { return fail("这个 app 没编译完整，在对话里让合伙人重新装一次。") }
        server.executableURL = URL(fileURLWithPath: py)
        server.arguments = ["-B", script, "--tied"]
        server.standardInput = hold
        server.standardOutput = out
        server.standardError = err
        do { try server.run() } catch { return fail("没能启动本机服务：\(error.localizedDescription)") }
        DispatchQueue.global().async { [self] in
            var text = ""
            while !text.contains("\n") {
                let d = out.fileHandleForReading.availableData
                if d.isEmpty { break }
                text += String(decoding: d, as: UTF8.self)
            }
            let url = text.split(separator: "\n").first { $0.hasPrefix("READY ") }.flatMap { URL(string: String($0.dropFirst(6))) }
            let why = url == nil ? String(decoding: err.fileHandleForReading.availableData, as: UTF8.self) : ""
            DispatchQueue.main.async { if let url { self.web.load(URLRequest(url: url)) } else { self.fail("本机服务没起来。\n" + why.suffix(600)) } }
        }
    }

    func fail(_ why: String) {
        let safe = why.replacingOccurrences(of: "&", with: "&amp;").replacingOccurrences(of: "<", with: "&lt;")
        web.loadHTMLString("<meta charset=utf-8><body style='font:15px/1.7 -apple-system;padding:70px 40px;white-space:pre-wrap;color-scheme:light dark'><b>看板没打开</b>\n\(safe)", baseURL: nil)
    }

    // 看板以外的链接交给系统：网页去默认浏览器，「去对话」回 Claude
    func leave(_ u: URL?) {
        if let u, ["http", "https", "claude"].contains(u.scheme ?? "") { NSWorkspace.shared.open(u) }
    }
    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler done: @escaping (WKNavigationActionPolicy) -> Void) {
        let u = a.request.url
        if u?.host == "127.0.0.1" || u?.scheme == "about" { return done(.allow) }
        leave(u)
        done(.cancel)
    }
    func webView(_ w: WKWebView, createWebViewWith c: WKWebViewConfiguration, for a: WKNavigationAction, windowFeatures f: WKWindowFeatures) -> WKWebView? {
        leave(a.request.url)
        return nil
    }
    func webViewWebContentProcessDidTerminate(_ w: WKWebView) { w.reload() }

    func applicationShouldTerminateAfterLastWindowClosed(_ s: NSApplication) -> Bool { true }
    func applicationWillTerminate(_ n: Notification) {
        try? hold.fileHandleForWriting.close()
        if server.isRunning { server.terminate() }
    }

    func menu() {
        let bar = NSMenu()
        func add(_ title: String, _ items: [(String, Selector, String)]) {
            let m = NSMenu(title: title), i = NSMenuItem()
            for (t, s, k) in items { t == "-" ? m.addItem(.separator()) : m.addItem(NSMenuItem(title: t, action: s, keyEquivalent: k)) }
            i.submenu = m
            bar.addItem(i)
        }
        let none = #selector(NSObject.description as () -> String)
        add("螃蟹公司", [("隐藏", #selector(NSApplication.hide(_:)), "h"), ("-", none, ""), ("退出", #selector(NSApplication.terminate(_:)), "q")])
        add("编辑", [("剪切", #selector(NSText.cut(_:)), "x"), ("复制", #selector(NSText.copy(_:)), "c"), ("粘贴", #selector(NSText.paste(_:)), "v"), ("全选", #selector(NSText.selectAll(_:)), "a")])
        add("显示", [("重新载入", #selector(WKWebView.reload(_:)), "r")])
        add("窗口", [("最小化", #selector(NSWindow.performMiniaturize(_:)), "m"), ("关闭", #selector(NSWindow.performClose(_:)), "w")])
        NSApp.mainMenu = bar
    }
}

let app = NSApplication.shared, me = App()
app.delegate = me
app.setActivationPolicy(.regular)
app.run()
