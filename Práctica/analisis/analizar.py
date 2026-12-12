"""Análisis de la campaña: produce las tablas, cifras y datos de figuras del Capítulo III.

Uso (desde Práctica/analisis):
    .venv/bin/python analizar.py                      # datos hasta la fecha de corte por defecto
    .venv/bin/python analizar.py --hasta 2026-12-22T19:30-05:00

Lee los datos fuera del repositorio y escribe solo resultados con códigos.
Termina con código 1 si alguna salida contiene una IP, un MAC o un nombre real.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from analisis import cargar, cortes, hallazgos, linea_base, validez, visitas, y1541
from analisis.privacidad import buscar_fugas
from analisis.salidas import entero, escribir_cifras, num, tabla_latex

AQUI = Path(__file__).resolve().parent
DESDE = pd.Timestamp("2026-12-01T00:00:00-05:00")
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
NOMBRES = {
    "GW": "Puerta de enlace (GW)", "DNS-B": "DNS-B", "DNS-D": "DNS-D",
    "DNS-C": "DNS-C (segmento del SGA)", "SGA-I": "SGA-I (segmento del SGA)",
    "1.1.1.1": "Resolutor 1.1.1.1", "IPERF": "Servidor iperf3 público", "LMS": "Plataforma de aprendizaje (LMS)",
}
INTERNOS = ["GW", "DNS-B", "DNS-D", "DNS-C", "SGA-I"]
EXTERNOS = ["1.1.1.1", "IPERF", "LMS"]
PERFIL = {"SGA-I": "sga", "1.1.1.1": "cf", "IPERF": "iperf", "LMS": "lms"}
FUENTE_CAMPANA = "Elaboración propia con los datos de la campaña, del 1 al {corte}"


def columnas(n: int, primera: float) -> str:
    """Primera columna fija y alineada a la izquierda; las demás, centradas y con ajuste de línea."""
    return (f"|>{{\\raggedright\\arraybackslash}}p{{{primera}\\textwidth}}|"
            + ">{\\centering\\arraybackslash}X|" * (n - 1))


def fecha_larga(t: pd.Timestamp) -> str:
    return f"{t.day} de {MESES[t.month - 1]} de {t.year}"


def cientifico(x: float) -> str:
    if x is None or math.isnan(x):
        return "--"
    if x == 0:
        return "$0$"
    e = int(math.floor(math.log10(abs(x))))
    m = x / 10 ** e
    if round(m, 1) >= 10:
        m, e = m / 10, e + 1
    return f"${num(m, 1).replace(',', '{,}')}\\times10^{{{e}}}$"


def ms(x: float, dec: int = 2) -> str:
    return f"{num(x, dec)}~ms"


def pct(x: float, dec: int = 3) -> str:
    return f"{num(x, dec)}~\\%"


def por_grupos(df: pd.DataFrame, columna: str, filas_fn) -> pd.DataFrame:
    """Arma filas de tabla con encabezados de grupo (destinos internos y externos)."""
    filas = []
    for titulo, grupo in (("Destinos internos", INTERNOS), ("Destinos externos", EXTERNOS)):
        sub = df[df[columna].isin(grupo)].set_index(columna).reindex([g for g in grupo if g in set(df[columna])])
        if sub.empty:
            continue
        filas.append([titulo] + [""] * (len(filas_fn(sub.iloc[0], sub.index[0])) - 1))
        for destino, fila in sub.iterrows():
            filas.append(filas_fn(fila, destino))
    return pd.DataFrame(filas)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--datos", type=Path, default=Path.home() / "TFG-mediciones/datos")
    ap.add_argument("--wifi", type=Path, default=Path.home() / "TFG-wifi-laptop/datos")
    ap.add_argument("--codigos", type=Path, default=Path.home() / "TFG-mediciones/codigos.toml")
    ap.add_argument("--hasta", default="2026-12-11T12:30:00-05:00")
    ap.add_argument("--salida", type=Path, default=AQUI / "../../Escrito/Capítulos/resultados")
    args = ap.parse_args(argv)

    hasta = pd.Timestamp(args.hasta).tz_convert(cargar.ZONA)
    salida = args.salida.resolve()
    salida.mkdir(parents=True, exist_ok=True)
    intermedias = AQUI / "salidas"
    intermedias.mkdir(exist_ok=True)
    corte_txt = fecha_larga(hasta)
    fuente = FUENTE_CAMPANA.format(corte=corte_txt)

    # --- Carga y exclusiones -------------------------------------------------
    codigos = cargar.cargar_codigos(args.codigos)
    mon_cable = cargar.cargar_monitoreo(args.datos, codigos, DESDE)
    mon_cable = mon_cable[(mon_cable["hora"] >= DESDE) & (mon_cable["hora"] <= hasta)]
    ip_cable = cargar.cargar_iperf3(args.datos)
    ip_wifi = cargar.cargar_iperf3(args.wifi)
    ip_todos = pd.concat([ip_cable, ip_wifi], ignore_index=True)
    valido, excluidas = cargar.aplicar_exclusiones(mon_cable, ip_todos, DESDE, hasta)
    mon_wifi = cargar.cargar_monitoreo(args.wifi, codigos, DESDE)
    valido_wifi, _ = cargar.aplicar_exclusiones(mon_wifi, ip_todos, DESDE, hasta)
    sesiones = cargar.cargar_sesiones(args.datos)
    web = cargar.cargar_web(args.datos)
    web = web[(web["hora"] >= DESDE) & (web["hora"] <= hasta)]
    ip_campana = ip_cable[(ip_cable["inicio"] >= DESDE) & (ip_cable["inicio"] <= hasta)]

    # --- Validez -------------------------------------------------------------
    res_ses = validez.resumen_sesiones(sesiones, DESDE, hasta, ip_cable)
    cob = validez.cobertura_monitoreo(mon_cable, excluidas, DESDE, hasta)
    cv = validez.activaciones_cv(sesiones, ip_cable, excluidas, DESDE, hasta).set_index("criterio")
    tabla_val = res_ses.merge(cob, on="fecha")
    filas = []
    for f in tabla_val.itertuples():
        filas.append([f.fecha.strftime("%d/%m"), f"{f.ejecutadas} de {f.programadas}",
                      f"{f.con_iperf3_ejecutadas} de {f.con_iperf3_programadas}",
                      f"{num(f.horas_validas, 1)} de {num(f.horas_programadas, 1)}"])
    tot = tabla_val.sum(numeric_only=True)
    filas.append(["\\textbf{Total}", f"\\textbf{{{int(tot.ejecutadas)} de {int(tot.programadas)}}}",
                  f"\\textbf{{{int(tot.con_iperf3_ejecutadas)} de {int(tot.con_iperf3_programadas)}}}",
                  f"\\textbf{{{num(tot.horas_validas, 1)} de {num(tot.horas_programadas, 1)}}}"])
    t_validez = tabla_latex(
        pd.DataFrame(filas), ["Día", "Sesiones", "Sesiones con iperf3", "Monitoreo válido (h)"],
        f"Sesiones y monitoreo del componente A en la campaña, hasta el {corte_txt} (parcial).",
        "tab:campana_validez", fuente,
        "ejecutadas de programadas. El 3 de diciembre, desde las 15:05, el equipo quedó sin conexión por la "
        "desconexión de su cable, y del 4 al 10 de diciembre, hasta las 12:00, estuvo apagado; esas horas no "
        "cuentan como monitoreo válido ni como pérdida de la red.",
        alineacion="|c|c|c|c|")

    # --- Línea base y Y.1541 -------------------------------------------------
    resumen = linea_base.resumen_destino(valido)
    contraste = y1541.contraste(resumen)
    por_bloque = y1541.contraste_por_bloque(valido)
    perfil = linea_base.perfil_horario(valido)
    goodput = linea_base.resumen_goodput(ip_cable, DESDE, hasta)

    t_lb = tabla_latex(
        por_grupos(resumen, "destino", lambda r, d: [NOMBRES[d], num(r.rtt_medio, 2), num(r.rtt_mediano, 2), num(r.rtt_p95, 2),
                                                     num(r.ipdv, 1), num(r.perdida_pct, 3), cientifico(r.iplr_sup)]),
        ["Destino", "RTT medio (ms)", "RTT mediano (ms)", "RTT p95 (ms)", "IPDV (ms)", "Pérdida (\\%)", "IPLR sup."],
        f"Retardo y pérdida por destino en la campaña del componente A, hasta el {corte_txt} (parcial).",
        "tab:campana_retardo", fuente,
        "monitoreo continuo por el acceso cableado, sin las sondas a $\\pm5$~s de una prueba iperf3 (criterio "
        "CV-8). IPDV, percentil 99,9 del RTT menos el mínimo (Ecuación~\\ref{eq:ipdv}); IPLR sup., límite "
        "superior de Clopper-Pearson al 95~\\% de la pérdida. DNS-D reemplaza a DNS-A desde el 1 de diciembre "
        "a las 14:00; DNS-A, que dejó de responder el 30 de noviembre, no se incluye.",
        alineacion=columnas(7, 0.21))

    franjas_iplr = por_bloque.groupby("destino")["iplr"].agg(lambda v: f"{(v == 'Cumple').sum()} de {len(v)}")
    t_y = tabla_latex(
        por_grupos(contraste.assign(franjas=contraste["destino"].map(franjas_iplr)), "destino",
                   lambda r, d: [NOMBRES[d], r.iptd, r.ipdv, r.iplr, r.franjas]),
        ["Destino", "IPTD ($\\leq 100$~ms)", "IPDV ($\\leq 50$~ms)", "IPLR ($\\leq 10^{-3}$)",
         "Franjas que cumplen el IPLR"],
        f"Contraste con los objetivos de las clases 0 y 1 de la Recomendación ITU-T Y.1541, hasta el {corte_txt} "
        "(parcial).", "tab:campana_y1541",
        "Elaboración propia con los datos de la campaña y los criterios de la Sección~\\ref{sec:procesamiento}",
        "veredicto conservador sobre el RTT de todo el periodo: cumple si el RTT medio, la IPDV o el límite "
        "superior de la pérdida no superan el objetivo; no cumple si superan el doble (para la pérdida, con el "
        "límite inferior de Clopper-Pearson); no concluyente en los demás casos. La última columna aplica el "
        "mismo veredicto a cada franja de monitoreo.",
        alineacion=columnas(5, 0.27))

    etiquetas_gp = {("individual", "bajada"): "Bajada", ("individual", "subida"): "Subida",
                    ("simultanea", "bajada"): "Simultánea, bajada", ("simultanea", "subida"): "Simultánea, subida"}
    gp = goodput.assign(et=[etiquetas_gp.get((m, s), f"{m} {s}") for m, s in zip(goodput["modo"], goodput["sentido"])])
    gp = gp.set_index("et").reindex([e for e in etiquetas_gp.values() if e in set(gp["et"])])
    t_gp = tabla_latex(
        pd.DataFrame([[e, str(int(r.n)), f"{num(r.mediana, 1)}~Mbit/s", f"{num(r.q1, 1)} a {num(r.q3, 1)}",
                       num(r.cv_entre_dias, 2)] for e, r in gp.iterrows()]),
        ["Prueba TCP", "Pruebas", "Mediana", "Rango intercuartílico (Mbit/s)", "CV entre días"],
        f"\\textit{{Goodput}} hacia el servidor público en la campaña, hasta el {corte_txt} (parcial).",
        "tab:campana_goodput", fuente,
        "solo las sesiones de las 10:00 y las 17:00, las únicas con iperf3 durante toda la campaña. CV entre "
        "días: desviación estándar de las medianas diarias dividida por su media.",
        alineacion=columnas(5, 0.24))

    # --- Cortes y anomalías --------------------------------------------------
    ev = cortes.eventos(valido)
    atipicos = cortes.minutos_atipicos(valido)
    ev_tabla = ev[(ev["duracion_s"] >= 10) | ev["alcance"].isin(["SGA y externos", "incluye GW"])]
    t_cortes = tabla_latex(
        pd.DataFrame([[r.inicio.strftime("%d/%m %H:%M:%S"), f"{num(r.duracion_s, 0)}~s", r.destinos, r.alcance]
                      for r in ev_tabla.itertuples()]),
        ["Inicio", "Duración", "Destinos sin respuesta", "Alcance"],
        f"Cortes de conectividad en la campaña del componente A, hasta el {corte_txt} (parcial).",
        "tab:campana_cortes", fuente,
        "un corte es una racha de tres o más sondas perdidas seguidas; las rachas de distintos destinos "
        "separadas por 2~s o menos forman un mismo corte. Se muestran los de 10~s o más y todos los que afectan a "
        "la vez al segmento del SGA y a los destinos externos. "
        + ("Al menos un corte incluyó la puerta de enlace o los DNS de la red." if cortes.afectan_red_interna(ev)
           else "En ninguno dejaron de responder la puerta de enlace ni los DNS de la red."),
        alineacion="|c|c|>{\\raggedright\\arraybackslash}X|c|")

    # --- Primera visita Wi-Fi ------------------------------------------------
    res_vis = visitas.resumen_visitas(args.wifi, valido_wifi)
    comp = visitas.comparar_con_cable(res_vis.iloc[0], valido, valido_wifi) if len(res_vis) else pd.DataFrame()
    nombres_vis = {**NOMBRES, "GW": "Puerta de enlace de cada red"}
    t_vis = tabla_latex(
        pd.DataFrame([[nombres_vis[r.destino], num(r.rtt_wifi, 1), num(r.rtt_cable, 2), num(r.aporte_wifi, 1),
                       num(r.perdida_wifi, 2), num(r.perdida_cable, 2)] for r in comp.itertuples()]),
        ["Destino", "RTT Wi-Fi (ms)", "RTT cable (ms)", "Aporte del Wi-Fi (ms)", "Pérdida Wi-Fi (\\%)",
         "Pérdida cable (\\%)"],
        "RTT mediano y pérdida de la primera visita (P1) frente al acceso cableado en la misma ventana.",
        "tab:primera_visita",
        "Elaboración propia con los datos de la visita del 1 de diciembre de 2026, de 11:13 a 11:43",
        "monitoreo continuo de ambos equipos, sin las sondas a $\\pm5$~s de una prueba iperf3. Aporte del "
        "Wi-Fi: diferencia entre las medianas (Sección~\\ref{sec:procesamiento}). Una sola visita: cifras de "
        "referencia, no de línea base.",
        alineacion=columnas(6, 0.25))

    # --- Matriz de hallazgos -------------------------------------------------
    ip_publico = ip_campana[ip_campana["servidor"].astype(str).str.contains("masnet")]
    matriz = hallazgos.matriz_hallazgos(por_bloque, ev, ip_publico, web)
    t_h = tabla_latex(
        pd.DataFrame([[r.codigo, f"{r.hallazgo}.\\newline\\textit{{Evidencia: {r.evidencia}.}}",
                       f"{num(r.probabilidad_pct, 0)}~\\%\\newline({r.probabilidad.lower()})",
                       r.impacto, f"\\textbf{{{r.criticidad}}}", r.recomendacion] for r in matriz.itertuples()]),
        ["Código", "Hallazgo", "Probabilidad", "Impacto", "Criticidad", "Recomendación"],
        f"Matriz de hallazgos preliminar, hasta el {corte_txt}.", "tab:matriz_hallazgos",
        "Elaboración propia con los datos de la campaña y la escala de la Sección~\\ref{sec:procesamiento}, "
        "adaptada de NIST SP 800-30 \\cite{nist80030}",
        "probabilidad medida como proporción de franjas, intentos o pruebas en que aparece la condición; impacto "
        "según la escala de cinco niveles del Capítulo~\\ref{chap:metodologia}; criticidad según la "
        "Figura~\\ref{fig:matriz_riesgo}. Preliminar: se recalcula al cerrar la campaña.",
        alineacion="|c|>{\\raggedright\\arraybackslash}X|>{\\centering\\arraybackslash}p{0.15\\textwidth}|"
                   ">{\\centering\\arraybackslash}p{0.10\\textwidth}|>{\\centering\\arraybackslash}p{0.13\\textwidth}|"
                   ">{\\raggedright\\arraybackslash}X|",
        tamano="scriptsize")

    # --- Datos de la figura del perfil por hora ------------------------------
    p = perfil[perfil["destino"].isin(PERFIL)]
    ancho = pd.DataFrame({"hora": list(range(7, 19))})
    for destino, clave in PERFIL.items():
        sub = p[p["destino"] == destino].set_index("hora")
        ancho[f"rtt{clave}"] = ancho["hora"].map(sub["rtt_mediano"])
        ancho[f"per{clave}"] = ancho["hora"].map(sub["perdida_pct"])
    ancho.to_csv(salida / "perfil_horario.csv", index=False, float_format="%.4f", na_rep="nan")

    # --- Cifras para el texto ------------------------------------------------
    dias_con_datos = int((res_ses["ejecutadas"] > 0).sum())
    sga_ev = ev[ev["alcance"] == "SGA y externos"]
    franjas_corte = {hallazgos.bloque_de(t) for t in sga_ev["inicio"]}
    gpi = goodput.set_index(["modo", "sentido"])
    vis = res_vis.iloc[0] if len(res_vis) else None
    pico = atipicos.assign(dia=atipicos["minuto"].dt.strftime("%d/%m")).groupby("dia").size()
    cifras = {
        "FechaCorte": corte_txt, "FechaCorteCorta": hasta.strftime("%d/%m/%Y"),
        "DiasHabiles": str(len(res_ses)), "DiasConDatos": str(dias_con_datos),
        "SesionesProgramadas": str(int(tot.programadas)), "SesionesEjecutadas": str(int(tot.ejecutadas)),
        "SesionesPct": num(100 * tot.ejecutadas / tot.programadas, 0),
        "IperfSesionesProgramadas": str(int(tot.con_iperf3_programadas)),
        "IperfSesionesEjecutadas": str(int(tot.con_iperf3_ejecutadas)),
        "HorasProgramadas": num(tot.horas_programadas, 1), "HorasMedidas": num(tot.horas_medidas, 1),
        "HorasValidas": num(tot.horas_validas, 1), "HorasCable": num(tot.horas_excluidas_cable, 1),
        "CoberturaPct": num(100 * tot.horas_validas / tot.horas_programadas, 0),
        "PruebasIperf": str(len(ip_campana)),
        "PruebasIperfFallidas": str(int(cv.loc["CV-4", "casos"])),
        "SesionesSinNTP": str(int(cv.loc["CV-5", "casos"])), "SesionesAjeno": str(int(cv.loc["CV-7", "casos"])),
        "SondasCVocho": entero(int(cv.loc["CV-8", "casos"])), "SondasValidas": entero(len(valido)),
        "SondasPorDestino": entero(int(resumen[resumen["destino"] != "DNS-D"]["enviadas"].median())),
        "GoodputBajada": num(gpi.loc[("individual", "bajada"), "mediana"], 1),
        "GoodputSubida": num(gpi.loc[("individual", "subida"), "mediana"], 1),
        "GoodputPruebas": str(int(gpi.loc[("individual", "bajada"), "n"])),
        "CortesSGA": str(len(sga_ev)), "CortesSGAFranjas": str(len(franjas_corte)),
        "Franjas": str(por_bloque["bloque_id"].nunique()),
        "CortesSGAMaxDur": num(sga_ev["duracion_s"].max(), 0) if len(sga_ev) else "0",
        "CortesSGATotalDur": num(sga_ev["duracion_s"].sum(), 0) if len(sga_ev) else "0",
        "CortesSoloExternos": str(int((ev["alcance"] == "solo externos").sum())),
        "CortesSegmentoSGA": str(int((ev["alcance"] == "segmento SGA").sum())),
        "MinutosAtipicos": str(len(atipicos)),
        "MinutosAtipicosDiaPico": pico.idxmax() if len(pico) else "--",
        "MinutosAtipicosPicoN": str(int(pico.max())) if len(pico) else "0",
        "HallazgosN": str(len(matriz)),
        "PerdidaExtMin": num(resumen[resumen["destino"].isin(EXTERNOS)]["perdida_pct"].min(), 2),
        "PerdidaExtMax": num(resumen[resumen["destino"].isin(EXTERNOS)]["perdida_pct"].max(), 2),
        "RttMedianoSGA": num(resumen.set_index("destino").loc["SGA-I", "rtt_mediano"], 2),
        "RttMedianoDNSB": num(resumen.set_index("destino").loc["DNS-B", "rtt_mediano"], 2),
        "PerdidaSGA": num(resumen.set_index("destino").loc["SGA-I", "perdida_pct"], 2),
    }
    if len(atipicos):
        ep = cortes.episodio_pico(valido, atipicos)
        cifras.update({
            "EpisodioDia": ep["dia"], "EpisodioHora": f"{ep['hora']:02d}:00",
            "EpisodioHoraFin": f"{ep['hora'] + 1:02d}:00", "EpisodioMinutos": str(ep["minutos"]),
            "EpisodioRTTcf": num(ep["rtt_cf"], 1), "EpisodioRTTcfRef": num(ep["rtt_cf_ref"], 1),
            "EpisodioPerdidaExt": num(ep["perdida_ext"], 1), "EpisodioPerdidaInt": num(ep["perdida_int"], 2),
        })
    if vis is not None:
        gw = comp.set_index("destino").loc["GW"]
        cifras.update({
            "VisitaLugar": str(vis["lugar"]), "VisitaDuracion": num(vis["duracion_min"], 0),
            "VisitaRSSI": num(vis["rssi"], 0).replace("-", "$-$"), "VisitaCanal": str(vis["canal"]),
            "VisitaAncho": str(vis["ancho"]), "VisitaMCS": str(vis["mcs"]), "VisitaTasa": num(vis["tasa_nominal"], 0),
            "VisitaGoodputBajada": num(vis["goodput_bajada"], 1), "VisitaGoodputSubida": num(vis["goodput_subida"], 1),
            "VisitaPaquetes": entero(vis["tx_paquetes"]), "VisitaReintentos": str(vis["tx_reintentos"]),
            "VisitaRTTgw": num(gw["rtt_wifi"], 1), "VisitaRTTgwCable": num(gw["rtt_cable"], 2),
            "VisitaRTTgwPnn": num(vis["rtt_gw_p99"], 0), "VisitaPerdidaGW": num(vis["perdida_gw_pct"], 2),
            "VisitaAporteMin": num(comp["aporte_wifi"].min(), 0), "VisitaAporteMax": num(comp["aporte_wifi"].max(), 0),
        })
    escribir_cifras(cifras, salida / "cifras.tex")

    # --- Escritura y verificación de privacidad ------------------------------
    tablas = {"tab_validez.tex": t_validez, "tab_linea_base.tex": t_lb, "tab_y1541.tex": t_y,
              "tab_goodput.tex": t_gp, "tab_cortes.tex": t_cortes, "tab_visita.tex": t_vis,
              "tab_hallazgos.tex": t_h}
    for nombre, texto in tablas.items():
        (salida / nombre).write_text(texto, encoding="utf-8")
    resumen.to_csv(intermedias / "resumen_destino.csv", index=False)
    por_bloque.to_csv(intermedias / "contraste_por_bloque.csv", index=False)
    ev.to_csv(intermedias / "cortes.csv", index=False)
    atipicos.to_csv(intermedias / "minutos_atipicos.csv", index=False)
    tabla_val.to_csv(intermedias / "validez.csv", index=False)
    res_vis.to_csv(intermedias / "visitas.csv", index=False)
    comp.to_csv(intermedias / "primera_visita_vs_cable.csv", index=False)
    matriz.to_csv(intermedias / "hallazgos.csv", index=False)

    fugas = {}
    for archivo in list(salida.glob("*")) + list(intermedias.glob("*")):
        encontradas = buscar_fugas(archivo.read_text(encoding="utf-8"))
        if encontradas:
            fugas[archivo.name] = sorted(set(encontradas))
    if fugas:
        print("FUGA DE DATOS en las salidas:", fugas, file=sys.stderr)
        return 1
    print(f"Listo: corte {corte_txt}; {len(valido)} sondas válidas; {len(ev)} cortes; "
          f"{len(res_vis)} visita(s); salidas en {salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
