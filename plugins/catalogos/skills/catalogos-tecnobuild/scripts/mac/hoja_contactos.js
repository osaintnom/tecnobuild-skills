// Hoja de contactos. Uso: osascript -l JavaScript hoja_contactos.js SALIDA.png COLUMNAS ANCHO_CELDA archivos...
ObjC.import('AppKit');
// uso: sheet.js salida.png cols anchoCelda archivos...
function run(a){
 const out=a[0], cols=+a[1], cw=+a[2], files=a.slice(3); const ch=Math.round(cw*1.39)+24;
 const rows=Math.ceil(files.length/cols); const W=cols*cw, H=rows*ch;
 const rep=$.NSBitmapImageRep.alloc.initWithBitmapDataPlanesPixelsWidePixelsHighBitsPerSampleSamplesPerPixelHasAlphaIsPlanarColorSpaceNameBytesPerRowBitsPerPixel(null,W,H,8,4,true,false,$.NSDeviceRGBColorSpace,0,0);
 $.NSGraphicsContext.saveGraphicsState; $.NSGraphicsContext.setCurrentContext($.NSGraphicsContext.graphicsContextWithBitmapImageRep(rep));
 $.NSColor.whiteColor.setFill; $.NSRectFill($.NSMakeRect(0,0,W,H));
 const attrs=$.NSMutableDictionary.dictionary; attrs.setObjectForKey($.NSFont.boldSystemFontOfSize(18),'NSFont'); attrs.setObjectForKey($.NSColor.redColor,'NSColor');
 files.forEach((f,i)=>{const img=$.NSImage.alloc.initWithContentsOfFile(f); const c=i%cols, r=Math.floor(i/cols);
  const y=H-(r+1)*ch; img.drawInRectFromRectOperationFraction($.NSMakeRect(c*cw+2,y+2,cw-4,ch-28),$.NSZeroRect,$.NSCompositingOperationSourceOver,1);
  $(f.split('/').pop().replace('-principal.jpg','')).drawAtPointWithAttributes($.NSMakePoint(c*cw+6,y+ch-22),attrs);});
 $.NSGraphicsContext.restoreGraphicsState;
 rep.representationUsingTypeProperties($.NSBitmapImageFileTypePNG,$()).writeToFileAtomically(out,true); return out;
}
