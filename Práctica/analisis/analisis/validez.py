"""Validez de la campaña: sesiones, cobertura del monitoreo y criterios CV."""
from __future__ import annotations

import pandas as pd

from .cargar import SIN_CLASES, ZONA

HORAS_SESION = list(range(7, 13)) + list(range(14, 20))   # 12 sesiones por día hábil
FRANJAS = [(7, 12), (14, 19)]                              # monitoreo: 5 h + 5 h
CAMBIO_IPERF3 = pd.Timestamp("2026-12-02").date()          # 4 sesiones con iperf3 hasta el 01/12, 2 desde el 02/12


def horas_iperf3(fecha) -> list[int]:
    return [7, 10, 14, 17] if fecha < CAMBIO_IPERF3 else [10, 17]


def dias_habiles(desde: pd.Timestamp, hasta: pd.Timestamp) -> list:
    """Días de lunes a viernes con clases (sin el período de SIN_CLASES)."""
    sin_clases = (SIN_CLASES[0].date(), SIN_CLASES[1].date())
    return [d.date() for d in pd.bdate_range(desde.tz_convert(ZONA).date(), hasta.tz_convert(ZONA).date())
            if not sin_clases[0] <= d.date() <= sin_clases[1]]


def _hora_del_dia(fecha, hora: int, minuto: int = 0) -> pd.Timestamp:
    return pd.Timestamp(year=fecha.year, month=fecha.month, day=fecha.day, hour=hora, minute=minuto, tz=ZONA)


def resumen_sesiones(sesiones: pd.DataFrame, desde: pd.Timestamp, hasta: pd.Timestamp,
                     iperf3: pd.DataFrame | None = None) -> pd.DataFrame:
    """Sesiones programadas y ejecutadas por día hábil (solo `nota == automatica`)."""
    hasta = hasta.tz_convert(ZONA)
    sesiones = sesiones.assign(inicio=pd.to_datetime(sesiones["inicio"], utc=True).dt.tz_convert(ZONA))
    auto = sesiones[(sesiones["nota"] == "automatica") & (sesiones["inicio"] >= desde) & (sesiones["inicio"] <= hasta)]
    con_iperf = set(iperf3["sesion_id"]) if iperf3 is not None and len(iperf3) else set()
    filas = []
    for fecha in dias_habiles(desde, hasta):
        prog = [h for h in HORAS_SESION if _hora_del_dia(fecha, h) <= hasta]
        prog_ip = [h for h in horas_iperf3(fecha) if h in prog]
        del_dia = auto[auto["inicio"].dt.date == fecha]
        filas.append({
            "fecha": fecha,
            "programadas": len(prog),
            "ejecutadas": len(del_dia),
            "con_iperf3_programadas": len(prog_ip),
            "con_iperf3_ejecutadas": int(del_dia["sesion_id"].isin(con_iperf).sum()),
        })
    return pd.DataFrame(filas)


def _segundos_unicos(horas: pd.Series) -> pd.Series:
    return horas.dt.floor("s").drop_duplicates()


def cobertura_monitoreo(mon_crudo: pd.DataFrame, excluidas: pd.DataFrame, desde: pd.Timestamp,
                        hasta: pd.Timestamp) -> pd.DataFrame:
    """Horas de monitoreo programadas, medidas (≥1 sonda en ese segundo) y excluidas por el cable."""
    hasta = hasta.tz_convert(ZONA)
    medidos = _segundos_unicos(mon_crudo["hora"])
    cable = _segundos_unicos(excluidas.loc[excluidas["motivo"] == "cable_desconectado", "hora"])
    filas = []
    for fecha in dias_habiles(desde, hasta):
        prog_s = 0.0
        for ini, fin in FRANJAS:
            a, b = _hora_del_dia(fecha, ini), min(_hora_del_dia(fecha, fin), hasta)
            prog_s += max((b - a).total_seconds(), 0.0)
        med = int((medidos.dt.date == fecha).sum())
        cab = int((cable.dt.date == fecha).sum())
        filas.append({
            "fecha": fecha,
            "horas_programadas": prog_s / 3600,
            "horas_medidas": med / 3600,
            "horas_excluidas_cable": cab / 3600,
            "horas_validas": (med - cab) / 3600,
            "horas_sin_datos": max(prog_s - med, 0) / 3600,
        })
    return pd.DataFrame(filas)


DIAS_SEMANA = ["lunes", "martes", "miércoles", "jueves", "viernes"]


def cobertura_dia_franja(mon_crudo: pd.DataFrame, excluidas: pd.DataFrame, desde: pd.Timestamp,
                         hasta: pd.Timestamp) -> pd.DataFrame:
    """Horas de monitoreo programadas y válidas por día de la semana y franja (cuarta y quinta revisión, A1)."""
    hasta = hasta.tz_convert(ZONA)
    medidos = _segundos_unicos(mon_crudo["hora"])
    sin_cable = excluidas.loc[excluidas["motivo"] == "cable_desconectado", "hora"]
    validos = medidos[~medidos.isin(_segundos_unicos(sin_cable))] if len(sin_cable) else medidos
    filas = {(d, f): {"dias": 0, "horas_programadas": 0.0, "horas_validas": 0.0}
             for d in DIAS_SEMANA for f in ("mañana", "tarde")}
    for fecha in dias_habiles(desde, hasta):
        dia = DIAS_SEMANA[fecha.weekday()]
        for (ini, fin), franja in zip(FRANJAS, ("mañana", "tarde")):
            a, b = _hora_del_dia(fecha, ini), min(_hora_del_dia(fecha, fin), hasta)
            prog = max((b - a).total_seconds(), 0.0)
            if prog == 0:
                continue
            f = filas[(dia, franja)]
            f["dias"] += 1
            f["horas_programadas"] += prog / 3600
            f["horas_validas"] += int(((validos >= a) & (validos < b)).sum()) / 3600
    cob = pd.DataFrame.from_dict(filas, orient="index")
    cob.index = pd.MultiIndex.from_tuples(cob.index, names=["dia", "franja"])
    cob["pct"] = 100 * cob["horas_validas"] / cob["horas_programadas"].where(cob["horas_programadas"] > 0)
    return cob


def activaciones_cv(sesiones: pd.DataFrame, iperf3: pd.DataFrame, excluidas: pd.DataFrame,
                    desde: pd.Timestamp, hasta: pd.Timestamp) -> pd.DataFrame:
    """Casos en que se activó cada criterio de validez en la campaña (componente A)."""
    auto = sesiones[(sesiones["nota"] == "automatica") & (sesiones["inicio"] >= desde) & (sesiones["inicio"] <= hasta)]
    ip = iperf3[(iperf3["inicio"] >= desde) & (iperf3["inicio"] <= hasta)]
    fallidas = ip[ip["error"] != ""]
    version = pd.to_numeric(auto["version_script"], errors="coerce")
    ajeno = auto[auto["advertencias"].str.contains("tráfico ajeno", na=False) & (version >= 1.5)]
    filas = [
        {"criterio": "CV-4", "casos": len(fallidas),
         "detalle": f"pruebas iperf3 sin completar de {len(ip)}"},
        {"criterio": "CV-5", "casos": int((auto["ntp_sincronizado"] != 1).sum()),
         "detalle": f"sesiones sin reloj sincronizado de {len(auto)}"},
        {"criterio": "CV-7", "casos": len(ajeno),
         "detalle": "sesiones con tráfico ajeno superior a 10 MB"},
        {"criterio": "CV-8", "casos": int((excluidas["motivo"] == "cv8_iperf3").sum()),
         "detalle": "sondas de monitoreo a ±5 s de una prueba iperf3"},
    ]
    return pd.DataFrame(filas)
