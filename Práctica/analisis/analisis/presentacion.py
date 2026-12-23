"""Cifras de la presentación web, tomadas de las mismas salidas que usa el documento."""
from __future__ import annotations

import re
from html.parser import HTMLParser

import pandas as pd

_MACRO = re.compile(r"\\newcommand\{\\cifra([A-Za-z]+)\}\{(.*)\}")
_PEDIDA = re.compile(r"""data-(?:c|ancho|pos|rango)="([^"]+)"|\bcifra\('([^']+)'\)""")
VACIAS = {"br", "img", "path", "rect", "circle", "ellipse", "use", "meta", "link", "input"}


def texto_plano(valor: str) -> str:
    """Valor de una macro de LaTeX como se escribe en la página."""
    return valor.replace(r"\,", " ").replace("$-$", "−").replace("--", "–").replace("~", " ").replace(r"\%", "%")


def leer_macros(tex: str) -> dict[str, str]:
    return {nombre: texto_plano(valor) for nombre, valor in _MACRO.findall(tex)}


def _num(x: float, dec: int) -> str:
    return f"{x:.{dec}f}".replace(".", ",")


def cifras_destino(resumen: pd.DataFrame) -> dict[str, str]:
    """RTT medio, IPDV y pérdida por destino, de resumen_destino.csv."""
    c = {}
    for f in resumen.itertuples():
        c[f"RTT.{f.destino}"] = _num(f.rtt_medio, 2 if f.rtt_medio < 1 else 1)
        c[f"IPDV.{f.destino}"] = _num(f.ipdv, 1)
        c[f"Perdida.{f.destino}"] = _num(f.perdida_pct, 3)
    return c


def cifras_servicio(fases: pd.DataFrame) -> dict[str, str]:
    """Tiempo total mediano de cada servicio por cable y su reparto, de fases_servicios.csv."""
    cable = fases[fases["acceso"] == "cable"]
    c = {}
    for f in cable.itertuples():
        c[f"Servicio.{f.servicio}"] = _num(f.t_total_ms, 0)
        for fase in ("red", "servidor", "transferencia", "cliente"):
            c[f"Servicio.{f.servicio}.{fase}"] = _num(getattr(f, f"{fase}_ms"), 0)
    return c


def cifras_correlacion(sin_ajustar: pd.DataFrame, por_lugar: pd.DataFrame) -> dict[str, str]:
    """Coeficientes de Spearman, sin ajustar y centrados por lugar."""
    return {f"{clave}.{f.fisica}.{f.desempeno}": _num(f.rho, 2).replace("-", "−")
            for clave, tabla in (("Rho", sin_ajustar), ("RhoLugar", por_lugar)) for f in tabla.itertuples()}


def sin_definir(html: str, cifras: dict[str, str]) -> list[str]:
    """Cifras que la página pide y que el análisis no produce."""
    pedidas = {n for grupos in _PEDIDA.findall(html) for g in grupos for n in g.split()}
    return sorted(pedidas - set(cifras))


class _Notas(HTMLParser):
    """Título y notas de cada diapositiva, con las cifras puestas."""

    def __init__(self, cifras):
        super().__init__()
        self.cifras, self.salida = cifras, []
        self.destino, self.nivel, self.cifra = None, 0, None

    def handle_starttag(self, etiqueta, atributos):
        a = dict(atributos)
        clases = (a.get("class") or "").split()
        if etiqueta == "section" and "diapo" in clases:
            self.salida.append(["", ""])
        elif self.destino is None and self.salida:
            if etiqueta in ("h1", "h2") and "titulo" in clases:
                self.destino, self.nivel = 0, 0
            elif etiqueta == "aside" and "notas" in clases:
                self.destino, self.nivel = 1, 0
        if self.destino is None or etiqueta in VACIAS:
            return
        self.nivel += 1
        if "data-c" in a:
            self.salida[-1][self.destino] += self.cifras[a["data-c"]]
            self.cifra = self.nivel

    def handle_endtag(self, etiqueta):
        if self.destino is None or etiqueta in VACIAS:
            return
        if self.cifra == self.nivel:
            self.cifra = None
        self.nivel -= 1
        if self.nivel == 0:
            self.destino = None

    def handle_data(self, texto):
        if self.destino is not None and self.cifra is None:
            self.salida[-1][self.destino] += texto


def notas(html: str, cifras: dict[str, str]) -> list[tuple[str, str]]:
    p = _Notas(cifras)
    p.feed(html)
    return [(re.sub(r"\s+", " ", t).strip(), re.sub(r"\s+", " ", n).strip()) for t, n in p.salida]
