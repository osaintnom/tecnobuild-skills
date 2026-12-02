#!/bin/zsh
# Saca las fotos JPEG que vienen dentro de un PDF, sin recomprimir (calidad original).
# Uso: extraer_jpg.sh ARCHIVO.pdf CARPETA_SALIDA
# Las numera en el orden en que aparecen en el PDF: img001.jpg, img002.jpg...
F="$1"; OUT="$2"; mkdir -p "$OUT"; n=0
LC_ALL=C grep -a -b -o '/DCTDecode /Height [0-9]* /Length [0-9]*' "$F" | while IFS=: read off rest; do
  L=$(echo "$rest" | sed 's/.*Length //')
  s=$(tail -c +$((off+1)) "$F" | head -c 400 | LC_ALL=C grep -a -b -o 'stream' | head -1 | cut -d: -f1)
  start=$((off + s + 6))
  c=$(tail -c +$((start+1)) "$F" | head -c 1 | xxd -p); [ "$c" = "0d" ] && start=$((start+1))
  c=$(tail -c +$((start+1)) "$F" | head -c 1 | xxd -p); [ "$c" = "0a" ] && start=$((start+1))
  n=$((n+1)); tail -c +$((start+1)) "$F" | head -c $L > "$OUT/img$(printf %03d $n).jpg"
done
ls "$OUT" | wc -l | xargs echo "imagenes extraidas:"
