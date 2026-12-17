"""Entrega de datos al Tema 2: CSV de la campaña, sin direcciones internas.

Uso (después de `analizar.py`, porque lee sus salidas intermedias):
    .venv/bin/python entrega_tema2.py --version 2 --hasta 2026-12-16T19:30:00-05:00
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from analisis import cargar, linea_base, privacidad, visitas

AQUI = Path(__file__).resolve().parent
DESDE = pd.Timestamp("2026-12-01T00:00:00-05:00").tz_convert(cargar.ZONA)
SEGMENTO = {
    "GW": ("interno", "acceso (puerta de enlace)"),
    "DNS-B": ("interno", "núcleo de la red interna"),
    "DNS-D": ("interno", "núcleo de la red interna"),
    "DNS-C": ("interno", "segmento del SGA"),
    "SGA-I": ("interno", "segmento del SGA"),
    "1.1.1.1": ("externo", "resolutor público, ruta hasta el 14/12"),
    "1.1.1.1-R2": ("externo", "resolutor público, ruta desde el 15/12"),
    "IPERF": ("externo", "servidor iperf3 público (Ecuador)"),
    "LMS": ("externo", "plataforma de aprendizaje en la nube"),
}


def jitter_consecutivo(mon: pd.DataFrame) -> pd.Series:
    """Media de |RTT(i) − RTT(i−1)| entre sondas seguidas, ambas recibidas y del mismo bloque."""
    m = mon.sort_values("hora")
    grupos = m.groupby(["destino", "bloque_id"], observed=True)
    paso = grupos["hora"].diff()
    dif = grupos["rtt_ms"].diff().abs()
    return dif[paso <= pd.Timedelta("1.5s")].groupby(m["destino"], observed=True).mean()


def aportes(r: pd.DataFrame, wifi_mediano: float, wifi_min: float, wifi_max: float) -> pd.DataFrame:
    """Aporte aproximado de cada segmento al RTT, a partir de los RTT medios por destino."""
    n = r.loc[["DNS-B", "DNS-D"]]
    campus = (n["rtt_medio"] * n["enviadas"]).sum() / n["enviadas"].sum()
    filas = [
        ("campus (DNS-B y DNS-D)", campus, "RTT medio hacia DNS-B y DNS-D desde el cable"),
        ("acceso cableado (puerta de enlace)", r.loc["GW", "rtt_medio"], "RTT medio hacia GW"),
    ]
    for codigo, nombre in [("1.1.1.1", "1.1.1.1 (hasta el 14/12)"), ("1.1.1.1-R2", "1.1.1.1 (desde el 15/12)"),
                           ("IPERF", "SRV-IPERF3"), ("LMS", "el LMS")]:
        if codigo in r.index:
            filas.append((f"ruta externa hasta {nombre}", r.loc[codigo, "rtt_medio"] - campus,
                          f"RTT medio de {codigo.replace('IPERF', 'SRV-IPERF3')} menos campus"))
    filas.append(("acceso inalámbrico (mediana de las visitas válidas)", wifi_mediano,
                  "RTT mediano hacia la puerta de enlace por Wi-Fi menos por cable, a la misma hora; "
                  f"de {wifi_min:.1f} a {wifi_max:.1f} ms según la visita; provisional hasta la prueba de control"))
    d = pd.DataFrame(filas, columns=["segmento", "aporte_rtt_ms", "calculo"])
    d["aporte_rtt_ms"] = d["aporte_rtt_ms"].astype(float).round(2)
    return d


def capacidad(ip: pd.DataFrame, desde: pd.Timestamp, hasta: pd.Timestamp) -> pd.DataFrame:
    """Goodput por prueba y sentido, con las pruebas sin error de las 10:00 y las 17:00."""
    t = ip["inicio"].dt.tz_convert(cargar.ZONA)
    v = ip[(t >= desde) & (t <= hasta) & t.dt.hour.isin([10, 17]) & (ip["error"] == "")
           & ip["goodput_mbps"].notna()]
    g = v.groupby(["protocolo", "modo", "sentido"])
    d = g["goodput_mbps"].agg(pruebas="size", goodput_mediana_mbps="median", goodput_min_mbps="min",
                              goodput_max_mbps="max")
    for c in ["eficiencia_tcp_pct", "retardo_buffer_pct", "rtt_base_ms", "jitter_ms", "perdida_pct"]:
        d[c] = g[c].median()
    d = d.rename(columns={"jitter_ms": "jitter_udp_ms", "perdida_pct": "perdida_udp_pct"}).round(2).reset_index()
    d["servidor"] = d["protocolo"].str.upper().map(
        {"TCP": "SRV-IPERF3 (Ecuador)", "UDP": "SRV-UDP (Chile, ruta internacional)"})
    return d


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version", type=int, required=True)
    ap.add_argument("--hasta", required=True)
    ap.add_argument("--datos", type=Path, default=Path.home() / "TFG-mediciones/datos")
    ap.add_argument("--wifi", type=Path, default=Path.home() / "TFG-wifi-laptop/datos")
    ap.add_argument("--codigos", type=Path, default=Path.home() / "TFG-mediciones/codigos.toml")
    ap.add_argument("--salida", type=Path, default=AQUI.parent / "entrega_tema2")
    a = ap.parse_args(argv)
    hasta = pd.Timestamp(a.hasta).tz_convert(cargar.ZONA)

    codigos = cargar.cargar_codigos(a.codigos)
    ip = cargar.cargar_iperf3(a.datos)
    ip_todos = pd.concat([ip, cargar.cargar_iperf3(a.wifi)], ignore_index=True)
    def monitoreo(ruta):
        m = cargar.separar_cambio_ruta(cargar.cargar_monitoreo(ruta, codigos, DESDE))
        return cargar.aplicar_exclusiones(m[(m["hora"] >= DESDE) & (m["hora"] <= hasta)], ip_todos, DESDE, hasta)[0]
    cable, wifi = monitoreo(a.datos), monitoreo(a.wifi)

    r = linea_base.resumen_destino(cable).set_index("destino")
    tabla = pd.DataFrame({
        "destino": r.index, "tipo_destino": [SEGMENTO[d][0] for d in r.index],
        "segmento": [SEGMENTO[d][1] for d in r.index], "sondas": r["enviadas"].to_numpy(),
        "rtt_media_ms": r["rtt_medio"].round(2).to_numpy(), "rtt_mediana_ms": r["rtt_mediano"].round(2).to_numpy(),
        "rtt_p95_ms": r["rtt_p95"].round(2).to_numpy(), "rtt_p999_ms": r["rtt_p999"].round(2).to_numpy(),
        "rtt_min_ms": r["rtt_min"].round(2).to_numpy(), "ipdv_p999_menos_min_ms": r["ipdv"].round(2).to_numpy(),
        "jitter_consecutivo_ms": jitter_consecutivo(cable).reindex(r.index).round(2).to_numpy(),
        "perdida_pct": r["perdida_pct"].round(3).to_numpy(),
        "iplr_limite_sup_95": [f"{x:.2e}" for x in r["iplr_sup"]]})
    tabla["destino"] = tabla["destino"].replace({"IPERF": "SRV-IPERF3"})

    res = visitas.resumen_visitas(a.wifi, wifi)
    res = res[res["inicio"] <= hasta]
    y = visitas.contraste_visitas(res, wifi)[["visita", "rtt_medio", "ipdv_ms"]]
    v = res.merge(y, on="visita", how="left")
    por_visita = pd.DataFrame({
        "fecha": v["inicio"].dt.strftime("%Y-%m-%d"), "hora": v["inicio"].dt.strftime("%H:%M"), "punto": v["punto"],
        "franja": v["franja"], "valida": v["valida"].map({True: "si", False: "no"}), "motivo": v["motivo"].fillna(""),
        "banda": v["banda"], "rssi_dbm": v["rssi"], "mcs": v["mcs"], "tasa_nominal_mbps": v["tasa_nominal"],
        "goodput_bajada_mbps": v["goodput_bajada"].round(1), "goodput_subida_mbps": v["goodput_subida"].round(1),
        "rtt_gw_mediana_ms": v["rtt_gw_mediano"].round(2), "rtt_gw_media_ms": v["rtt_medio"].round(2),
        "ipdv_gw_ms": v["ipdv_ms"].round(1), "perdida_gw_pct": v["perdida_gw_pct"].round(2)})
    cmp = visitas.comparar_visitas_con_cable(res, cable, wifi).set_index("destino")
    gw = cmp.loc["GW"]

    archivos = {
        "retardo_perdida": tabla,
        "capacidad": capacidad(ip, DESDE, hasta),
        "aportes": aportes(r, gw["aporte_mediano"], gw["aporte_min"], gw["aporte_max"]),
        "wifi_por_visita": por_visita,
        "wifi_vs_cable": cmp.reset_index().replace({"destino": {"IPERF": "SRV-IPERF3"}}).round(2),
    }
    textos = {f"campana_v{a.version}_{n}.csv": d.to_csv(index=False) for n, d in archivos.items()}
    fugas = {n: f for n, t in textos.items() if (f := privacidad.buscar_fugas(t))}
    if fugas:
        print("FUGA DE DATOS, no se escribe nada:", fugas, file=sys.stderr)
        return 1
    for n, t in textos.items():
        (a.salida / n).write_text(t, encoding="utf-8")
    print("Listo:", ", ".join(textos))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
