// OCR con Vision de macOS (sin compilar). Uso: osascript -l JavaScript ocr.js IMAGEN... > salida.json
// Por imagen: lista de [texto, x, y, w, h] en píxeles, origen arriba-izquierda.
ObjC.import('Vision'); ObjC.import('AppKit');
function run(argv){
  const out={};
  for(const path of argv){
    const rep=$.NSBitmapImageRep.imageRepWithData($.NSData.dataWithContentsOfFile(path));
    if(!rep||rep.isNil()) continue;
    const cg=rep.CGImage; const W=rep.pixelsWide, H=rep.pixelsHigh;
    const req=$.VNRecognizeTextRequest.alloc.init;
    req.recognitionLevel=0; req.usesLanguageCorrection=false; req.recognitionLanguages=$(["zh-Hans","en-US"]);
    const h=$.VNImageRequestHandler.alloc.initWithCGImageOptions(cg,$({}));
    h.performRequestsError($([req]),null);
    const res=req.results; const items=[];
    for(let i=0;i<res.count;i++){
      const o=res.objectAtIndex(i); const c=o.topCandidates(1).firstObject; if(!c||c.isNil()) continue;
      const b=o.boundingBox;
      items.push([c.string.js, b.origin.x*W, (1-b.origin.y-b.size.height)*H, b.size.width*W, b.size.height*H]);
    }
    out[path]=items;
  }
  return JSON.stringify(out);
}
