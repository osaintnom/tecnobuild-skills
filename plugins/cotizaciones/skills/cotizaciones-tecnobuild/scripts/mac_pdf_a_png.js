// Renderiza UNA página de un PDF a PNG con PDFKit de macOS (sin instalar nada).
// Uso: osascript -l JavaScript mac_pdf_a_png.js ARCHIVO.pdf PAGINA(1..n) SALIDA.png DPI
ObjC.import('PDFKit'); ObjC.import('AppKit');
function run(a) {
  const d = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(a[0]));
  const pg = d.pageAtIndex(parseInt(a[1], 10) - 1);
  const b = pg.boundsForBox(1), s = parseFloat(a[3]) / 72;
  const img = pg.thumbnailOfSizeForBox($.NSMakeSize(Math.round(b.size.width * s), Math.round(b.size.height * s)), 1);
  const rep = $.NSBitmapImageRep.imageRepWithData(img.TIFFRepresentation);
  rep.representationUsingTypeProperties($.NSBitmapImageFileTypePNG, $()).writeToFileAtomically(a[2], true);
  return a[2];
}
