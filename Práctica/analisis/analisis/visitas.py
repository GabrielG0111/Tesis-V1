"""Resumen de las visitas Wi-Fi del portátil (componente B) y comparación con el cable."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .cargar import ZONA, cargar_iperf3, cargar_sesiones

DESTINOS_COMUNES = ["GW", "DNS-B", "DNS-C", "SGA-I", "1.1.1.1", "IPERF", "LMS"]


def _leer_env(ruta: Path) -> dict[str, str]:
    pares = {}
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if "=" in linea:
            clave, valor = linea.split("=", 1)
            pares[clave.strip()] = valor.strip()
    return pares


def _resumen_monitoreo(mon: pd.DataFrame) -> pd.DataFrame:
    g = mon.groupby("destino", observed=True)["rtt_ms"]
    return pd.DataFrame({
        "rtt_mediano": g.median(),
        "rtt_p99": g.quantile(0.99),
        "perdida_pct": g.apply(lambda s: 100 * s.isna().mean()),
        "sondas": g.size(),
    })


def resumen_visitas(wifi: Path, mon_wifi_valido: pd.DataFrame) -> pd.DataFrame:
    """Una fila por visita (carpetas visitas/<fecha-hora>_P*)."""
    wifi = Path(wifi)
    ses = cargar_sesiones(wifi)
    ses = ses[ses["nota"] == "visita"]
    ind = pd.read_csv(wifi / "wifi.csv", dtype=str)
    ip = cargar_iperf3(wifi)
    filas = []
    for carpeta in sorted((wifi / "visitas").glob("*_P*")):
        env = _leer_env(carpeta / "sesion.env")
        inicio = pd.Timestamp(env["inicio"]).tz_convert(ZONA)
        fin = pd.Timestamp(env["fin"]).tz_convert(ZONA)
        resumen = pd.read_csv(carpeta / "resumen_wifi.csv").iloc[0]
        sesion = ses[(ses["inicio"] >= inicio) & (ses["inicio"] <= fin)]
        sid = sesion["sesion_id"].iloc[0] if len(sesion) else None
        w = ind[ind["sesion_id"] == sid]
        tcp = ip[(ip["sesion_id"] == sid) & (ip["protocolo"] == "TCP") & (ip["modo"] == "individual")]
        mon = mon_wifi_valido[(mon_wifi_valido["hora"] >= inicio) & (mon_wifi_valido["hora"] <= fin)]
        gw = _resumen_monitoreo(mon[mon["destino"] == "GW-W"]) if len(mon) else pd.DataFrame()

        def goodput(sentido):
            v = tcp.loc[tcp["sentido"] == sentido, "goodput_mbps"]
            return float(v.iloc[0]) if len(v) else float("nan")

        filas.append({
            "visita": env.get("visita", carpeta.name), "punto": env.get("punto"), "lugar": env.get("lugar"),
            "inicio": inicio, "fin": fin, "duracion_min": (fin - inicio).total_seconds() / 60,
            "cambio_bssid": env.get("bssid_inicio") != env.get("bssid_fin"),
            "rssi": float(resumen["rssi"]), "canal": int(resumen["canal"]), "ancho": int(resumen["ancho"]),
            "mcs": int(resumen["mcs"]), "tasa_nominal": float(resumen["tasa_nominal"]),
            "tx_paquetes": int(w["tx_paquetes_sesion"].iloc[0]) if len(w) else 0,
            "tx_reintentos": int(w["tx_reintentos_sesion"].iloc[0]) if len(w) else 0,
            "goodput_bajada": goodput("bajada"), "goodput_subida": goodput("subida"),
            "rtt_gw_mediano": float(gw["rtt_mediano"].iloc[0]) if len(gw) else float("nan"),
            "rtt_gw_p99": float(gw["rtt_p99"].iloc[0]) if len(gw) else float("nan"),
            "perdida_gw_pct": float(gw["perdida_pct"].iloc[0]) if len(gw) else float("nan"),
        })
    return pd.DataFrame(filas)


def comparar_con_cable(visita: pd.Series, mon_cable: pd.DataFrame, mon_wifi: pd.DataFrame) -> pd.DataFrame:
    """RTT mediano y pérdida por destino en la ventana de la visita, por Wi-Fi y por cable.

    El gateway de cada red se compara como «GW». El aporte del Wi-Fi es la
    diferencia entre las medianas (Capítulo II).
    """
    def ventana(mon):
        m = mon[(mon["hora"] >= visita["inicio"]) & (mon["hora"] <= visita["fin"])].copy()
        m["destino"] = m["destino"].astype(str).replace({"GW-W": "GW"})
        return _resumen_monitoreo(m[m["destino"].isin(DESTINOS_COMUNES)])

    w, c = ventana(mon_wifi), ventana(mon_cable)
    comp = w[["rtt_mediano", "perdida_pct"]].merge(c[["rtt_mediano", "perdida_pct"]], left_index=True,
                                                   right_index=True, suffixes=("_w", "_c"))
    comp = comp.rename(columns={"rtt_mediano_w": "rtt_wifi", "rtt_mediano_c": "rtt_cable",
                                "perdida_pct_w": "perdida_wifi", "perdida_pct_c": "perdida_cable"})
    comp["aporte_wifi"] = comp["rtt_wifi"] - comp["rtt_cable"]
    orden = [d for d in DESTINOS_COMUNES if d in comp.index]
    return comp.loc[orden].reset_index().rename(columns={"index": "destino"})
