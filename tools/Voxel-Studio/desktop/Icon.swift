import AppKit
let dir=URL(fileURLWithPath:CommandLine.arguments[1])
for n in [16,32,128,256,512] {
    for scale in [1,2] {
        let side = n*scale
        let pixels = NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:side,pixelsHigh:side,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
        let ctx=NSGraphicsContext(bitmapImageRep:pixels)!
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current=ctx
        let cg=ctx.cgContext
        cg.scaleBy(x:CGFloat(side)/1024,y:CGFloat(side)/1024)
        let back=NSBezierPath(roundedRect:NSRect(x:54,y:54,width:916,height:916),xRadius:212,yRadius:212)
        NSGradient(starting:NSColor(srgbRed:0.08,green:0.19,blue:0.30,alpha:1),ending:NSColor(srgbRed:0.05,green:0.10,blue:0.17,alpha:1))!.draw(in:back,angle:90)
        func face(_ pts:[CGPoint], _ r:CGFloat,_ g:CGFloat,_ b:CGFloat) {
            let p=NSBezierPath()
            p.move(to:pts[0])
            for pt in pts.dropFirst() {p.line(to:pt)}
            p.close()
            NSColor(srgbRed:r,green:g,blue:b,alpha:1).setFill()
            p.fill()
        }
        func p(_ x:CGFloat,_ y:CGFloat)->CGPoint {CGPoint(x:x,y:y)}
        face([p(512,848),p(810,688),p(512,524),p(214,688)],0.68,0.97,0.92)
        face([p(208,650),p(492,493),p(492,176),p(208,336)],0.19,0.78,0.72)
        face([p(532,493),p(816,650),p(816,336),p(532,176)],0.07,0.56,0.58)
        NSColor(srgbRed:0.08,green:0.20,blue:0.26,alpha:1).setFill()
        NSBezierPath(ovalIn:NSRect(x:409,y:632,width:206,height:108)).fill()
        ctx.flushGraphics()
        NSGraphicsContext.restoreGraphicsState()
        let name="icon_\(n)x\(n)"+(scale==2 ? "@2x" : "")+".png"
        try pixels.representation(using:.png,properties:[:])!.write(to:dir.appendingPathComponent(name))
    }
}
