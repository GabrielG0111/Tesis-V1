#!/usr/bin/env bash
# Rehace todos los resultados con una sola orden: pruebas, análisis, disección de capturas, cifras de la
# presentación, entrega al Tema 2 (si se pide), documento y presentación en PDF, y revisión de privacidad.
#
#   ./recalcular.sh                                                   con el corte vigente (18/12/2026)
#   ./recalcular.sh --descargar --hasta 2027-01-07T19:30-05:00 --entrega 4      al cerrar las visitas de enero
#
#   --hasta FECHA    corte de los datos, con zona horaria
#   --entrega N      escribe además la versión N de la entrega al Tema 2; se detiene si esa versión ya existe
#   --descargar      copia antes los datos nuevos de Drive a este equipo (solo lectura: nunca sube nada)
#
# Se detiene en el primer error. No hace commit ni push.
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TESIS="$(cd "$AQUI/../.." && pwd)"
PY="$AQUI/.venv/bin/python"
CHROME="$HOME/.local/opt/chrome-headless-shell-157/chrome-headless-shell-linux64/chrome-headless-shell"
HASTA="2026-12-18T19:30:00-05:00"
ENTREGA=""
DESCARGAR=0

while [ $# -gt 0 ]; do
  case "$1" in
    --hasta)     HASTA="${2:?falta la fecha de --hasta}"; shift 2 ;;
    --entrega)   ENTREGA="${2:?falta el número de --entrega}"; shift 2 ;;
    --descargar) DESCARGAR=1; shift ;;
    -h|--help)   sed -n '2,13p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *)           echo "Opción desconocida: $1 (usa --help)" >&2; exit 2 ;;
  esac
done

if [ -n "$ENTREGA" ]; then
  [[ "$ENTREGA" =~ ^[0-9]+$ ]] || { echo "--entrega necesita un número" >&2; exit 2; }
  if compgen -G "$TESIS/Práctica/entrega_tema2/campana_v${ENTREGA}_*.csv" >/dev/null; then
    echo "La entrega v$ENTREGA ya existe y no se sobrescribe: usa el número siguiente." >&2
    exit 2
  fi
fi

paso() { printf '\n== %s\n' "$1"; }
cd "$AQUI"

if [ "$DESCARGAR" = 1 ]; then
  paso "Datos nuevos de Drive"
  rclone copy gdrive:TFG-mediciones "$HOME/TFG-mediciones" --exclude "respaldos/**" --stats-one-line -v
  rclone copy gdrive:TFG-datos/TFG-wifi-laptop "$HOME/TFG-wifi-laptop" --stats-one-line -v
fi

paso "Pruebas del programa"
"$PY" -m pytest -q | tail -n 3

paso "Análisis hasta $HASTA"
"$PY" analizar.py --hasta "$HASTA"
"$PY" disecar.py --hasta "$HASTA"
"$PY" cifras_presentacion.py

if [ -n "$ENTREGA" ]; then
  paso "Entrega v$ENTREGA al Tema 2"
  "$PY" entrega_tema2.py --version "$ENTREGA" --hasta "$HASTA"
fi

paso "Documento"
REGISTRO="$(mktemp)"
trap 'rm -f "$REGISTRO"' EXIT
if ! (cd "$TESIS/Escrito" && latexmk -xelatex -interaction=nonstopmode -halt-on-error main.tex </dev/null) >"$REGISTRO" 2>&1; then
  tail -n 30 "$REGISTRO" >&2
  exit 1
fi
if grep -E "(Reference|Citation) .* undefined" "$TESIS/Escrito/main.log"; then
  echo "El documento tiene referencias sin definir." >&2
  exit 1
fi
echo "main.pdf: $(pdfinfo "$TESIS/Escrito/main.pdf" | awk '/^Pages/ {print $2}') páginas"

paso "Presentación"
if [ -x "$CHROME" ]; then
  PAGINA="$("$PY" -c 'import sys, pathlib; print(pathlib.Path(sys.argv[1]).as_uri())' "$TESIS/Presentación/web/index.html")"
  "$CHROME" --no-sandbox --disable-gpu --allow-file-access-from-files --virtual-time-budget=5000 --no-pdf-header-footer \
    --print-to-pdf="$TESIS/Presentación/presentacion.pdf" "$PAGINA?imprimir" 2>/dev/null
  echo "presentacion.pdf: $(pdfinfo "$TESIS/Presentación/presentacion.pdf" | awk '/^Pages/ {print $2}') diapositivas"
else
  echo "Sin Chrome en este equipo: presentacion.pdf no se rehízo."
fi

paso "Privacidad"
cd "$TESIS"
{ git diff HEAD -- . ':!*.pdf' | grep '^+' || true
  git ls-files -oz --exclude-standard | xargs -0 -r cat
  pdftotext Escrito/main.pdf - ; pdftotext Presentación/presentacion.pdf - ; } |
  (cd "$AQUI" && "$PY" -c '
import sys
from analisis.privacidad import buscar_fugas
f = sorted(set(buscar_fugas(sys.stdin.read())))
print("Sin direcciones ni nombres reales." if not f else f"REVISA ANTES DE SUBIR: {f}")
sys.exit(bool(f))')

paso "Resumen"
echo "Marcas «por completar» en el texto: $(grep -rho '\\porcompletar{' Escrito/Capítulos Escrito/Anexos Escrito/Preliminares | wc -l)"
echo "Cifras que cambiaron desde el último commit:"
git diff HEAD -U0 -- Escrito/Capítulos/resultados/cifras.tex Escrito/Capítulos/resultados/cifras_capturas.tex |
  grep -E '^[+-]\\newcommand' || echo "  ninguna"
echo "Falta releer el texto que interpreta esas cifras: Secciones de visitas, control y correlación, y Capítulo IV."
