"""Lleva las cifras del análisis a la presentación web y rehace las notas del presentador.

Se ejecuta después de analizar.py y disecar.py. Escribe Presentación/web/js/cifras.js, que la página
lee al abrirse, y Presentación/notas_del_presentador.md. Si la página pide una cifra que el análisis
no produce, o si aparece un dato de la red real, no escribe nada.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

from analisis import presentacion, privacidad

AQUI = Path(__file__).resolve().parent
TESIS = AQUI.parent.parent
RESULTADOS = TESIS / "Escrito/Capítulos/resultados"
WEB = TESIS / "Presentación/web"


def main() -> int:
    cifras = {}
    for nombre in ("cifras.tex", "cifras_capturas.tex"):
        cifras |= presentacion.leer_macros((RESULTADOS / nombre).read_text(encoding="utf-8"))
    cifras |= presentacion.cifras_destino(pd.read_csv(AQUI / "salidas/resumen_destino.csv"))
    cifras |= presentacion.cifras_servicio(pd.read_csv(AQUI / "salidas/fases_servicios.csv"))
    cifras |= presentacion.cifras_correlacion(pd.read_csv(AQUI / "salidas/correlacion.csv"),
                                              pd.read_csv(AQUI / "salidas/correlacion_por_lugar.csv"))

    html = (WEB / "index.html").read_text(encoding="utf-8")
    codigo = (WEB / "js/presentacion.js").read_text(encoding="utf-8")
    if faltan := presentacion.sin_definir(html + codigo, cifras):
        print("La presentación pide cifras que el análisis no produce:", ", ".join(faltan), file=sys.stderr)
        return 1
    js = ("/* Generado por Práctica/analisis/cifras_presentacion.py: no lo edites a mano. */\n"
          f"window.CIFRAS = {json.dumps(cifras, ensure_ascii=False, indent=1)};\n")
    md = ("# Notas del presentador\n\nTexto de apoyo para cada diapositiva (sale de las notas de la presentación web, "
          "`web/index.html`, con las cifras del análisis).\n")
    for i, (titulo, nota) in enumerate(presentacion.notas(html, cifras), 1):
        md += f"\n## {i}. {titulo}\n\n{nota}\n"
    if fugas := privacidad.buscar_fugas(js + md):
        print("FUGA DE DATOS, no se escribe nada:", fugas, file=sys.stderr)
        return 1
    (WEB / "js/cifras.js").write_text(js, encoding="utf-8")
    (TESIS / "Presentación/notas_del_presentador.md").write_text(md, encoding="utf-8")
    print(f"Listo: {len(cifras)} cifras en cifras.js y las notas del presentador")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
