// Encodes a folder of numbered PNG frames (frame_00000.png, ...) to an H.264 MP4
// with AVFoundation, so no ffmpeg is needed.
//   swift tools/png2mp4.swift <frames_dir> <out.mp4> <fps> [bitrate_bps]
import AVFoundation
import AppKit
import CoreVideo

let args = CommandLine.arguments
guard args.count >= 4, let fps = Int32(args[3]) else {
    FileHandle.standardError.write("usage: png2mp4.swift <frames_dir> <out.mp4> <fps> [bitrate]\n".data(using: .utf8)!)
    exit(2)
}
let dir = URL(fileURLWithPath: args[1])
let out = URL(fileURLWithPath: args[2])
let bitrate = args.count > 4 ? Int(args[4])! : 6_000_000

let files = try FileManager.default.contentsOfDirectory(atPath: dir.path)
    .filter { $0.hasPrefix("frame_") && $0.hasSuffix(".png") }.sorted()
guard let first = files.first,
      let firstImg = NSImage(contentsOf: dir.appendingPathComponent(first)),
      let firstCG = firstImg.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
    print("no frames in \(dir.path)"); exit(1)
}
let w = firstCG.width, h = firstCG.height

try? FileManager.default.removeItem(at: out)
let writer = try AVAssetWriter(outputURL: out, fileType: .mp4)
let input = AVAssetWriterInput(mediaType: .video, outputSettings: [
    AVVideoCodecKey: AVVideoCodecType.h264,
    AVVideoWidthKey: w, AVVideoHeightKey: h,
    AVVideoCompressionPropertiesKey: [
        AVVideoAverageBitRateKey: bitrate,
        AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel,
        AVVideoMaxKeyFrameIntervalKey: Int(fps) * 2,
    ],
])
input.expectsMediaDataInRealTime = false
let adaptor = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: [
    kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32ARGB,
    kCVPixelBufferWidthKey as String: w, kCVPixelBufferHeightKey as String: h,
])
writer.add(input)
writer.startWriting()
writer.startSession(atSourceTime: .zero)

for (i, name) in files.enumerated() {
    guard let img = NSImage(contentsOf: dir.appendingPathComponent(name)),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        print("cannot read \(name)"); exit(1)
    }
    while !input.isReadyForMoreMediaData { usleep(2000) }
    var pb: CVPixelBuffer?
    CVPixelBufferPoolCreatePixelBuffer(nil, adaptor.pixelBufferPool!, &pb)
    guard let buf = pb else { print("no pixel buffer"); exit(1) }
    CVPixelBufferLockBaseAddress(buf, [])
    let ctx = CGContext(data: CVPixelBufferGetBaseAddress(buf), width: w, height: h, bitsPerComponent: 8,
                        bytesPerRow: CVPixelBufferGetBytesPerRow(buf), space: CGColorSpaceCreateDeviceRGB(),
                        bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue)!
    ctx.draw(cg, in: CGRect(x: 0, y: 0, width: w, height: h))
    CVPixelBufferUnlockBaseAddress(buf, [])
    adaptor.append(buf, withPresentationTime: CMTime(value: CMTimeValue(i), timescale: fps))
}
input.markAsFinished()
let done = DispatchSemaphore(value: 0)
writer.finishWriting { done.signal() }
done.wait()
if writer.status != .completed { print("failed: \(String(describing: writer.error))"); exit(1) }
print("wrote \(out.path): \(files.count) frames, \(w)x\(h), \(fps) fps")
