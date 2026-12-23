"""Carga de los CSV del instrumento, códigos y exclusiones del análisis.

Los datos nunca se copian al repositorio: se leen desde ~/TFG-mediciones y
~/TFG-wifi-laptop. Las IP y los nombres reales se reemplazan por códigos con
la tabla de ~/TFG-mediciones/codigos.toml, que tampoco se versiona.
"""
from __future__ import annotations

import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

ZONA = "America/Guayaquil"


def _ts(texto: str) -> pd.Timestamp:
    return pd.Timestamp(texto).tz_convert(ZONA)


# Exclusiones del CLAUDE.md («Precauciones para el análisis»)
SGA_IP_PUBLICA = (_ts("2026-11-24T11:00:00-05:00"), _ts("2026-11-25T13:41:00-05:00"))
CABLE_DESCONECTADO = (_ts("2026-12-03T15:05:13-05:00"), _ts("2026-12-03T18:59:59.999-05:00"))
DNS_A_RETIRADO = _ts("2026-11-30T09:46:00-05:00")  # dejó de responder y DHCP lo reemplazó por DNS-D
# Entre el 14/12 a las 19:00 y el 15/12 a las 07:00 la ruta hacia 1.1.1.1 cambió (de 10 a 13 saltos y de unos
# 7 a unos 71 ms), sin cambio hacia 8.8.8.8 ni en la red interna: desde entonces es otra serie.
CAMBIO_RUTA_1111 = _ts("2026-12-15T00:00:00-05:00")
# El portátil se movió al comienzo de esta visita, antes de la sesión (lo confirmó Gabriel el 19/12): la señal
# bajó de -52 a -60 dBm a las 15:49 y desde las 15:50 es estable. Solo se usa el monitoreo desde entonces.
PORTATIL_MOVIDO = {"20261215-1547_P2": _ts("2026-12-15T15:50:00-05:00")}
MARGEN_CV8 = pd.Timedelta(seconds=5)
# Criterio fijado el 21/12/2026, antes de procesar esos datos (Capítulo II, diseño muestral): los días sin
# actividad académica, del 21/12/2026 al 03/01/2027, no forman parte de la línea base y se analizan aparte.
SIN_CLASES = (_ts("2026-12-21T00:00:00-05:00"), _ts("2027-01-03T23:59:59.999-05:00"))
# La línea base del componente A comprende los días con clases hasta el 22/12/2026. El monitoreo del equipo fijo
# de enero solo sirve de referencia simultánea para las visitas del componente B.
FIN_LINEA_BASE_A = _ts("2026-12-22T23:59:59.999-05:00")


def corte_componente_a(hasta: pd.Timestamp) -> pd.Timestamp:
    """Fecha de corte de las tablas del componente A: la del análisis, sin pasar del 22/12/2026."""
    return min(hasta.tz_convert(ZONA), FIN_LINEA_BASE_A)


def ultimo_dia_linea_base(hasta: pd.Timestamp) -> pd.Timestamp:
    """Último día con clases que entra en la línea base: la fecha que llevan las tablas del componente A."""
    dia = corte_componente_a(hasta)
    while dia.weekday() >= 5 or SIN_CLASES[0] <= dia <= SIN_CLASES[1]:
        dia -= pd.Timedelta(days=1)
    return dia


def cargar_codigos(ruta: Path) -> dict[str, str]:
    """Lee la tabla IP o nombre → código (sección [codigos])."""
    with open(ruta, "rb") as f:
        return dict(tomllib.load(f)["codigos"])


def _a_zona(serie: pd.Series) -> pd.Series:
    return pd.to_datetime(serie, utc=True, format="ISO8601").dt.tz_convert(ZONA)


def _codificar(serie: pd.Series, codigos: dict[str, str]) -> pd.Series:
    desconocidos = sorted(set(serie.unique()) - set(codigos))
    if desconocidos:
        raise KeyError(f"destinos sin código en codigos.toml: {', '.join(desconocidos)}")
    return serie.map(codigos)


def cargar_monitoreo(datos: Path, codigos: dict[str, str], desde: pd.Timestamp | None = None) -> pd.DataFrame:
    """Monitoreo segundo a segundo de todos los bloques (rtt_ms vacío = sonda perdida)."""
    partes = []
    for archivo in sorted((Path(datos) / "monitoreo").glob("*.csv")):
        bloque = archivo.stem
        if desde is not None and pd.Timestamp(bloque[:8]).date() < desde.date():
            continue
        df = pd.read_csv(archivo, dtype={"destino": str, "tipo_destino": str}, on_bad_lines="skip")
        df = df.dropna(subset=["destino", "tipo_destino"])
        df = df[(df["destino"] != "") & (df["tipo_destino"] != "")]
        df["bloque_id"] = bloque
        partes.append(df)
    if not partes:
        return pd.DataFrame(columns=["hora", "bloque_id", "destino", "tipo_destino", "rtt_ms"])
    mon = pd.concat(partes, ignore_index=True)
    # Un mismo bloque puede llegar dos veces (un .zip que cambia la «ñ» del nombre): cada sonda cuenta una vez
    mon = mon.drop_duplicates(subset=["hora", "destino"], keep="first")
    mon["hora"] = _a_zona(mon["hora"])
    mon["destino"] = _codificar(mon["destino"], codigos)
    mon["rtt_ms"] = pd.to_numeric(mon["rtt_ms"], errors="coerce")
    for col in ("bloque_id", "destino", "tipo_destino"):
        mon[col] = mon[col].astype("category")
    return mon[["hora", "bloque_id", "destino", "tipo_destino", "rtt_ms"]]


def separar_cambio_ruta(mon: pd.DataFrame) -> pd.DataFrame:
    """Desde el cambio de ruta del 15/12, las sondas a 1.1.1.1 pasan a la serie «1.1.1.1-R2»."""
    mon = mon.copy()
    destino = mon["destino"].astype(str)
    destino[(destino == "1.1.1.1") & (mon["hora"] >= CAMBIO_RUTA_1111)] = "1.1.1.1-R2"
    mon["destino"] = destino.astype("category")
    return mon


def cargar_sesiones(datos: Path) -> pd.DataFrame:
    ses = pd.read_csv(Path(datos) / "sesiones.csv", dtype=str, keep_default_na=False, on_bad_lines="skip")
    ses["inicio"] = _a_zona(ses["inicio_local"])
    for col in ("duracion_s", "rx_mb_sesion", "tx_mb_sesion", "ntp_sincronizado"):
        if col in ses:
            ses[col] = pd.to_numeric(ses[col], errors="coerce")
    return ses


def cargar_mtr(datos: Path) -> pd.DataFrame:
    """Saltos de mtr por sesión y destino (`mtr_saltos.csv`); `???` es un salto que no respondió."""
    m = pd.read_csv(Path(datos) / "mtr_saltos.csv", dtype={"host": str, "sesion_id": str}, on_bad_lines="skip")
    m["hora"] = _a_zona(m["hora"])
    for col in ("salto", "perdida_pct", "media_ms"):
        m[col] = pd.to_numeric(m[col], errors="coerce")
    return m


def cargar_iperf3(datos: Path) -> pd.DataFrame:
    ip = pd.read_csv(Path(datos) / "iperf3.csv", dtype={"error": str, "servidor": str}, keep_default_na=True,
                     on_bad_lines="skip")
    ip["inicio"] = _a_zona(ip["hora_inicio"])
    ip["fin"] = _a_zona(ip["hora_fin"])
    ip["error"] = ip["error"].fillna("")
    return ip


def _dentro(horas: pd.Series, inicios: np.ndarray, fines: np.ndarray) -> np.ndarray:
    """True si cada hora cae en alguno de los intervalos [inicio, fin] (pueden solaparse)."""
    if len(inicios) == 0:
        return np.zeros(len(horas), dtype=bool)
    orden = np.argsort(inicios)
    inicios, fines = inicios[orden], fines[orden]
    fin_acumulado = np.maximum.accumulate(fines)
    h = horas.to_numpy()
    idx = np.searchsorted(inicios, h, side="right") - 1
    resultado = np.zeros(len(h), dtype=bool)
    validos = idx >= 0
    resultado[validos] = h[validos] <= fin_acumulado[idx[validos]]
    return resultado


def aplicar_exclusiones(mon: pd.DataFrame, iperf3_todos: pd.DataFrame, desde: pd.Timestamp,
                        hasta: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Devuelve (monitoreo válido, sondas excluidas con su motivo).

    Lo posterior a `hasta` no entra en ninguno de los dos. Motivos, en orden de
    prioridad: piloto, sin_clases, cable_desconectado, sga_ip_publica, dns_a_retirado, cv8_iperf3.
    """
    desde, hasta = desde.tz_convert(ZONA), hasta.tz_convert(ZONA)
    mon = mon[mon["hora"] <= hasta]
    motivo = pd.Series("", index=mon.index, dtype=object)

    def marcar(mascara, nombre):
        motivo[(motivo == "") & mascara] = nombre

    marcar(mon["hora"] < desde, "piloto")
    marcar(mon["hora"].between(*SIN_CLASES), "sin_clases")
    marcar(mon["hora"].between(*CABLE_DESCONECTADO), "cable_desconectado")
    marcar((mon["destino"].astype(str) == "SGA-I") & (mon["hora"] >= SGA_IP_PUBLICA[0])
           & (mon["hora"] < SGA_IP_PUBLICA[1]), "sga_ip_publica")
    marcar((mon["destino"].astype(str) == "DNS-A") & (mon["hora"] >= DNS_A_RETIRADO), "dns_a_retirado")
    if len(iperf3_todos):
        ini = (iperf3_todos["inicio"].dt.tz_convert(ZONA) - MARGEN_CV8).to_numpy()
        fin = (iperf3_todos["fin"].dt.tz_convert(ZONA) + MARGEN_CV8).to_numpy()
        marcar(pd.Series(_dentro(mon["hora"], ini, fin), index=mon.index), "cv8_iperf3")

    excluidas = mon[motivo != ""].assign(motivo=motivo[motivo != ""])
    return mon[motivo == ""], excluidas


def cargar_web(datos: Path) -> pd.DataFrame:
    web = pd.read_csv(Path(datos) / "web.csv", dtype={"codigo_http": str, "error": str}, on_bad_lines="skip")
    web["hora"] = _a_zona(web["hora"])
    web["verificacion_tls"] = pd.to_numeric(web["verificacion_tls"], errors="coerce")
    web["error"] = web["error"].fillna("")
    return web
