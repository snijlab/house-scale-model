// Render PDF pages to PNG on macOS with PDFKit (no extra installs).
//   swiftc -O pdfrender.swift -o pdfrender && ./pdfrender in.pdf outdir SCALE [0,1,5]   (pages 0-based; default all)
// Writes outdir/p<N>.png with N 1-based. On other platforms use pdfrender.py (PyMuPDF).
import PDFKit
import AppKit
let args = CommandLine.arguments
let doc = PDFDocument(url: URL(fileURLWithPath: args[1]))!
let scale = CGFloat(Double(args[3])!)
let outDir = args[2]
let pages: [Int] = args.count > 4 ? args[4].split(separator: ",").map { Int($0)! } : Array(0..<doc.pageCount)
print("pages:", doc.pageCount)
for i in pages {
  guard let page = doc.page(at: i) else { continue }
  let r = page.bounds(for: .mediaBox)
  let w = Int(r.width * scale), h = Int(r.height * scale)
  let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: w, pixelsHigh: h, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
  NSGraphicsContext.saveGraphicsState()
  let ctx = NSGraphicsContext(bitmapImageRep: rep)!
  NSGraphicsContext.current = ctx
  ctx.cgContext.setFillColor(NSColor.white.cgColor)
  ctx.cgContext.fill(CGRect(x: 0, y: 0, width: w, height: h))
  ctx.cgContext.scaleBy(x: scale, y: scale)
  page.draw(with: .mediaBox, to: ctx.cgContext)
  NSGraphicsContext.restoreGraphicsState()
  let data = rep.representation(using: .png, properties: [:])!
  try! data.write(to: URL(fileURLWithPath: "\(outDir)/p\(i+1).png"))
}
