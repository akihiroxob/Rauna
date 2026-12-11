import AppKit
import zlib

let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
let source = root.appendingPathComponent("handover_from_gpt/rauna_codex_handover/svg")
let output = root.appendingPathComponent("simulator/assets/ui")
let size = 466

func readSvg(_ name: String) throws -> String {
    try String(contentsOf: source.appendingPathComponent(name + ".svg"), encoding: .utf8)
}

func writePreview(_ name: String, svg: String) throws {
    var rect = NSRect(x: 0, y: 0, width: size, height: size)
    let colorSpace = CGColorSpace(name: CGColorSpace.sRGB)!
    guard let image = NSImage(data: Data(svg.utf8))?.cgImage(
        forProposedRect: &rect, context: nil, hints: nil
    ), image.width == size, image.height == size,
    let bitmap = CGContext(
        data: nil, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size * 4,
        space: colorSpace,
        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue
    ), let pixels = bitmap.data?.assumingMemoryBound(to: UInt8.self) else {
        throw CocoaError(.fileReadCorruptFile)
    }

    bitmap.setFillColor(CGColor(gray: 0, alpha: 1))
    bitmap.fill(rect)
    bitmap.draw(image, in: rect)

    var rgb565 = [UInt8]()
    rgb565.reserveCapacity(size * size * 2)
    for i in stride(from: 0, to: size * size * 4, by: 4) {
        let red = UInt16(pixels[i] >> 3)
        let green = UInt16(pixels[i + 1] >> 2)
        let blue = UInt16(pixels[i + 2] >> 3)
        let pixel = (red << 11) | (green << 5) | blue
        rgb565.append(UInt8(truncatingIfNeeded: pixel))
        rgb565.append(UInt8(pixel >> 8))
    }
    var length = compressBound(UInt(rgb565.count))
    var bytes = [UInt8](repeating: 0, count: Int(length))
    let status = compress2(&bytes, &length, rgb565, UInt(rgb565.count), Z_BEST_COMPRESSION)
    guard status == Z_OK else { throw CocoaError(.fileWriteUnknown) }
    try Data(bytes.prefix(Int(length))).write(
        to: output.appendingPathComponent(name + ".rgb565.zlib"), options: .atomic
    )
}

let clock = try readSvg("clock")
guard let frameStart = clock.range(of: "<defs>")?.lowerBound,
      let frameEnd = clock.range(of: #"<g font-family="sans-serif">"#)?.lowerBound else {
    throw CocoaError(.fileReadCorruptFile)
}
let frame = clock[frameStart..<frameEnd]

func rootScreen(title: String, content: String) -> String {
    """
    <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="466" height="466" viewBox="0 0 466 466">
    \(frame)
    <g font-family="sans-serif" fill="#eddfb9">
        <text x="233" y="75" text-anchor="middle" font-size="24">\(title)</text>
        <path d="M128 92 H338" stroke="#baa77e" stroke-width=".7"/>
        \(content)
    </g>
    </svg>
    """
}

// These rectangles and the shared Setting hit areas use the same 466px coordinates.
let settings = zip([130, 183, 236, 289], ["Wi-Fi", "明るさ", "音量", "本体情報"]).map { y, label in
    """
    <rect x="98" y="\(y)" width="270" height="41" rx="9" fill="#3b5547" stroke="#baa77e" stroke-opacity=".6"/>
    <text x="117" y="\(y + 27)" font-size="18">\(label)</text>
    <path d="M337 \(y + 15) l6 6 l-6 6" fill="none" stroke="#d1be94" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
    """
}.joined(separator: "\n")

let messages = """
<g transform="translate(233 220)" fill="none" stroke="#a5c4b0" stroke-width="2" stroke-linecap="round">
    <path d="M-23 -9 Q0 -26 23 -9 M-15 0 Q0 -11 15 0 M-7 9 Q0 4 7 9 M0 17 h.1 M-19 -22 L19 20"/>
</g>
<text x="233" y="271" text-anchor="middle" font-size="17" fill="#a5c4b0">通信できません</text>
"""

try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
try writePreview("clock", svg: clock)
try writePreview("settings", svg: rootScreen(title: "設定", content: settings))
try writePreview("messages", svg: rootScreen(title: "メッセージ", content: messages))
for name in ["wifi_off", "brightness", "volume", "device_info"] {
    try writePreview(name, svg: readSvg(name))
}
