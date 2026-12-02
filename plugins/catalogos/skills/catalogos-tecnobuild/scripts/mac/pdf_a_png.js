// Renderiza cada página de un PDF a PNG. Uso: osascript -l JavaScript pdf_a_png.js ARCHIVO.pdf CARPETA ESCALA(1.4 = vista, 4 = leer tablas)
ObjC.import('PDFKit');ObjC.import('AppKit');
function run(argv){
 const d=$.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(argv[0]));
 const out=argv[1], scale=parseFloat(argv[2]);
 for(let i=0;i<d.pageCount;i++){
  const pg=d.pageAtIndex(i); const b=pg.boundsForBox(1);
  const w=Math.round(b.size.width*scale), h=Math.round(b.size.height*scale);
  const img=pg.thumbnailOfSizeForBox($.NSMakeSize(w,h),1);
  const tiff=img.TIFFRepresentation; const rep=$.NSBitmapImageRep.imageRepWithData(tiff);
  const png=rep.representationUsingTypeProperties($.NSBitmapImageFileTypePNG,$());
  png.writeToFileAtomically(out+'/p'+String(i+1).padStart(2,'0')+'.png',true);
 }
 return 'ok';
}
