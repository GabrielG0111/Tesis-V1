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


SEMILLA, PERMUTACIONES = 20261223, 10_000


def centrada_por_lugar(v: pd.DataFrame, permutaciones: int = PERMUTACIONES) -> pd.DataFrame:
    """Los mismos diez pares, sin las diferencias entre lugares (octava revisión, A1).

    A cada valor se le resta la mediana de su lugar (`punto`), y el coeficiente de Spearman se calcula sobre esas
    desviaciones. Las visitas solo son intercambiables dentro de su lugar, así que el valor p se obtiene por
    permutación dentro de cada lugar, con una semilla fija, y se ajusta por Holm.
    """
    filas = []
    for f in FISICAS:
        for d in DESEMPENO:
            x = v[["punto", f, d]].dropna()
            a = stats.rankdata((x[f] - x.groupby("punto")[f].transform("median")).round(9))
            b = stats.rankdata((x[d] - x.groupby("punto")[d].transform("median")).round(9))
            rho, p = np.nan, np.nan
            if len(x) >= 3 and np.ptp(a) > 0 and np.ptp(b) > 0:
                rng = np.random.default_rng(SEMILLA)
                a, b = (a - a.mean()) / a.std(), (b - b.mean()) / b.std()
                rho = float((a * b).mean())
                perm = np.tile(b, (permutaciones, 1))
                for lugar in x["punto"].unique():
                    i = np.flatnonzero((x["punto"] == lugar).to_numpy())
                    perm[:, i] = rng.permuted(perm[:, i], axis=1)
                extremas = int((np.abs(perm @ a / len(a)) >= abs(rho) - 1e-9).sum())
                p = (extremas + 1) / (permutaciones + 1)
            filas.append({"fisica": f, "desempeno": d, "n": len(x), "rho": rho, "p": p})
    t = pd.DataFrame(filas)
    t["p_holm"] = holm(t["p"].fillna(1.0))
    t["significativa"] = t["rho"].notna() & (t["p_holm"] < ALFA)
    return t


def dentro_de_cada_lugar(v: pd.DataFrame, fisica: str, desempeno: str) -> pd.DataFrame:
    """Coeficiente de un par en cada lugar por separado: solo descriptivo, con muy pocas visitas por lugar."""
    filas = []
    for lugar, g in v.groupby("punto"):
        x = g[[fisica, desempeno]].dropna()
        varia = len(x) >= 3 and x[fisica].nunique() > 1 and x[desempeno].nunique() > 1
        filas.append({"punto": lugar, "n": len(x),
                      "rho": float(stats.spearmanr(x[fisica], x[desempeno])[0]) if varia else np.nan})
    return pd.DataFrame(filas)
