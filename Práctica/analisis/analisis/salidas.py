"""Formato de las salidas para la tesis: números, tablas LaTeX y macros de cifras."""
from __future__ import annotations

import math
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd


def num(x: float, dec: int) -> str:
    """Número con coma decimal; «--» si falta."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "--"
    cuanto = Decimal(1).scaleb(-dec)
    return str(Decimal(repr(float(x))).quantize(cuanto, rounding=ROUND_HALF_UP)).replace(".", ",")


def entero(n: int) -> str:
    """Entero con espacio fino de LaTeX como separador de miles (desde 10 000)."""
    texto = f"{int(n):d}"
    if len(texto) <= 4:
        return texto
    return f"{int(n):,d}".replace(",", "\\,")


def _filas_latex(df: pd.DataFrame, n: int) -> list[str]:
    lineas = []
    for fila in df.itertuples(index=False):
        celdas = list(fila)
        if len(celdas) == 1 or all(c == "" for c in celdas[1:]):
            # fila de grupo: ocupa todo el ancho
            lineas.append(f"    \\multicolumn{{{n}}}{{|l|}}{{\\textit{{{celdas[0]}}}}} \\\\")
        else:
            lineas.append("    " + " & ".join(str(c) for c in celdas) + " \\\\")
        lineas.append("    \\hline")
    return lineas


def _tabla_larga(df, encabezados, caption, label, fuente, nota, alineacion, tamano) -> str:
    """Tabla que se parte entre páginas (xltabular), con el encabezado repetido."""
    enc = "    " + " & ".join(f"\\textbf{{{e}}}" for e in encabezados) + " \\\\"
    n = len(encabezados)
    lineas = [
        "\\begingroup",
        f"  \\{tamano}",
        "  \\renewcommand{\\arraystretch}{1.25}",
        "  \\setlength{\\tabcolsep}{4pt}",
        f"  \\begin{{xltabular}}{{\\textwidth}}{{{alineacion}}}",
        f"    \\caption{{{caption}}}",
        f"    \\label{{{label}}} \\\\",
        "    \\hline", enc, "    \\hline",
        "    \\endfirsthead",
        f"    \\multicolumn{{{n}}}{{l}}{{\\textit{{(continuación)}}}} \\\\",
        "    \\hline", enc, "    \\hline",
        "    \\endhead",
    ] + _filas_latex(df, n) + [
        "  \\end{xltabular}",
        "  \\vspace{-\\baselineskip}",
        "  \\raggedright",
        "  \\elaboradopor{Josué Gabriel Godoy Apolo}",
        f"  \\fuente{{{fuente}}}",
    ]
    if nota:
        lineas.append(f"  \\noindent\\textit{{Nota:}} {nota}\\par")
    lineas.append("\\endgroup")
    return "\n".join(lineas) + "\n"


def tabla_latex(df: pd.DataFrame, encabezados: list[str], caption: str, label: str, fuente: str,
                nota: str = "", alineacion: str | None = None, tamano: str = "footnotesize",
                largo: bool = False) -> str:
    """Tabla con el mismo esqueleto que las del piloto en el Capítulo III.

    Con `largo=True` la tabla no flota y se parte entre páginas (para las que crecen con la campaña).
    """
    if alineacion is None:
        alineacion = "|>{\\raggedright\\arraybackslash}X|" + "c|" * (len(encabezados) - 1)
    if largo:
        return _tabla_larga(df, encabezados, caption, label, fuente, nota, alineacion, tamano)
    lineas = [
        "\\begin{table}[htbp]",
        "  \\centering",
        f"  \\caption{{{caption}}}",
        f"  \\label{{{label}}}",
        f"  \\{tamano}",
        "  \\renewcommand{\\arraystretch}{1.25}",
        "  \\setlength{\\tabcolsep}{4pt}",
        f"  \\begin{{tabularx}}{{\\textwidth}}{{{alineacion}}}",
        "    \\hline",
        "    " + " & ".join(f"\\textbf{{{e}}}" for e in encabezados) + " \\\\",
        "    \\hline",
    ]
    lineas += _filas_latex(df, len(encabezados))
    lineas += [
        "  \\end{tabularx}",
        "  \\vspace{2pt}",
        "  \\raggedright",
        "  \\elaboradopor{Josué Gabriel Godoy Apolo}",
        f"  \\fuente{{{fuente}}}",
    ]
    if nota:
        lineas.append(f"  \\noindent\\textit{{Nota:}} {nota}")
    lineas.append("\\end{table}")
    return "\n".join(lineas) + "\n"


def escribir_cifras(cifras: dict[str, str], ruta: Path) -> None:
    """Escribe una macro \\cifra<Nombre> por cifra; los nombres solo pueden tener letras."""
    lineas = []
    for nombre, valor in cifras.items():
        if not re.fullmatch(r"[A-Za-z]+", nombre):
            raise ValueError(f"nombre de cifra no válido para LaTeX: {nombre}")
        lineas.append(f"\\newcommand{{\\cifra{nombre}}}{{{valor}}}")
    Path(ruta).write_text("\n".join(lineas) + "\n", encoding="utf-8")
