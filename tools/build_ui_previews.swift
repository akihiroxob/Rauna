import AppKit
import zlib

let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
let source = root.appendingPathComponent("handover_from_gpt/rauna_codex_handover/svg")
let output = root.appendingPathComponent("assets/ui")
let size = 466

func readSvg(_ name: String) throws -> String {
    try String(contentsOf: source.appendingPathComponent(name + ".svg"), encoding: .utf8)
}

func renderRGB565(_ svg: String) throws -> [UInt8] {
    var rect = NSRect(x: 0, y: 0, width: size, height: size)
    let colorSpace = CGColorSpace(name: CGColorSpace.sRGB)!
    guard let bitmap = CGContext(
        data: nil, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size * 4,
        space: colorSpace,
        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue
    ), let pixels = bitmap.data?.assumingMemoryBound(to: UInt8.self) else {
        throw CocoaError(.fileReadCorruptFile)
    }
    // Use the bitmap context so AppKit chooses the device resolution, even on a Retina Mac.
    let context = NSGraphicsContext(cgContext: bitmap, flipped: false)
    guard let image = NSImage(data: Data(svg.utf8))?.cgImage(
        forProposedRect: &rect, context: context, hints: nil
    ) else {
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
    return rgb565
}

func compress(_ rgb565: [UInt8]) throws -> Data {
    var length = compressBound(UInt(rgb565.count))
    var bytes = [UInt8](repeating: 0, count: Int(length))
    let status = compress2(&bytes, &length, rgb565, UInt(rgb565.count), Z_BEST_COMPRESSION)
    guard status == Z_OK else { throw CocoaError(.fileWriteUnknown) }
    return Data(bytes.prefix(Int(length)))
}

func writePreview(_ name: String, svg: String) throws {
    do {
        try compress(renderRGB565(svg)).write(
            to: output.appendingPathComponent(name + ".rgb565.zlib"), options: .atomic
        )
    } catch {
        throw NSError(domain: "UI preview", code: 1, userInfo: [
            NSLocalizedDescriptionKey: "Failed to generate \(name): \(error)"
        ])
    }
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
let settings = zip([112, 175, 238, 301], ["Wi-Fi", "明るさ", "音量", "本体情報"]).map { y, label in
    """
    <rect x="90" y="\(y)" width="286" height="54" rx="13" fill="#3b5547" stroke="#baa77e" stroke-opacity=".6"/>
    <text x="111" y="\(y + 34)" font-size="21">\(label)</text>
    <path d="M339 \(y + 19) l8 8 l-8 8" fill="none" stroke="#d1be94" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
    """
}.joined(separator: "\n")

let messages = """
<g transform="translate(233 220)" fill="none" stroke="#a5c4b0" stroke-width="2" stroke-linecap="round">
    <path d="M-23 -9 Q0 -26 23 -9 M-15 0 Q0 -11 15 0 M-7 9 Q0 4 7 9 M0 17 h.1 M-19 -22 L19 20"/>
</g>
<text x="233" y="271" text-anchor="middle" font-size="17" fill="#a5c4b0">通信できません</text>
"""

try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
try writePreview("clock", svg: """
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="466" height="466" viewBox="0 0 466 466">
\(frame)
<g font-family="sans-serif" text-anchor="middle">
    <text x="233" y="84" font-size="17" letter-spacing="3" fill="#b7cbb9">LIL</text>
    <path d="M69 238 H219 M247 238 H397" fill="none" stroke="#b6a67c" stroke-width=".8"/>
    <path d="M233 233 L238 238 L233 243 L228 238Z" fill="#ceba8b"/>
    <text x="233" y="266" font-size="14" letter-spacing="3" fill="#aebfb5">JAPAN</text>
</g>
</svg>
""")
try writePreview("settings", svg: rootScreen(title: "設定", content: settings))
try writePreview("messages", svg: rootScreen(title: "メッセージ", content: messages))
for name in ["brightness", "volume", "device_info"] {
    try writePreview(name, svg: enlargeBack(try readSvg(name)))
}

func enlargeBack(_ svg: String) -> String {
    svg.replacingOccurrences(of: "M32 224 L20 233 L32 242", with: "M44 216 L23 233 L44 250")
}

 // Every level changes content inside this rectangle on both slider screens.
let cropX = 76
let cropY = 120
let cropWidth = 314
let cropHeight = 192

func sliderSVG(_ source: String, name: String, value: Int, minimum: Int) -> String {
    let fraction = Double(value - minimum) / Double(100 - minimum)
    let progress = 274 * fraction
    let thumb = 96 + progress
    var svg = enlargeBack(source).replacingOccurrences(
        of: ##"x="100" y="288" width="266" height="7" rx="3.5" fill="#55675a""##,
        with: ##"x="96" y="286" width="274" height="12" rx="6" fill="#55675a""##
    ).replacingOccurrences(
        of: #">[0-9]+<tspan font-size="22">"#,
        with: ">\(value)<tspan font-size=\"22\">", options: .regularExpression
    ).replacingOccurrences(
        of: ##"x="100" y="288" width="[^"]+" height="7" rx="3.5" fill="#cdb98d""##,
        with: ##"x="96" y="286" width="\##(progress)" height="12" rx="6" fill="#cdb98d""##, options: .regularExpression
    ).replacingOccurrences(
        of: #"cx="[^"]+" cy="291.5" r="11""#,
        with: #"cx="\#(thumb)" cy="292" r="16""#, options: .regularExpression
    )

    if name == "brightness" {
        svg = svg.replacingOccurrences(
            of: ##"fill-opacity="[^"]+" stroke="#d1be94" stroke-width="2.1""##,
            with: ##"fill-opacity="\##(0.1 + fraction * 0.8)" stroke="#d1be94" stroke-width="2.1""##,
            options: .regularExpression
        )
    } else {
        let marks: String
        switch value {
        case 0: marks = "M14 -7 L28 7 M28 -7 L14 7"
        case 1...30: marks = "M14 -9 Q24 0 14 9"
        case 31...70: marks = "M14 -14 Q30 0 14 14 M22 -21 Q45 0 22 21"
        default: marks = "M14 -14 Q30 0 14 14 M22 -21 Q45 0 22 21 M30 -28 Q60 0 30 28"
        }
        svg = svg.replacingOccurrences(of: "M14 -14 Q30 0 14 14", with: marks)
    }
    return svg
}

func writeSliderLevels(_ name: String, minimum: Int) throws {
    let template = try readSvg(name)
    var payload = Data()
    var offsets = [UInt32(0)]
    for value in stride(from: minimum, through: 100, by: 5) {
        let frame = try renderRGB565(sliderSVG(template, name: name, value: value, minimum: minimum))
        var crop = [UInt8]()
        crop.reserveCapacity(cropWidth * cropHeight * 2)
        for y in cropY ..< cropY + cropHeight {
            let start = (y * size + cropX) * 2
            crop.append(contentsOf: frame[start ..< start + cropWidth * 2])
        }
        payload.append(try compress(crop))
        offsets.append(UInt32(payload.count))
    }

    // Index of compressed slice boundaries followed by the zlib streams.
    var atlas = Data()
    for offset in offsets {
        withUnsafeBytes(of: offset.littleEndian) { atlas.append(contentsOf: $0) }
    }
    atlas.append(payload)
    try atlas.write(to: output.appendingPathComponent(name + "-levels.bin"), options: .atomic)
}

try writeSliderLevels("brightness", minimum: 10)
try writeSliderLevels("volume", minimum: 0)

let back = ##"<path d="M44 216 L23 233 L44 250" fill="none" stroke="#d1be94" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>"##

for (name, status, enabled) in [
    ("wifi_off", "オフ", false), ("wifi_on", "未接続", true),
    ("wifi_connected", "接続中", true), ("wifi_reconnecting", "接続中…", true)
] {
    let indicator = enabled ? 337 : 296
    let slash = enabled ? "" : " M-31 -29 L31 30"
    let searchFill = enabled ? "#c8b58a" : "#3b5547"
    let searchInk = enabled ? "#192e25" : "#a5c4b0"
    let content = """
    \(back)
    <g transform="translate(233 154)" fill="none" stroke="#d1be94" stroke-width="3" stroke-linecap="round">
      <path d="M-37 -9 Q0 -38 37 -9 M-25 4 Q0 -16 25 4 M-13 16 Q0 6 13 16 M0 29 h.1\(slash)"/>
    </g>
    <text x="233" y="217" text-anchor="middle" font-size="23">\(status)</text>
    <rect x="90" y="274" width="286" height="54" rx="13" fill="#3b5547"/>
    <text x="111" y="308" font-size="21">Wi-Fi</text>
    <rect x="275" y="282" width="83" height="38" rx="19" fill="#53685b"/>
    <circle cx="\(indicator)" cy="301" r="15" fill="#dfcca0"/>
    <rect x="98" y="347" width="270" height="54" rx="13" fill="\(searchFill)"/>
    <text x="233" y="381" text-anchor="middle" font-size="19" fill="\(searchInk)">\(name == "wifi_connected" ? "接続先を変更" : "接続先を探す")</text>
    """
    try writePreview(name, svg: rootScreen(title: "Wi-Fi", content: content))
}

for (name, label) in [("networks", ""), ("networks_searching", "検索中…"),
                      ("networks_empty", "接続先が見つかりません"), ("networks_failed", "検索できませんでした")] {
    let searching = name == "networks_searching"
    let rows = label.isEmpty ? [118, 166, 214, 262].map { y in
        """
        <rect x="87" y="\(y)" width="292" height="42" rx="10" fill="#3b5547"/>
        """
    }.joined(separator: "\n") : """
    <text x="233" y="216" text-anchor="middle" font-size="19" fill="#a5c4b0">\(label)</text>
    """
    let content = """
    \(back)
    \(rows)
    <rect x="110" y="353" width="246" height="53" rx="13" fill="\(searching ? "#3b5547" : "#c8b58a")"/>
    <text x="233" y="387" text-anchor="middle" font-size="19" fill="\(searching ? "#a5c4b0" : "#192e25")">再検索</text>
    """
    try writePreview(name, svg: rootScreen(title: "接続先", content: content))
}

// Each cell is stored in display row order using 5-bit opacity.
func writeMasks(
    _ name: String, labels: [String], cellWidth: Int, cellHeight: Int, columns: Int,
    font: String, fontSize: Int, baseline: Int
) throws {
    let glyphs = labels.enumerated().map { index, label in
        let text = label.replacingOccurrences(of: "&", with: "&amp;")
            .replacingOccurrences(of: "<", with: "&lt;").replacingOccurrences(of: ">", with: "&gt;")
        let x = index % columns * cellWidth + cellWidth / 2
        let y = index / columns * cellHeight + baseline
        return "<text x=\"\(x)\" y=\"\(y)\">\(text)</text>"
    }.joined()
    let glyphFrame = try renderRGB565("""
    <svg xmlns="http://www.w3.org/2000/svg" width="466" height="466" viewBox="0 0 466 466">
    <g font-family="\(font)" font-size="\(fontSize)" text-anchor="middle" fill="white">\(glyphs)</g></svg>
    """)
    var masks = Data()
    for index in labels.indices {
        for y in 0..<cellHeight {
            let start = (((index / columns * cellHeight + y) * size) + index % columns * cellWidth) * 2
            for x in 0..<cellWidth {
                masks.append(glyphFrame[start + x * 2 + 1] >> 3)
            }
        }
    }
    try masks.write(to: output.appendingPathComponent(name + ".bin"), options: .atomic)
}

try writeMasks("ssid-glyphs", labels: (32...126).map { String(UnicodeScalar($0)!) },
               cellWidth: 12, cellHeight: 22, columns: 16, font: "Menlo", fontSize: 17, baseline: 17)
try writeMasks("clock-digits", labels: Array("0123456789:-").map(String.init),
               cellWidth: 40, cellHeight: 64, columns: 10, font: "Menlo", fontSize: 62, baseline: 54)
try writeMasks("clock-weekdays", labels: Array("月火水木金土日").map { "\($0)曜日" },
               cellWidth: 64, cellHeight: 24, columns: 7, font: "sans-serif", fontSize: 15, baseline: 17)
try writeMasks("clock-year-end", labels: ["年渡り", "余白の日"],
               cellWidth: 64, cellHeight: 24, columns: 2, font: "sans-serif", fontSize: 15, baseline: 17)

let keyBoxes = (0..<9).map { index in
    let x = 96 + index % 3 * 94
    let y = 203 + index / 3 * 54
    return #"<rect x="\#(x)" y="\#(y)" width="86" height="50" rx="9" fill="rgb(59,85,71)"/>"#
}.joined()
let modeTabs = zip(0..<4, ["abc", "ABC", "123", "記号"]).map { index, title in
    let x = 100 + index * 67
    return """
    <rect x="\(x)" y="163" width="65" height="34" rx="7" fill="#324b3f"/>
    <text x="\(x + 32)" y="186" text-anchor="middle" font-size="16">\(title)</text>
    """
}.joined()

for ready in [false, true] {
    let content = """
    \(back)
    <rect x="88" y="120" width="290" height="40" rx="9" fill="#3b5547"/>
    <g fill="none" stroke="#eddfb9" stroke-width="1.8">
      <path d="M338 140 Q350 125 362 140 Q350 155 338 140Z"/>
      <circle cx="350" cy="140" r="3"/>
    </g>
    \(modeTabs)
    \(keyBoxes)
    <rect x="374" y="197" width="68" height="72" rx="13" fill="#3b5547" stroke="#baa77e" stroke-opacity=".6"/>
    <path d="M387 233 l11 -11 h25 v22 h-25z M405 227.5 L416 238.5 M416 227.5 L405 238.5"
          fill="none" stroke="#eddfb9" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    <rect x="125" y="372" width="216" height="46" rx="12" fill="\(ready ? "#c8b58a" : "#3b5547")"/>
    <text x="233" y="402" text-anchor="middle" font-size="18" fill="\(ready ? "#192e25" : "#a5c4b0")">接続する</text>
    """
    try writePreview(ready ? "wifi_password_ready" : "wifi_password", svg: rootScreen(title: "パスワード", content: content))
}

for failed in [false, true] {
    let action = failed ? """
    <rect x="125" y="372" width="216" height="46" rx="12" fill="#c8b58a"/>
    <text x="233" y="402" text-anchor="middle" font-size="18" fill="#192e25">もう一度試す</text>
    """ : ""
    let content = """
    \(back)
    <text x="233" y="220" text-anchor="middle" font-size="23">\(failed ? "接続できません" : "接続中…")</text>
    \(action)
    """
    try writePreview(failed ? "wifi_connect_failed" : "wifi_connecting", svg: rootScreen(title: "Wi-Fi", content: content))
}
