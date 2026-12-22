// 画 app 图标：swift icon.swift 输出目录.iconset，再 iconutil -c icns
import Cocoa
let dir = CommandLine.arguments[1]
// 顶着公文包的像素小螃蟹。board.py 里有同一张，改了要一起改
let crab = [
    "......bbbbb......",
    ".RR...b...b...RR.",
    "RR..RBBBBBBBR..RR",
    "RR.RRBBBBBBBRR.RR",
    "RRRRRbGbbbGbRRRRR",
    ".RRR.BBBBBBB.RRR.",
    "..R.RRRRRRRRR.R..",
    "..RRRRRRRRRRRRR..",
    "...RRRERRRERRR...",
    ".RRRRRERRRERRRRR.",
    "R..RRRRRRRRRRR..R",
    ".RRRRRRRRRRRRRRR.",
    "R...RRRRRRRRR...R",
    "..RR.........RR..",
]
func rgb(_ v: Int) -> NSColor { NSColor(red: CGFloat(v >> 16) / 255, green: CGFloat(v >> 8 & 255) / 255, blue: CGFloat(v & 255) / 255, alpha: 1) }
let ink: [Character: NSColor] = ["R": rgb(0xff6a52), "E": rgb(0x1c1430), "B": rgb(0xa4622c), "b": rgb(0x5f3214), "G": rgb(0xffd873)]
for s in [16, 32, 128, 256, 512] { for k in [1, 2] {
    let n = CGFloat(s * k), r = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: s * k, pixelsHigh: s * k, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: r)
    let box = NSRect(x: n * 0.1, y: n * 0.1, width: n * 0.8, height: n * 0.8)
    NSGradient(starting: rgb(0x7b3fe0), ending: rgb(0x2666e8))!
        .draw(in: NSBezierPath(roundedRect: box, xRadius: n * 0.18, yRadius: n * 0.18), angle: -45)
    // 格子取整，边才利落；太小放不下就按比例缩
    let fit = box.width / 19, c = fit >= 1 ? floor(fit) : fit, w = c * 17, h = c * CGFloat(crab.count)
    let x0 = fit >= 1 ? ((n - w) / 2).rounded() : (n - w) / 2, y0 = fit >= 1 ? ((n + h) / 2).rounded() : (n + h) / 2
    for (y, row) in crab.enumerated() { for (x, k) in row.enumerated() { if let color = ink[k] {
        color.setFill()
        NSRect(x: x0 + CGFloat(x) * c, y: y0 - CGFloat(y + 1) * c, width: c, height: c).fill()
    } } }
    NSGraphicsContext.restoreGraphicsState()
    try! r.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: "\(dir)/icon_\(s)x\(s)\(k == 2 ? "@2x" : "").png"))
} }
