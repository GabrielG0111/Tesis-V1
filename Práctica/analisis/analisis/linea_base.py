"""Línea base robusta por destino, perfil por hora y goodput (Capítulo II)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .cargar import ZONA
from .y1541 import clopper_pearson

HORAS_IPERF3_COMPARABLES = (10, 17)   # las únicas con iperf3 en toda la campaña (CLAUDE.md)


def _estadisticos(rtt: pd.Series) -> dict:
    recibidas = rtt.dropna()
    enviadas, n_rec = len(rtt), len(recibidas)
    inf, sup = clopper_pearson(enviadas - n_rec, enviadas)
    if n_rec:
        p999 = float(np.quantile(recibidas, 0.999))
        minimo = float(recibidas.min())
    else:
        p999 = minimo = float("nan")
    return {
        "enviadas": enviadas, "recibidas": n_rec,
        "rtt_medio": float(recibidas.mean()) if n_rec else float("nan"),
        "rtt_mediano": float(recibidas.median()) if n_rec else float("nan"),
        "rtt_p95": float(np.quantile(recibidas, 0.95)) if n_rec else float("nan"),
        "rtt_p999": p999, "rtt_min": minimo, "ipdv": p999 - minimo,
        "perdida_pct": 100 * (1 - n_rec / enviadas) if enviadas else float("nan"),
        "iplr_inf": inf, "iplr_sup": sup,
    }


def resumen_destino(mon_valido: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for destino, grupo in mon_valido.groupby("destino", observed=True):
        if len(grupo) == 0:
            continue
        filas.append({"destino": str(destino), **_estadisticos(grupo["rtt_ms"])})
    return pd.DataFrame(filas)


def perfil_horario(mon_valido: pd.DataFrame) -> pd.DataFrame:
    m = mon_valido.assign(hora_dia=mon_valido["hora"].dt.tz_convert(ZONA).dt.hour)
    filas = []
    for (destino, hora), grupo in m.groupby(["destino", "hora_dia"], observed=True):
        rtt = grupo["rtt_ms"]
        rec = rtt.dropna()
        filas.append({
            "destino": str(destino), "hora": int(hora),
            "rtt_mediano": float(rec.median()) if len(rec) else float("nan"),
            "rtt_p95": float(np.quantile(rec, 0.95)) if len(rec) else float("nan"),
            "perdida_pct": 100 * rtt.isna().mean(),
            "sondas": len(rtt),
        })
    return pd.DataFrame(filas)


def resumen_goodput(iperf3: pd.DataFrame, desde: pd.Timestamp, hasta: pd.Timestamp) -> pd.DataFrame:
    """Goodput TCP hacia el servidor público, solo en las sesiones de las 10 y las 17 h."""
    ip = iperf3[(iperf3["protocolo"] == "TCP") & (iperf3["error"] == "")
                & iperf3["servidor"].astype(str).str.contains("masnet")
                & (iperf3["inicio"] >= desde) & (iperf3["inicio"] <= hasta)]
    ip = ip[ip["inicio"].dt.tz_convert(ZONA).dt.hour.isin(HORAS_IPERF3_COMPARABLES)]
    ip = ip.dropna(subset=["goodput_mbps"])
    filas = []
    for (modo, sentido), g in ip.groupby(["modo", "sentido"]):
        diarias = g.groupby(g["inicio"].dt.date)["goodput_mbps"].median()
        cv = float(diarias.std(ddof=1) / diarias.mean()) if len(diarias) >= 2 else float("nan")
        filas.append({
            "modo": modo, "sentido": sentido, "n": len(g),
            "mediana": float(g["goodput_mbps"].median()),
            "q1": float(g["goodput_mbps"].quantile(0.25)), "q3": float(g["goodput_mbps"].quantile(0.75)),
            "cv_entre_dias": cv,
        })
    return pd.DataFrame(filas)
