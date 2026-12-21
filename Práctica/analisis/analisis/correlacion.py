"""Correlación del OE4: indicadores del adaptador frente al desempeño de cada visita válida.

Spearman entre la RSSI y el MCS de cada visita y cinco parámetros de desempeño (diez pares), con los valores p
ajustados por el procedimiento de Holm (Capítulo II, Sección de procesamiento).
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy import stats

FISICAS = {"rssi": "RSSI", "mcs": "MCS"}
DESEMPENO = {"goodput_bajada": "\\textit{Goodput} de bajada", "rtt_gw_mediano": "RTT mediano a la puerta de enlace",
             "ipdv_ms": "IPDV a la puerta de enlace", "perdida_gw_pct": "Pérdida hacia la puerta de enlace",
             "carga_sga_ms": "Tiempo de carga del SGA"}
ALFA = 0.05


def holm(p: pd.Series) -> pd.Series:
    """Valores p ajustados por Holm, en el orden original."""
    orden = p.sort_values()
    m = len(orden)
    ajustados = np.minimum(1.0, np.maximum.accumulate((m - np.arange(m)) * orden.to_numpy()))
    return pd.Series(ajustados, index=orden.index).reindex(p.index)


def rho_detectable(n: int, alfa: float = 0.005, potencia: float = 0.8) -> float:
    """Coeficiente mínimo detectable con n visitas (transformación de Fisher, prueba bilateral)."""
    z = stats.norm.ppf(1 - alfa / 2) + stats.norm.ppf(potencia)
    return math.tanh(z / math.sqrt(n - 3))


def carga_sga(visitas: pd.DataFrame, web: pd.DataFrame) -> pd.Series:
    """Mediana del tiempo total de carga del SGA (dirección interna) en la sesión de cada visita."""
    ok = web[(web["servicio"] == "SGA-I") & (web["codigo_http"].astype(str) == "200")]
    mediana = ok.groupby("sesion_id")["t_total_ms"].median()
    return visitas["sesion_id"].map(mediana).astype(float).reset_index(drop=True)


def spearman_holm(v: pd.DataFrame) -> pd.DataFrame:
    """Una fila por par (indicador, parámetro): n, rho, p y p ajustado por Holm sobre los diez pares."""
    filas = []
    for f in FISICAS:
        for d in DESEMPENO:
            x = v[[f, d]].dropna()
            rho, p = (np.nan, np.nan)
            if len(x) >= 3 and x[f].nunique() > 1 and x[d].nunique() > 1:
                rho, p = stats.spearmanr(x[f], x[d])
            filas.append({"fisica": f, "desempeno": d, "n": len(x), "rho": float(rho), "p": float(p)})
    t = pd.DataFrame(filas)
    t["p_holm"] = holm(t["p"].fillna(1.0))
    t["significativa"] = t["rho"].notna() & (t["p_holm"] < ALFA)
    return t
