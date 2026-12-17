"""Visitas Wi-Fi del portátil (componente B): criterios de validez, resumen y comparación con el cable."""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from .cargar import ZONA, cargar_iperf3, cargar_sesiones

DESTINOS_COMUNES = ["GW", "DNS-B", "DNS-C", "SGA-I", "1.1.1.1", "1.1.1.1-R2", "IPERF", "LMS"]
PUNTOS = ["P1", "P2", "P3"]
FRANJAS = ["mañana", "tarde"]


def _leer_env(ruta: Path) -> dict[str, str]:
    pares = {}
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if "=" in linea:
            clave, valor = linea.split("=", 1)
            pares[clave.strip()] = valor.strip()
    return pares


def banda(freq_mhz: float) -> str:
    return "2,4 GHz" if freq_mhz < 3000 else "5 GHz"


def leer_asociacion(ruta: Path) -> pd.DataFrame:
    """Una fila por lectura de iw: hora, punto de acceso (BSSID) y frecuencia."""
    filas, t, bssid, freq = [], None, None, None

    def cerrar():
        if t is not None and bssid is not None:
            filas.append({"hora": t, "bssid": bssid, "freq": freq})

    for linea in Path(ruta).read_text(encoding="utf-8", errors="replace").splitlines():
        if linea.startswith("### "):
            cerrar()
            t, bssid, freq = pd.Timestamp(float(linea.split()[1]), unit="s", tz="UTC").tz_convert(ZONA), None, None
        elif m := re.match(r"Connected to ([0-9a-fA-F:]{17})", linea):
            bssid = m.group(1).lower()
        elif m := re.match(r"\s*freq:\s*([\d.]+)", linea):
            freq = freq if freq is not None else float(m.group(1))
    cerrar()
    return pd.DataFrame(filas, columns=["hora", "bssid", "freq"])


def referencias_puntos(wifi: Path) -> pd.DataFrame:
    """RSSI mediana, umbral del criterio CV-2 y banda de cada lugar, según el piloto del componente B."""
    filas = []
    for carpeta in sorted((Path(wifi) / "visitas").glob("clasificacion_*")):
        est = carpeta / "estabilidad.csv"
        if not est.exists():
            continue
        e = pd.read_csv(est).iloc[0]
        asoc = leer_asociacion(carpeta / "iw.log") if (carpeta / "iw.log").exists() else pd.DataFrame()
        freq = asoc["freq"].dropna().median() if len(asoc) else float("nan")
        filas.append({"lugar": e["lugar"], "rssi_ref": float(e["rssi_mediana"]),
                      "umbral_cv2": float(e["umbral_cv2"]), "banda_ref": banda(freq) if freq == freq else ""})
    return pd.DataFrame(filas, columns=["lugar", "rssi_ref", "umbral_cv2", "banda_ref"]).drop_duplicates(
        "lugar", keep="last").set_index("lugar")


def _criterios(fila: dict, ref: pd.DataFrame) -> list[str]:
    """Motivos de invalidez según CV-1, CV-2 y CV-3 (Capítulo II); lista vacía si la visita es válida."""
    motivos = []
    if str(fila["psm"]).lower() != "off":
        motivos.append("CV-1 (ahorro de energía activo)")
    if fila["lugar"] not in ref.index:
        motivos.append("CV-2 (lugar sin referencia del piloto)")
    else:
        r = ref.loc[fila["lugar"]]
        if r["banda_ref"] and fila["banda"] != r["banda_ref"]:
            motivos.append(f"CV-2 (asociada en {fila['banda']}; el piloto, en {r['banda_ref']})")
        elif abs(fila["rssi"] - r["rssi_ref"]) > r["umbral_cv2"]:
            motivos.append(f"CV-2 (RSSI {fila['rssi']:.0f} dBm frente a {r['rssi_ref']:.0f}, "
                           f"umbral {r['umbral_cv2']:.0f} dB)")
    if fila["cambio_en_sesion"]:
        motivos.append("CV-3 (cambio de punto de acceso durante la sesión)")
    return motivos


def _resumen_monitoreo(mon: pd.DataFrame) -> pd.DataFrame:
    g = mon.groupby("destino", observed=True)["rtt_ms"]
    return pd.DataFrame({
        "rtt_mediano": g.median(),
        "rtt_p99": g.quantile(0.99),
        "perdida_pct": g.apply(lambda s: 100 * s.isna().mean()),
        "sondas": g.size(),
    })


def resumen_visitas(wifi: Path, mon_wifi_valido: pd.DataFrame) -> pd.DataFrame:
    """Una fila por visita (carpetas visitas/<fecha-hora>_P*), con su validez según CV-1, CV-2 y CV-3.

    Si el punto de acceso cambia después de la sesión, la visita vale, pero su monitoreo termina en el
    primer cambio (`fin_monitoreo`).
    """
    wifi = Path(wifi)
    ref = referencias_puntos(wifi)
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
        s_ini = sesion["inicio"].iloc[0] if len(sesion) else pd.NaT
        s_fin = s_ini + pd.Timedelta(seconds=float(sesion["duracion_s"].iloc[0])) if len(sesion) else pd.NaT

        asoc = leer_asociacion(carpeta / "iw.log")
        cambios = asoc[asoc["bssid"] != asoc["bssid"].shift()].iloc[1:] if len(asoc) else asoc
        cambio_ap = cambios["hora"].iloc[0] if len(cambios) else pd.NaT
        cambio_en_sesion = bool(len(sesion) and (
            asoc[(asoc["hora"] >= s_ini) & (asoc["hora"] <= s_fin)]["bssid"].nunique() > 1
            or asoc[asoc["hora"] <= s_ini]["bssid"].tail(1).tolist()
            != asoc[(asoc["hora"] >= s_ini) & (asoc["hora"] <= s_fin)]["bssid"].head(1).tolist()))
        fin_mon = min(fin, cambio_ap) if pd.notna(cambio_ap) else fin
        freq = asoc["freq"].dropna().median() if len(asoc) else float("nan")

        w = ind[ind["sesion_id"] == sid]
        ancho = pd.to_numeric(resumen.get("ancho"), errors="coerce")
        if len(w) and "ancho_canal_mhz" in w and pd.notna(pd.to_numeric(w["ancho_canal_mhz"].iloc[0], errors="coerce")):
            ancho = float(w["ancho_canal_mhz"].iloc[0])
        tcp = ip[(ip["sesion_id"] == sid) & (ip["protocolo"] == "TCP") & (ip["modo"] == "individual")]
        mon = mon_wifi_valido[(mon_wifi_valido["hora"] >= inicio) & (mon_wifi_valido["hora"] < fin_mon)]
        gw = _resumen_monitoreo(mon[mon["destino"].astype(str) == "GW-W"]) if len(mon) else pd.DataFrame()

        def goodput(sentido):
            v = tcp.loc[tcp["sentido"] == sentido, "goodput_mbps"]
            return float(v.iloc[0]) if len(v) else float("nan")

        fila = {
            "visita": env.get("visita", carpeta.name), "punto": env.get("punto"), "lugar": env.get("lugar", ""),
            "inicio": inicio, "fin": fin, "fin_monitoreo": fin_mon, "duracion_min": (fin - inicio).total_seconds() / 60,
            "franja": "mañana" if inicio.hour < 13 else "tarde", "sesion_id": sid,
            "sesion_inicio": s_ini, "sesion_fin": s_fin,
            "cambio_ap": cambio_ap, "cambio_en_sesion": cambio_en_sesion,
            "rssi": float(resumen["rssi"]), "canal": int(resumen["canal"]),
            "banda": banda(freq) if freq == freq else ("2,4 GHz" if int(resumen["canal"]) <= 14 else "5 GHz"),
            "ancho": int(ancho) if pd.notna(ancho) else None,
            "mcs": int(resumen["mcs"]), "tasa_nominal": float(resumen["tasa_nominal"]), "psm": resumen.get("psm", ""),
            "tx_paquetes": int(w["tx_paquetes_sesion"].iloc[0]) if len(w) else 0,
            "tx_reintentos": int(w["tx_reintentos_sesion"].iloc[0]) if len(w) else 0,
            "goodput_bajada": goodput("bajada"), "goodput_subida": goodput("subida"),
            "rtt_gw_mediano": float(gw["rtt_mediano"].iloc[0]) if len(gw) else float("nan"),
            "rtt_gw_p99": float(gw["rtt_p99"].iloc[0]) if len(gw) else float("nan"),
            "perdida_gw_pct": float(gw["perdida_pct"].iloc[0]) if len(gw) else float("nan"),
        }
        fila["rssi_ref"] = float(ref.loc[fila["lugar"], "rssi_ref"]) if fila["lugar"] in ref.index else float("nan")
        motivos = _criterios(fila, ref)
        fila["valida"] = not motivos
        fila["motivo"] = "; ".join(motivos)
        filas.append(fila)
    return pd.DataFrame(filas)


def cobertura(res: pd.DataFrame, objetivo: int = 5) -> pd.DataFrame:
    """Visitas realizadas y válidas por punto y franja, frente al objetivo del diseño muestral."""
    idx = pd.MultiIndex.from_product([PUNTOS, FRANJAS], names=["punto", "franja"])
    if len(res):
        g = res.groupby(["punto", "franja"])["valida"]
        c = pd.DataFrame({"realizadas": g.size(), "validas": g.sum()}).reindex(idx, fill_value=0)
    else:
        c = pd.DataFrame({"realizadas": 0, "validas": 0}, index=idx)
    c = c.astype(int)
    c["faltan"] = (objetivo - c["validas"]).clip(lower=0)
    return c


def comparar_con_cable(visita: pd.Series, mon_cable: pd.DataFrame, mon_wifi: pd.DataFrame) -> pd.DataFrame:
    """RTT mediano y pérdida por destino en la ventana de la visita, por Wi-Fi y por cable.

    El gateway de cada red se compara como «GW». El aporte del Wi-Fi es la
    diferencia entre las medianas (Capítulo II). La ventana termina en el primer
    cambio de punto de acceso, si lo hubo.
    """
    fin = visita["fin_monitoreo"] if "fin_monitoreo" in visita and pd.notna(visita["fin_monitoreo"]) else visita["fin"]

    def ventana(mon):
        m = mon[(mon["hora"] >= visita["inicio"]) & (mon["hora"] <= fin)].copy()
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


def _ventana_visita(mon: pd.DataFrame, v: pd.Series) -> pd.DataFrame:
    fin = v["fin_monitoreo"] if pd.notna(v.get("fin_monitoreo")) else v["fin"]
    return mon[(mon["hora"] >= v["inicio"]) & (mon["hora"] <= fin)]


def contraste_visitas(res: pd.DataFrame, mon_wifi_valido: pd.DataFrame, destino: str = "GW-W") -> pd.DataFrame:
    """Veredicto Y.1541 (clases 0 y 1) hacia la puerta de enlace Wi-Fi en cada visita válida."""
    from .linea_base import resumen_destino
    from .y1541 import contraste

    filas = []
    for _, v in res[res["valida"]].iterrows():
        m = _ventana_visita(mon_wifi_valido, v)
        m = m[m["destino"].astype(str) == destino]
        if m.empty:
            continue
        r = resumen_destino(m)
        c = contraste(r).iloc[0]
        filas.append({"visita": v["visita"], "rtt_medio": float(r["rtt_medio"].iloc[0]),
                      "ipdv_ms": float(r["ipdv"].iloc[0]), "perdida_pct": float(r["perdida_pct"].iloc[0]),
                      "iptd": c["iptd"], "ipdv": c["ipdv"], "iplr": c["iplr"]})
    return pd.DataFrame(filas, columns=["visita", "rtt_medio", "ipdv_ms", "perdida_pct", "iptd", "ipdv", "iplr"])


def comparar_visitas_con_cable(res: pd.DataFrame, mon_cable: pd.DataFrame, mon_wifi: pd.DataFrame) -> pd.DataFrame:
    """Aporte del Wi-Fi por destino en el conjunto de visitas válidas: mediana, mínimo y máximo entre visitas."""
    partes = [comparar_con_cable(v, mon_cable, mon_wifi).assign(visita=v["visita"])
              for _, v in res[res["valida"]].iterrows()]
    if not partes:
        return pd.DataFrame(columns=["destino", "visitas", "rtt_wifi", "rtt_cable", "aporte_mediano",
                                     "aporte_min", "aporte_max", "perdida_wifi", "perdida_cable"])
    todo = pd.concat(partes, ignore_index=True)
    g = todo.groupby("destino")
    comp = pd.DataFrame({
        "visitas": g.size(), "rtt_wifi": g["rtt_wifi"].median(), "rtt_cable": g["rtt_cable"].median(),
        "aporte_mediano": g["aporte_wifi"].median(), "aporte_min": g["aporte_wifi"].min(),
        "aporte_max": g["aporte_wifi"].max(), "perdida_wifi": g["perdida_wifi"].median(),
        "perdida_cable": g["perdida_cable"].median()})
    orden = [d for d in DESTINOS_COMUNES if d in comp.index]
    return comp.loc[orden].reset_index()


def registro_markdown(res: pd.DataFrame, cob: pd.DataFrame, corte: str) -> str:
    """Registro de visitas para el repositorio (quinta revisión, C1): fecha, punto, validez y cobertura."""
    lineas = [
        "# Registro de visitas Wi-Fi (componente B)", "",
        f"Generado por `Práctica/analisis/analizar.py` con los datos hasta el {corte}. No lo edites a mano: "
        "se regenera cada vez que se corre el análisis.", "",
        "| Fecha | Hora | Punto | Lugar | Franja | Banda (canal) | RSSI (dBm) | Válida |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in res.sort_values("inicio").itertuples():
        if r.valida:
            validez = "Sí" + (" (cambio de punto de acceso después de la sesión)" if pd.notna(r.cambio_ap) else "")
        else:
            validez = "No: " + r.motivo
        rssi = f"{'−' if r.rssi < 0 else ''}{abs(r.rssi):.0f}"
        lineas.append(f"| {r.inicio.strftime('%d/%m/%Y')} | {r.inicio.strftime('%H:%M')} | {r.punto} | {r.lugar} | "
                      f"{r.franja} | {r.banda} ({r.canal}) | {rssi} | {validez} |")
    lineas += ["", "## Cobertura frente al diseño (5 visitas válidas por punto y franja, en días distintos)", "",
               "| Punto | Franja | Realizadas | Válidas | Faltan |", "|---|---|---|---|---|"]
    for (punto, franja), c in cob.iterrows():
        lineas.append(f"| {punto} | {franja} | {c.realizadas} | {c.validas} | {c.faltan} |")
    return "\n".join(lineas) + "\n"
