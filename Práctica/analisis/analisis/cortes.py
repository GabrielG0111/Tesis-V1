"""Cortes (rachas de sondas perdidas) y minutos atípicos del monitoreo."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .cargar import ZONA

HUECO_MAX = pd.Timedelta(seconds=5)       # más separación entre sondas corta la racha
UNION_EVENTOS = pd.Timedelta(seconds=2)   # rachas de distintos destinos a ≤ 2 s forman un evento
SEGMENTO_SGA = {"DNS-C", "SGA-I"}
EXTERNOS = {"1.1.1.1", "8.8.8.8", "IPERF", "LMS"}


def rachas_perdidas(serie: pd.DataFrame, minimo: int = 3) -> pd.DataFrame:
    """Rachas de `minimo` o más sondas perdidas seguidas de un destino.

    Una racha se corta con una respuesta o con un hueco de más de 5 s entre
    sondas (por ejemplo, el cambio de franja o una exclusión CV-8).
    """
    s = serie.sort_values("hora")
    horas = s["hora"].reset_index(drop=True)
    perdida = pd.Series(s["rtt_ms"].isna().to_numpy())
    hueco = horas.diff() > HUECO_MAX
    empieza = perdida & (~perdida.shift(1, fill_value=False) | hueco)
    grupo = empieza.cumsum()[perdida]
    g = horas[perdida].groupby(grupo)
    r = pd.DataFrame({"inicio": g.min(), "fin": g.max(), "sondas": g.size()}).reset_index(drop=True)
    r = r[r["sondas"] >= minimo].reset_index(drop=True)
    r["duracion_s"] = (r["fin"] - r["inicio"]).dt.total_seconds() + 1
    return r[["inicio", "fin", "duracion_s", "sondas"]]


def _alcance(destinos: set[str]) -> str:
    if "GW" in destinos:
        return "incluye GW"
    if destinos <= SEGMENTO_SGA:
        return "segmento SGA"
    if destinos & SEGMENTO_SGA and destinos & EXTERNOS:
        return "SGA y externos"
    if destinos <= EXTERNOS:
        return "solo externos"
    return "otro"


def eventos(mon_valido: pd.DataFrame, minimo: int = 3) -> pd.DataFrame:
    partes = []
    for destino, grupo in mon_valido.groupby("destino", observed=True):
        r = rachas_perdidas(grupo, minimo)
        if len(r):
            partes.append(r.assign(destino=str(destino)))
    columnas = ["inicio", "fin", "duracion_s", "destinos", "alcance"]
    if not partes:
        return pd.DataFrame(columns=columnas)
    rachas = pd.concat(partes).sort_values("inicio").reset_index(drop=True)
    filas = []
    actual = None
    for _, r in rachas.iterrows():
        if actual is not None and r["inicio"] <= actual["fin"] + UNION_EVENTOS:
            actual["fin"] = max(actual["fin"], r["fin"])
            actual["destinos"].add(r["destino"])
        else:
            if actual is not None:
                filas.append(actual)
            actual = {"inicio": r["inicio"], "fin": r["fin"], "destinos": {r["destino"]}}
    filas.append(actual)
    ev = pd.DataFrame(filas)
    ev["duracion_s"] = (ev["fin"] - ev["inicio"]).dt.total_seconds() + 1
    ev["alcance"] = ev["destinos"].apply(_alcance)
    ev["destinos"] = ev["destinos"].apply(lambda d: ", ".join(sorted(d)))
    return ev[columnas]


def minutos_atipicos(mon_valido: pd.DataFrame, umbral: float = 3.5, minimo_ms: float = 1.0) -> pd.DataFrame:
    """Minutos cuyo RTT mediano se aparta de los de la misma hora del día (z robusto con la MAD).

    Además del z, el minuto debe superar la mediana de su hora en al menos `minimo_ms`,
    para no marcar variaciones de centésimas de milisegundo sin efecto para el usuario.
    """
    m = mon_valido.dropna(subset=["rtt_ms"]).copy()
    m["minuto"] = m["hora"].dt.tz_convert(ZONA).dt.floor("min")
    por_min = m.groupby(["destino", "minuto"], observed=True)["rtt_ms"].median().reset_index()
    por_min["hora_dia"] = por_min["minuto"].dt.hour
    filas = []
    for (destino, _), g in por_min.groupby(["destino", "hora_dia"], observed=True):
        med = g["rtt_ms"].median()
        mad = (g["rtt_ms"] - med).abs().median()
        if not mad or np.isnan(mad):
            continue
        z = 0.6745 * (g["rtt_ms"] - med) / mad
        sel = g[(z > umbral) & (g["rtt_ms"] - med >= minimo_ms)]
        for i, fila in sel.iterrows():
            filas.append({"minuto": fila["minuto"], "destino": str(destino), "rtt_mediano": fila["rtt_ms"],
                          "z": float(z[i])})
    return pd.DataFrame(filas, columns=["minuto", "destino", "rtt_mediano", "z"])


def episodio_pico(mon_valido: pd.DataFrame, atipicos: pd.DataFrame) -> dict:
    """Resume la hora (de un día) con más minutos atípicos frente a la misma hora de los demás días."""
    a = atipicos.assign(dia=atipicos["minuto"].dt.strftime("%d/%m"), hora=atipicos["minuto"].dt.hour)
    (dia, hora), minutos = a.groupby(["dia", "hora"]).size().idxmax(), int(a.groupby(["dia", "hora"]).size().max())
    m = mon_valido.assign(dia=mon_valido["hora"].dt.tz_convert(ZONA).dt.strftime("%d/%m"),
                          h=mon_valido["hora"].dt.tz_convert(ZONA).dt.hour)
    en_hora = m[m["h"] == hora]
    ep, ref = en_hora[en_hora["dia"] == dia], en_hora[en_hora["dia"] != dia]
    cf, cf_ref = ep[ep["destino"] == "1.1.1.1"]["rtt_ms"], ref[ref["destino"] == "1.1.1.1"]["rtt_ms"]
    ext = ep[ep["destino"].astype(str).isin(EXTERNOS)]["rtt_ms"]
    internos = ep[~ep["destino"].astype(str).isin(EXTERNOS)]["rtt_ms"]
    return {"dia": dia, "hora": int(hora), "minutos": minutos,
            "rtt_cf": float(cf.median()), "rtt_cf_ref": float(cf_ref.median()),
            "perdida_ext": 100 * float(ext.isna().mean()), "perdida_int": 100 * float(internos.isna().mean())}


RED_INTERNA = {"GW", "DNS-B", "DNS-D"}


def afectan_red_interna(eventos_df: pd.DataFrame) -> bool:
    """True si algún corte incluye la puerta de enlace o los DNS de la red (no solo el segmento del SGA)."""
    return any(RED_INTERNA & set(d.split(", ")) for d in eventos_df["destinos"])
