"""Verificación de que ninguna salida revela datos de la red institucional."""
from __future__ import annotations

import re

IP_PERMITIDAS = {"1.1.1.1", "8.8.8.8"}
NOMBRES_REALES = ("uti.edu", "instructure", "masnet", "indoamerica.edu", "estudiantes-")

_IPV4 = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
_MAC = re.compile(r"\b[0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5}\b")


def buscar_fugas(texto: str) -> list[str]:
    """Lista las IP (salvo las públicas permitidas), MAC y nombres reales que aparecen."""
    fugas = [ip for ip in _IPV4.findall(texto) if ip not in IP_PERMITIDAS]
    fugas += _MAC.findall(texto)
    minusculas = texto.lower()
    fugas += [n for n in NOMBRES_REALES if n in minusculas]
    return fugas
