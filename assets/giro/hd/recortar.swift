// Usage: recortar <input.jpeg> <output.png>
// Lifts the subject with Vision (same as Photos "lift subject"), keeps full resolution,
// applies EXIF orientation, converts Display P3 -> sRGB, writes PNG with alpha.
import Foundation
import Vision
import CoreImage
import ImageIO
import UniformTypeIdentifiers

let args = CommandLine.arguments
guard args.count == 3 else { print("usage: recortar in out"); exit(2) }
let inURL = URL(fileURLWithPath: args[1]), outURL = URL(fileURLWithPath: args[2])
guard let img = CIImage(contentsOf: inURL, options: [.applyOrientationProperty: true]) else { print("no load"); exit(1) }
let handler = VNImageRequestHandler(ciImage: img, options: [:])
let req = VNGenerateForegroundInstanceMaskRequest()
try handler.perform([req])
guard let obs = req.results?.first else { print("no subject"); exit(1) }
print("instances:", obs.allInstances.count)
// Pick the instance whose mask centroid is highest/central (the bottle), report all
var elegidas = IndexSet()
for inst in obs.allInstances {
    let m = try obs.generateScaledMaskForImage(forInstances: IndexSet(integer: inst), from: handler)
    let ci = CIImage(cvPixelBuffer: m)
    let ext = CIContext().createCGImage(ci, from: ci.extent)!
    // bbox of mask
    let w = ext.width, h = ext.height
    let data = CFDataGetBytePtr(ext.dataProvider!.data)!
    let bpr = ext.bytesPerRow, bpp = ext.bitsPerPixel / 8
    var minX = w, minY = h, maxX = 0, maxY = 0
    var y = 0
    while y < h { var x = 0; while x < w { if data[y*bpr + x*bpp] > 127 { minX = min(minX,x); maxX = max(maxX,x); minY = min(minY,y); maxY = max(maxY,y) }; x += 8 }; y += 8 }
    print("instance \(inst): bbox x \(minX)-\(maxX) y \(minY)-\(maxY)")
    elegidas.insert(inst)
}
let sel = ProcessInfo.processInfo.environment["INST"].map { s in IndexSet(s.split(separator: ",").compactMap { Int($0) }) } ?? elegidas
let masked = try obs.generateMaskedImage(ofInstances: sel, from: handler, croppedToInstancesExtent: true)
let out = CIImage(cvPixelBuffer: masked)
let ctx = CIContext()
let srgb = CGColorSpace(name: CGColorSpace.sRGB)!
try ctx.writePNGRepresentation(of: out, to: outURL, format: .RGBA8, colorSpace: srgb)
print("ok", out.extent.size)
