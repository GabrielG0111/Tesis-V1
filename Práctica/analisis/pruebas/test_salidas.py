import math

import pandas as pd
import pytest

from analisis import salidas


def test_num_coma_decimal():
    assert salidas.num(0.125, 2) == "0,13"
    assert salidas.num(128.6, 1) == "128,6"
    assert salidas.num(math.nan, 1) == "--"


def test_entero_con_separador_de_miles():
    assert salidas.entero(121352) == "121\\,352"
    assert salidas.entero(950) == "950"


def test_tabla_tiene_elaboradopor_y_label():
    df = pd.DataFrame({"a": ["GW"], "b": ["0,12~ms"]})
    t = salidas.tabla_latex(df, ["Destino", "RTT"], "Título.", "tab:x", "Elaboración propia")
    assert "\\label{tab:x}" in t
    assert "\\elaboradopor{Josué Gabriel Godoy Apolo}" in t
    assert "\\textbf{Destino} & \\textbf{RTT} \\\\" in t
    assert "GW & 0,12~ms \\\\" in t
    assert "\\setlength{\\tabcolsep}{4pt}" in t


def test_cifras_nombre_solo_letras(tmp_path):
    salidas.escribir_cifras({"SesionesProgramadas": "102"}, tmp_path / "c.tex")
    assert (tmp_path / "c.tex").read_text(encoding="utf-8").strip() == "\\newcommand{\\cifraSesionesProgramadas}{102}"
    with pytest.raises(ValueError):
        salidas.escribir_cifras({"CV8": "1"}, tmp_path / "d.tex")


def test_tabla_con_letra_menor():
    df = pd.DataFrame({"a": ["H1"], "b": ["texto"]})
    t = salidas.tabla_latex(df, ["Código", "Hallazgo"], "T.", "tab:y", "F", tamano="scriptsize")
    assert "\\scriptsize" in t and "\\footnotesize" not in t


def test_tabla_larga_se_parte_entre_paginas():
    df = pd.DataFrame([["a", "1"], ["b", "2"]])
    t = salidas.tabla_latex(df, ["Col", "N"], "Título.", "tab:x", "Fuente", nota="una nota", largo=True)
    assert "\\begin{xltabular}{\\textwidth}" in t and "\\end{xltabular}" in t
    assert "\\begin{table}" not in t
    assert t.index("\\caption{Título.}") < t.index("\\endfirsthead") < t.index("\\endhead")
    assert "(continuación)" in t
    assert t.index("\\end{xltabular}") < t.index("\\fuente{Fuente}") < t.index("una nota")
