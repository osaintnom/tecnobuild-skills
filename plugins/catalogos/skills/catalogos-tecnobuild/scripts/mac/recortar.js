// Recorta una imagen exacta. Uso: osascript -l JavaScript recortar.js ENTRADA SALIDA x y ancho alto
ObjC.import('AppKit'); ObjC.import('CoreGraphics');
// uso: crop.js entrada salida x y w h   (pixeles, origen arriba-izquierda)
function run(a){
 const rep=$.NSBitmapImageRep.imageRepWithData($.NSData.dataWithContentsOfFile(a[0]));
 const cg=rep.CGImage; const r=$.CGRectMake(+a[2],+a[3],+a[4],+a[5]);
 const sub=$.CGImageCreateWithImageInRect(cg,r);
 const out=$.NSBitmapImageRep.alloc.initWithCGImage(sub);
 const props=$.NSDictionary.dictionaryWithObjectForKey($.NSNumber.numberWithDouble(0.95),$.NSImageCompressionFactor);
 out.representationUsingTypeProperties($.NSBitmapImageFileTypeJPEG,props).writeToFileAtomically(a[1],true);
 return a[1];
}
