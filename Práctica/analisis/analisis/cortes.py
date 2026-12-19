"""Cortes (rachas de sondas perdidas) y minutos atípicos del monitoreo."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .cargar import ZONA

HUECO_MAX = pd.Timedelta(seconds=5)       # más separación entre sondas corta la racha
UNION_EVENTOS = pd.Timedelta(seconds=2)   # rachas de distintos destinos a ≤ 2 s forman un evento
SEGMENTO_SGA = {"DNS-C", "SGA-I"}
EXTERNOS = {"1.1.1.1", "1.1.1.1-R2", "8.8.8.8", "IPERF", "LMS"}
DNS_RED = {"DNS-B", "DNS-C", "DNS-D"}
CAIDA_DNS = 600.0   # s: un DNS de la red sin respuesta más de 10 min es una caída del servicio, no un corte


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
    if destinos <= DNS_RED:
        return "DNS de la red"
    if destinos & SEGMENTO_SGA and destinos & EXTERNOS:
        return "SGA y externos"
    if destinos <= EXTERNOS:
        return "solo externos"
    return "otro"


def _unir(rachas: pd.DataFrame) -> list[dict]:
    """Une en un evento las rachas de distintos destinos que se solapan o distan 2 s o menos."""
    filas, actual = [], None
    for _, r in rachas.sort_values("inicio").iterrows():
        if actual is not None and r["inicio"] <= actual["fin"] + UNION_EVENTOS:
            actual["fin"] = max(actual["fin"], r["fin"])
            actual["destinos"].add(r["destino"])
        else:
            if actual is not None:
                filas.append(actual)
            actual = {"inicio": r["inicio"], "fin": r["fin"], "destinos": {r["destino"]}}
    if actual is not None:
        filas.append(actual)
    return filas


def eventos(mon_valido: pd.DataFrame, minimo: int = 3) -> pd.DataFrame:
    """Cortes: rachas de 3 o más sondas perdidas, unidas entre destinos.

    Las rachas de más de 10 min de los DNS de la red son caídas de ese servicio
    (16/12/2026): forman su propio evento («DNS de la red») y no absorben los
    cortes que ocurran mientras tanto.
    """
    partes = []
    for destino, grupo in mon_valido.groupby("destino", observed=True):
        r = rachas_perdidas(grupo, minimo)
        if len(r):
            partes.append(r.assign(destino=str(destino)))
    columnas = ["inicio", "fin", "duracion_s", "destinos", "alcance"]
    if not partes:
        return pd.DataFrame(columns=columnas)
    rachas = pd.concat(partes).reset_index(drop=True)
    caida = rachas["destino"].isin(DNS_RED) & (rachas["duracion_s"] > CAIDA_DNS)
    filas = _unir(rachas[~caida]) + _unir(rachas[caida])
    ev = pd.DataFrame(filas).sort_values("inicio").reset_index(drop=True)
    ev["duracion_s"] = (ev["fin"] - ev["inicio"]).dt.total_seconds() + 1
    ev["alcance"] = ev["destinos"].apply(_alcance)
    ev["destinos"] = ev["destinos"].apply(lambda d: ", ".join(sorted(d)))
    return ev[columnas]


def _z_robusto(valores: pd.Series) -> pd.Series:
    med = valores.median()
    mad = (valores - med).abs().median()
    if not mad or np.isnan(mad):
        return pd.Series(np.nan, index=valores.index)
    return 0.6745 * (valores - med) / mad


def minutos_atipicos(mon_valido: pd.DataFrame, umbral: float = 3.5, minimo_ms: float = 1.0) -> pd.DataFrame:
    """Minutos cuyo RTT mediano se aparta de los de la misma hora del día (z robusto con la MAD).

    Además del z, el minuto debe superar la mediana de su hora en al menos `minimo_ms`,
    para no marcar variaciones de centésimas de milisegundo sin efecto para el usuario,
    y apartarse también de los demás minutos de su propio día (mismo z), para no
    confundir un cambio de nivel que dura todo el día (una ruta nueva) con una degradación.
    """
    m = mon_valido.dropna(subset=["rtt_ms"]).copy()
    m["minuto"] = m["hora"].dt.tz_convert(ZONA).dt.floor("min")
    por_min = m.groupby(["destino", "minuto"], observed=True)["rtt_ms"].median().reset_index()
    por_min["hora_dia"] = por_min["minuto"].dt.hour
    por_min["dia"] = por_min["minuto"].dt.date
    por_min["z"] = por_min.groupby(["destino", "hora_dia"], observed=True)["rtt_ms"].transform(_z_robusto)
    por_min["z_dia"] = por_min.groupby(["destino", "dia"], observed=True)["rtt_ms"].transform(_z_robusto)
    por_min["exceso"] = por_min["rtt_ms"] - por_min.groupby(["destino", "hora_dia"], observed=True)["rtt_ms"] \
        .transform("median")
    sel = por_min[(por_min["z"] > umbral) & (por_min["exceso"] >= minimo_ms) & (por_min["z_dia"] > umbral)]
    return pd.DataFrame({"minuto": sel["minuto"], "destino": sel["destino"].astype(str),
                         "rtt_mediano": sel["rtt_ms"], "z": sel["z"].astype(float)}).reset_index(drop=True)


def episodios_pico(mon_valido: pd.DataFrame, atipicos: pd.DataFrame, n: int = 2) -> list[dict]:
    """Las `n` horas con más minutos atípicos, una por día, frente a la misma hora de los demás días.

    El RTT hacia 1.1.1.1 se compara solo con los días de su misma ruta, que cambió el 15/12.
    """
    if atipicos.empty:
        return []
    a = atipicos.assign(dia=atipicos["minuto"].dt.strftime("%d/%m"), hora=atipicos["minuto"].dt.hour)
    horas = a.groupby(["dia", "hora"]).size().rename("minutos").reset_index()
    horas = horas.sort_values("minutos", ascending=False, kind="stable").drop_duplicates("dia").head(n)
    tz = mon_valido["hora"].dt.tz_convert(ZONA)
    m = mon_valido.assign(dia=tz.dt.strftime("%d/%m"), h=tz.dt.hour, destino=mon_valido["destino"].astype(str))
    salida = []
    for e in horas.itertuples():
        en_hora = m[m["h"] == e.hora]
        ep, ref = en_hora[en_hora["dia"] == e.dia], en_hora[en_hora["dia"] != e.dia]
        ruta = "1.1.1.1-R2" if (ep["destino"] == "1.1.1.1-R2").any() else "1.1.1.1"
        ext = ep["destino"].isin(EXTERNOS)
        salida.append({
            "dia": e.dia, "hora": int(e.hora), "minutos": int(e.minutos),
            "rtt_cf": float(ep.loc[ep["destino"] == ruta, "rtt_ms"].median()),
            "rtt_cf_ref": float(ref.loc[ref["destino"] == ruta, "rtt_ms"].median()),
            "perdida_ext": 100 * float(ep.loc[ext, "rtt_ms"].isna().mean()),
            "perdida_int": 100 * float(ep.loc[~ext, "rtt_ms"].isna().mean())})
    return salida


RED_INTERNA = {"GW", "DNS-B", "DNS-D"}


def afectan_red_interna(eventos_df: pd.DataFrame) -> bool:
    """True si algún corte incluye la puerta de enlace o los DNS de la red (no solo el segmento del SGA).

    Las caídas de los DNS de la red («DNS de la red») se informan aparte y no cuentan aquí.
    """
    cortes_ = eventos_df[eventos_df["alcance"] != "DNS de la red"] if "alcance" in eventos_df else eventos_df
    return any(RED_INTERNA & set(d.split(", ")) for d in cortes_["destinos"])


def episodios(eventos_df: pd.DataFrame, separacion: pd.Timedelta = pd.Timedelta(minutes=30)) -> pd.DataFrame:
    """Agrupa los cortes del mismo alcance separados por `separacion` o menos (para la tabla de la tesis)."""
    columnas = ["inicio", "fin", "cortes", "duracion_total_s", "duracion_max_s", "destinos", "alcance"]
    if eventos_df.empty:
        return pd.DataFrame(columns=columnas)
    filas, actual = [], None
    for _, e in eventos_df.sort_values("inicio").iterrows():
        if (actual is not None and e["alcance"] == actual["alcance"]
                and e["inicio"] - actual["fin"] <= separacion and e["inicio"].date() == actual["fin"].date()):
            actual["fin"] = max(actual["fin"], e["fin"])
            actual["cortes"] += 1
            actual["duracion_total_s"] += e["duracion_s"]
            actual["duracion_max_s"] = max(actual["duracion_max_s"], e["duracion_s"])
            actual["destinos"] |= set(e["destinos"].split(", "))
        else:
            if actual is not None:
                filas.append(actual)
            actual = {"inicio": e["inicio"], "fin": e["fin"], "cortes": 1, "duracion_total_s": e["duracion_s"],
                      "duracion_max_s": e["duracion_s"], "destinos": set(e["destinos"].split(", ")),
                      "alcance": e["alcance"]}
    filas.append(actual)
    ep = pd.DataFrame(filas)
    ep["destinos"] = ep["destinos"].apply(lambda d: ", ".join(sorted(d)))
    return ep[columnas]
