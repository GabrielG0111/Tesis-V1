"""Disección de las capturas de la campaña (OE3): tablas, cifras y datos de la figura del Capítulo III.

Uso (después de `analizar.py`, porque lee de sus salidas qué visitas son válidas):
    .venv/bin/python disecar.py                       # misma fecha de corte que analizar.py
    .venv/bin/python disecar.py --hasta 2027-01-07T19:30-05:00

Necesita tshark (el del sistema o el extraído en ~/.local/opt/tshark) y la sección [servicios] de codigos.toml.
Termina con código 1 si alguna salida contiene una IP, un MAC o un nombre real.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from analisis import capturas, cargar
from analisis.privacidad import buscar_fugas
from analisis.salidas import entero, escribir_cifras, num, tabla_latex
from analizar import AQUI, DESDE, FUENTE_CAMPANA, columnas, fecha_larga

NOMBRES = {"SGA-I": "SGA, dirección interna", "SGA-P": "SGA, dirección pública",
           "LMS": "Plataforma de aprendizaje (LMS)", "WEB-I": "Sitio web institucional",
           "CDN": "Red de distribución de contenidos", "BUSC": "Buscador", "ENC": "Enciclopedia en línea",
           "VIDEO": "Plataforma de video", "SGA-P2": "SGA, segunda dirección pública"}
CORTOS = {"SGA-I": "SGA (interna)", "SGA-P": "SGA (pública)", "LMS": "LMS", "WEB-I": "Sitio institucional",
          "CDN": "Red de contenidos", "BUSC": "Buscador", "ENC": "Enciclopedia"}
FASES = ["t_dns_ms", "t_tcp_ms", "t_tls_ms", "t_espera_ms", "t_transferencia_ms", "t_total_ms"]
PARTES = ["red_ms", "servidor_ms", "transferencia_ms", "cliente_ms"]


def cargar_componente(raiz: Path, sesiones: set[str], servicios: dict[str, str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(conexiones de la captura, conexiones unidas a su fila de curl y con respuesta 200)."""
    con = capturas.leer_capturas(raiz / "capturas", sesiones)
    con["servicio"] = [capturas.servicio(h, i, servicios) for h, i in zip(con["host"], con["ip"])]
    web = cargar.cargar_web(raiz)
    web = web[web["sesion_id"].isin(sesiones)].copy()
    ip = web["ip_forzada"].fillna("").where(web["ip_forzada"].fillna("") != "", web["ip_remota"].fillna(""))
    host = web["url"].str.extract(r"https?://([^/:]+)")[0]
    web["servicio"] = [capturas.servicio(h, i, servicios) for h, i in zip(host, ip)]
    m = capturas.unir_web(web, con)
    return con, capturas.atribuir(m[m["codigo_http"] == "200"])


def filas_fases(m: pd.DataFrame, titulo: str, omitir: tuple[str, ...]) -> list[list[str]]:
    filas = [[titulo] + [""] * 7]
    for s in NOMBRES:
        x = m[m["servicio"] == s]
        if x.empty or s in omitir:
            continue
        servidor = 100 * (x["servidor_ms"] / x["t_total_ms"]).median()
        filas.append([NOMBRES[s]] + [num(x[f].median(), 0) for f in FASES] + [f"{num(servidor, 0)}~\\%"])
    return filas


def filas_anomalias(a: pd.DataFrame, titulo: str) -> list[list[str]]:
    a = a.set_index("servicio")
    filas = [[titulo] + [""] * 6]
    for s in [n for n in NOMBRES if n in a.index]:
        r = a.loc[s]
        filas.append([NOMBRES[s], entero(r.conexiones), entero(r.segmentos), f"{num(r.retransmitidos_pct, 2)}~\\%",
                      f"{num(r.desordenados_pct, 2)}~\\%", num(r.rtt_ms, 1), f"{num(r.anticipado_pct, 0)}~\\%"])
    return filas


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--datos", type=Path, default=Path.home() / "TFG-mediciones/datos")
    ap.add_argument("--wifi", type=Path, default=Path.home() / "TFG-wifi-laptop/datos")
    ap.add_argument("--codigos", type=Path, default=Path.home() / "TFG-mediciones/codigos.toml")
    ap.add_argument("--hasta", default="2026-12-18T19:30:00-05:00")
    ap.add_argument("--salida", type=Path, default=AQUI / "../../Escrito/Capítulos/resultados")
    args = ap.parse_args(argv)
    hasta = pd.Timestamp(args.hasta).tz_convert(cargar.ZONA)
    salida, intermedias = args.salida.resolve(), AQUI / "salidas"
    fuente = FUENTE_CAMPANA.format(corte=fecha_larga(hasta))
    servicios = capturas.cargar_servicios(args.codigos)

    ses = cargar.cargar_sesiones(args.datos)
    hasta_a = cargar.corte_componente_a(hasta)   # el componente A se cierra el 22/12, sin los días sin clases
    ids_cable = set(ses.loc[ses["inicio"].between(DESDE, hasta_a) & ~ses["inicio"].between(*cargar.SIN_CLASES),
                            "sesion_id"])
    vis = pd.read_csv(intermedias / "visitas.csv", dtype={"sesion_id": str, "valida": str})
    vis = vis[(vis["valida"] == "True") & (pd.to_datetime(vis["inicio"], utc=True) <= hasta)]
    con, uni = cargar_componente(args.datos, ids_cable, servicios)
    con_w, uni_w = cargar_componente(args.wifi, set(vis["sesion_id"]), servicios)
    ip = cargar.cargar_iperf3(args.datos)
    ip = ip[ip["inicio"].between(DESDE, hasta_a) & ~ip["inicio"].between(*cargar.SIN_CLASES)]
    ventana = capturas.ventana_subida(ip)

    # --- Tablas ---------------------------------------------------------------
    # La segunda dirección del SGA presenta un certificado vencido desde el 10/12 y no la entrega ningún resolutor
    filas = (filas_fases(uni, f"Acceso cableado ({uni['sesion_id'].nunique()} sesiones)", ("SGA-P2", "VIDEO"))
             + filas_fases(uni_w, f"Acceso inalámbrico ({uni_w['sesion_id'].nunique()} visitas válidas)", ("SGA-P2",)))
    t_fases = tabla_latex(
        pd.DataFrame(filas), ["Servicio", "DNS", "TCP", "TLS", "Espera", "Transf.", "Total", "Serv."],
        "Retardo por fases de los servicios en la campaña (medianas, en ms).", "tab:campana_fases", fuente,
        "el total es la mediana de los tiempos totales y no la suma de las medianas. «Serv.»: parte del total "
        "que procede del servidor, según la atribución de esta sección. El acceso cableado no incluye la "
        "plataforma de video, que tiene filtrada.", alineacion=columnas(8, 0.27))
    an, an_w = capturas.anomalias(con), capturas.anomalias(con_w)
    filas = filas_anomalias(an, "Acceso cableado") + filas_anomalias(an_w, "Acceso inalámbrico")
    t_anom = tabla_latex(
        pd.DataFrame(filas), ["Servicio", "Conex.", "Segm.", "Retr.", "Desord.", "RTT (ms)", "Acuse ant."],
        "Anomalías de TCP en las conexiones a los servicios durante la campaña.", "tab:campana_anomalias", fuente,
        "conexiones, segmentos con datos que envía el servidor y porcentaje de ellos retransmitido y fuera de "
        "orden, según tshark. RTT: mediana del saludo TCP. «Acuse ant.» (anticipado): conexiones en las que el primer segmento del "
        "saludo TLS recibió su acuse antes de media ida y vuelta.", alineacion=columnas(7, 0.27))

    # --- Datos de la figura ----------------------------------------------------
    fig = pd.DataFrame([{"servicio": CORTOS[s], **{p.removesuffix("_ms"): round(
        uni.loc[uni["servicio"] == s, p].median(), 1) for p in PARTES}} for s in CORTOS])
    fig["y"] = range(len(fig), 0, -1)

    # --- Cifras ----------------------------------------------------------------
    def tot(c: pd.DataFrame, col: str, de: str) -> float:
        return 100 * c[col].sum() / c[de].sum()

    medianas = uni.groupby("servicio")[["servidor_tls_ms", "t_tls_ms", "t_espera_ms", "servidor_ms", "red_ms",
                                         "cliente_ms", "vueltas", "t_transferencia_ms", "bytes", "t_total_ms",
                                         "rtt_ms"]].median()
    goodput = ip[(ip["modo"] == "individual") & (ip["sentido"] == "bajada")
                 & (ip["protocolo"].str.upper() == "TCP")]["goodput_mbps"].median()
    ideal = medianas["bytes"] * 8 / (goodput * 1000)  # bytes·8 / (Mbit/s·1000) = ms
    dif = (uni["t_tcp_ms"] - uni["rtt_ms"]).median()
    si = an[an["anticipado_pct"] > 50]
    no = an[an["anticipado_pct"] <= 50]
    si_con = con[con["servicio"].isin(si["servicio"])]
    si_w = con_w[con_w["servicio"].isin(set(si["servicio"]) - {"SGA-P2"})]
    web, lms, sga = medianas.loc["WEB-I"], medianas.loc["LMS"], medianas.loc["SGA-I"]
    cifras = {
        "CapSesiones": str(con["sesion_id"].nunique()), "CapConexiones": entero(len(con)),
        "CapVisitas": str(con_w["sesion_id"].nunique()), "CapConexionesWifi": entero(len(con_w)),
        "CapDifCurl": num(dif, 2), "CapTLSPct": num(100 * con["tls13"].mean(), 1),
        "CapRetrans": num(tot(con, "retransmitidos_srv", "segmentos_srv"), 2),
        "CapDesorden": num(tot(con, "desordenados_srv", "segmentos_srv"), 2),
        "CapRetransWifi": num(tot(con_w, "retransmitidos_srv", "segmentos_srv"), 2),
        "CapDesordenWifi": num(tot(con_w, "desordenados_srv", "segmentos_srv"), 2),
        "CapRetransCli": num(tot(con, "retransmitidos_cli", "segmentos_cli"), 2),
        "CapRetransCliWifi": num(tot(con_w, "retransmitidos_cli", "segmentos_cli"), 2),
        "CapVentana": str(int(an["ventana"].sum() + an_w["ventana"].sum())),
        "CapWebTLS": num(web["t_tls_ms"], 0), "CapWebTLSServidor": num(web["servidor_tls_ms"], 0),
        "CapWebRTT": num(web["rtt_ms"], 0), "CapWebServidor": num(web["servidor_ms"], 0),
        "CapWebTotal": num(web["t_total_ms"], 0), "CapWebTransf": num(web["t_transferencia_ms"], 0),
        "CapWebIdeal": num(ideal["WEB-I"], 0), "CapWebVueltas": num(web["vueltas"], 1),
        "CapWebDesordenConex": num(an.set_index("servicio").loc["WEB-I", "con_anomalia_pct"], 0),
        "CapLMSEspera": num(lms["t_espera_ms"], 0), "CapLMSServidor": num(lms["servidor_ms"], 0),
        "CapLMSTotal": num(lms["t_total_ms"], 0),
        "CapSGATotal": num(sga["t_total_ms"], 0), "CapSGAServidor": num(sga["servidor_ms"], 0),
        "CapSGARed": num(sga["red_ms"], 0), "CapSGATotalWifi":
            num(uni_w.loc[uni_w["servicio"] == "SGA-I", "t_total_ms"].median(), 0),
        "CapBuscRed": num(medianas.loc["BUSC", "red_ms"], 0), "CapBuscTotal": num(medianas.loc["BUSC", "t_total_ms"], 0),
        "CapEncVueltas": num(medianas.loc["ENC", "vueltas"], 1), "CapEncTransf":
            num(medianas.loc["ENC", "t_transferencia_ms"], 0), "CapEncIdeal": num(ideal["ENC"], 0),
        "CapBuscVueltas": num(medianas.loc["BUSC", "vueltas"], 1),
        "CapClienteCable": num(uni.loc[uni["servicio"] == "SGA-I", "cliente_ms"].median(), 0),
        "CapClienteWifi": num(uni_w.loc[uni_w["servicio"] == "SGA-I", "cliente_ms"].median(), 0),
        "CapAcuseServicios": str(len(si)), "CapAcuseSin": str(len(no)),
        "CapAcusePct": num(100 * si_con["acuse_anticipado"].mean(), 1),
        "CapAcuseSinPct": num(100 * con[con["servicio"].isin(no["servicio"])]["acuse_anticipado"].mean(), 1),
        "CapAcuseMs": num(si_con.loc[si_con["acuse_anticipado"], "acuse_parcial_ms"].median(), 2),
        "CapAcuseRTTMin": num(si.loc[si["servicio"] != "SGA-P2", "rtt_ms"].min(), 0),
        "CapAcuseRTTMax": num(si["rtt_ms"].max(), 0),
        "CapAcuseWifiPct": num(100 * si_w["acuse_anticipado"].mean(), 0),
        "CapAcuseWifiMs": num(si_w.loc[si_w["acuse_anticipado"], "acuse_parcial_ms"].median(), 1),
        "CapConfirmaRazon": num((si_con["confirmacion_ms"] / si_con["rtt_ms"]).median(), 2),
        "CapConfirmaRazonSin": num((con[con["servicio"].isin(no["servicio"])].eval("confirmacion_ms / rtt_ms")).median(), 2),
        "CapDsackPct": num(100 * si_con["dsack_srv"].mean(), 1),
        "CapVentanaPruebas": str(ventana["pruebas"]), "CapBDP": num(ventana["bdp_kb"], 0),
        "CapCwnd": num(ventana["cwnd_kb"], 0), "CapCwndRazon": num(ventana["razon"], 1),
        "CapVentanaSistema": entero(round(ventana["sistema_kb"])), "CapRetransIperf": num(ventana["retransmisiones"], 0),
    }

    # --- Escritura y verificación de privacidad --------------------------------
    (salida / "tab_fases.tex").write_text(t_fases, encoding="utf-8")
    (salida / "tab_anomalias.tex").write_text(t_anom, encoding="utf-8")
    fig.to_csv(salida / "fases_atribucion.csv", index=False)
    escribir_cifras(cifras, salida / "cifras_capturas.tex")
    pd.concat([an.assign(acceso="cable"), an_w.assign(acceso="wifi")]).to_csv(
        intermedias / "anomalias_tcp.csv", index=False)
    pd.concat([d.groupby("servicio")[FASES + PARTES + ["vueltas", "servidor_tls_ms"]].median().assign(acceso=n)
               for n, d in (("cable", uni), ("wifi", uni_w))]).to_csv(intermedias / "fases_servicios.csv")
    archivos = [salida / n for n in ("tab_fases.tex", "tab_anomalias.tex", "fases_atribucion.csv",
                                     "cifras_capturas.tex")]
    archivos += [intermedias / n for n in ("anomalias_tcp.csv", "fases_servicios.csv")]
    fugas = {a.name: f for a in archivos if (f := buscar_fugas(a.read_text(encoding="utf-8")))}
    if fugas:
        print("FUGA DE DATOS en las salidas:", fugas, file=sys.stderr)
        return 1
    print(f"Listo: {len(con)} conexiones por cable ({len(uni)} unidas a curl) y {len(con_w)} por Wi-Fi ({len(uni_w)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
