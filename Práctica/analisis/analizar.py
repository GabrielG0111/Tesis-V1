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

from analisis import capturas, cargar, correlacion, cortes, hallazgos, linea_base, rutas, validez, visitas, y1541
from analisis.privacidad import buscar_fugas
from analisis.salidas import entero, escribir_cifras, num, tabla_latex

AQUI = Path(__file__).resolve().parent
DESDE = pd.Timestamp("2026-12-01T00:00:00-05:00")
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
NOMBRES = {
    "GW": "Puerta de enlace (GW)", "DNS-B": "DNS-B", "DNS-D": "DNS-D",
    "DNS-C": "DNS-C (segmento del SGA)", "SGA-I": "SGA-I (segmento del SGA)",
    "1.1.1.1": "Resolutor 1.1.1.1, hasta el 14/12", "1.1.1.1-R2": "Resolutor 1.1.1.1, desde el 15/12 (otra ruta)",
    "IPERF": "Servidor iperf3 público", "LMS": "Plataforma de aprendizaje (LMS)",
}
INTERNOS = ["GW", "DNS-B", "DNS-D", "DNS-C", "SGA-I"]
EXTERNOS = ["1.1.1.1", "1.1.1.1-R2", "IPERF", "LMS"]
LUGAR_CORTO = {"Laboratorio Industrial": "Laboratorio", "Pasillo de D": "Pasillo D"}
PERFIL = {"SGA-I": "sga", "1.1.1.1": "cf", "IPERF": "iperf", "LMS": "lms"}
FUENTE_CAMPANA = "Elaboración propia con los datos de la campaña, {periodo}"


def columnas(n: int, primera: float) -> str:
    """Primera columna fija y alineada a la izquierda; las demás, centradas y con ajuste de línea."""
    return (f"|>{{\\raggedright\\arraybackslash}}p{{{primera}\\textwidth}}|"
            + ">{\\centering\\arraybackslash}X|" * (n - 1))


def fecha_larga(t: pd.Timestamp) -> str:
    return f"{t.day} de {MESES[t.month - 1]} de {t.year}"


def periodo(corte: pd.Timestamp) -> str:
    """Periodo de la campaña desde el 1 de diciembre de 2026 hasta la fecha de corte."""
    mismo_mes = (corte.year, corte.month) == (DESDE.year, DESDE.month)
    return f"del {DESDE.day if mismo_mes else fecha_larga(DESDE)} al {fecha_larga(corte)}"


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
    ap.add_argument("--hasta", default="2026-12-18T19:30:00-05:00")
    ap.add_argument("--salida", type=Path, default=AQUI / "../../Escrito/Capítulos/resultados")
    args = ap.parse_args(argv)

    hasta = pd.Timestamp(args.hasta).tz_convert(cargar.ZONA)
    salida = args.salida.resolve()
    salida.mkdir(parents=True, exist_ok=True)
    intermedias = AQUI / "salidas"
    intermedias.mkdir(exist_ok=True)
    corte_txt = fecha_larga(hasta)
    fuente = FUENTE_CAMPANA.format(periodo=periodo(hasta))
    # El componente A se cierra el 22/12 (Capítulo II); las visitas de enero usan el equipo fijo como referencia
    hasta_a = cargar.corte_componente_a(hasta)
    ultimo_a = cargar.ultimo_dia_linea_base(hasta)
    corte_a_txt = fecha_larga(ultimo_a)
    fuente_a = FUENTE_CAMPANA.format(periodo=periodo(ultimo_a))

    # --- Carga y exclusiones -------------------------------------------------
    codigos = cargar.cargar_codigos(args.codigos)
    mon_cable = cargar.separar_cambio_ruta(cargar.cargar_monitoreo(args.datos, codigos, DESDE))
    mon_cable = mon_cable[(mon_cable["hora"] >= DESDE) & (mon_cable["hora"] <= hasta)]
    ip_cable = cargar.cargar_iperf3(args.datos)
    ip_wifi = cargar.cargar_iperf3(args.wifi)
    ip_todos = pd.concat([ip_cable, ip_wifi], ignore_index=True)
    valido_ref, excluidas = cargar.aplicar_exclusiones(mon_cable, ip_todos, DESDE, hasta)
    valido = valido_ref[valido_ref["hora"] <= hasta_a]   # línea base del componente A
    mon_wifi = cargar.separar_cambio_ruta(cargar.cargar_monitoreo(args.wifi, codigos, DESDE))
    valido_wifi, _ = cargar.aplicar_exclusiones(mon_wifi, ip_todos, DESDE, hasta)
    sesiones = cargar.cargar_sesiones(args.datos)
    web = cargar.cargar_web(args.datos)
    web = web[(web["hora"] >= DESDE) & (web["hora"] <= hasta_a) & ~web["hora"].between(*cargar.SIN_CLASES)]
    ip_base = ip_cable[~ip_cable["inicio"].between(*cargar.SIN_CLASES)]
    ip_campana = ip_base[(ip_base["inicio"] >= DESDE) & (ip_base["inicio"] <= hasta_a)]

    # --- Validez -------------------------------------------------------------
    res_ses = validez.resumen_sesiones(sesiones, DESDE, hasta_a, ip_cable)
    cob = validez.cobertura_monitoreo(mon_cable, excluidas, DESDE, hasta_a)
    cv = validez.activaciones_cv(sesiones, ip_base, excluidas, DESDE, hasta_a).set_index("criterio")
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
        f"Sesiones y monitoreo del componente A en la campaña, hasta el {corte_a_txt} (parcial).",
        "tab:campana_validez", fuente_a,
        "ejecutadas de programadas. El 3 de diciembre, desde las 15:05, el equipo quedó sin conexión por la "
        "desconexión de su cable, y del 4 al 10 de diciembre, hasta las 12:00, estuvo apagado; esas horas no "
        "cuentan como monitoreo válido ni como pérdida de la red.",
        alineacion="|c|c|c|c|")

    cob_dia = validez.cobertura_dia_franja(mon_cable, excluidas, DESDE, hasta_a)
    filas = []
    for dia in validez.DIAS_SEMANA:
        m, t = cob_dia.loc[(dia, "mañana")], cob_dia.loc[(dia, "tarde")]
        filas.append([dia.capitalize(), str(int(m.dias)),
                      f"{num(m.horas_validas, 1)} de {num(m.horas_programadas, 1)} ({num(m.pct, 0)}~\\%)",
                      f"{num(t.horas_validas, 1)} de {num(t.horas_programadas, 1)} ({num(t.pct, 0)}~\\%)"])
    tot_m, tot_t = cob_dia.xs("mañana", level="franja").sum(), cob_dia.xs("tarde", level="franja").sum()
    filas.append(["\\textbf{Total}", f"\\textbf{{{int(tot_m.dias)}}}",
                  f"\\textbf{{{num(tot_m.horas_validas, 1)} de {num(tot_m.horas_programadas, 1)} "
                  f"({num(100 * tot_m.horas_validas / tot_m.horas_programadas, 0)}~\\%)}}",
                  f"\\textbf{{{num(tot_t.horas_validas, 1)} de {num(tot_t.horas_programadas, 1)} "
                  f"({num(100 * tot_t.horas_validas / tot_t.horas_programadas, 0)}~\\%)}}"])
    t_cob_dia = tabla_latex(
        pd.DataFrame(filas), ["Día", "Días hábiles", "Mañana, 07:00 a 12:00 (h)", "Tarde, 14:00 a 19:00 (h)"],
        f"Cobertura del monitoreo del componente A por día de la semana y franja, hasta el {corte_a_txt} (parcial).",
        "tab:campana_cobertura", fuente_a,
        "horas de monitoreo válido de las programadas. Las horas sin datos se deben al equipo apagado del 3 al "
        "10 de diciembre y a los cortes de luz; ninguna se imputa.",
        alineacion="|l|c|c|c|")

    # --- Línea base y Y.1541 -------------------------------------------------
    resumen = linea_base.resumen_destino(valido)
    contraste = y1541.contraste(resumen)
    por_bloque = y1541.contraste_por_bloque(valido)
    perfil = linea_base.perfil_horario(valido, minimo_sondas=600)
    goodput = linea_base.resumen_goodput(ip_base, DESDE, hasta_a)

    t_lb = tabla_latex(
        por_grupos(resumen, "destino", lambda r, d: [NOMBRES[d], num(r.rtt_medio, 2), num(r.rtt_mediano, 2), num(r.rtt_p95, 2),
                                                     num(r.ipdv, 1), num(r.perdida_pct, 3), cientifico(r.iplr_sup)]),
        ["Destino", "RTT medio (ms)", "RTT mediano (ms)", "RTT p95 (ms)", "IPDV (ms)", "Pérdida (\\%)", "IPLR sup."],
        f"Retardo y pérdida por destino en la campaña del componente A, hasta el {corte_a_txt} (parcial).",
        "tab:campana_retardo", fuente_a,
        "monitoreo continuo por el acceso cableado, sin las sondas a $\\pm5$~s de una prueba iperf3 (criterio "
        "CV-8). IPDV, percentil 99,9 del RTT menos el mínimo (Ecuación~\\ref{eq:ipdv}); IPLR sup., límite "
        "superior de Clopper-Pearson al 95~\\% de la pérdida. DNS-D reemplaza a DNS-A desde el 1 de diciembre "
        "a las 14:00; DNS-A, que dejó de responder el 30 de noviembre, no se incluye. Desde el 15 de diciembre, "
        "la ruta hacia 1.1.1.1 tiene tres saltos más y unos 63~ms más de RTT, así que su serie se divide.",
        alineacion=columnas(7, 0.21))

    franjas_iplr = por_bloque.groupby("destino")["iplr"].agg(lambda v: f"{(v == 'Cumple').sum()} de {len(v)}")
    t_y = tabla_latex(
        por_grupos(contraste.assign(franjas=contraste["destino"].map(franjas_iplr)), "destino",
                   lambda r, d: [NOMBRES[d], r.iptd, r.ipdv, r.iplr, r.franjas]),
        ["Destino", "IPTD ($\\leq 100$~ms)", "IPDV ($\\leq 50$~ms)", "IPLR ($\\leq 10^{-3}$)",
         "Franjas que cumplen el IPLR"],
        f"Contraste con los objetivos de las clases 0 y 1 de la Recomendación ITU-T Y.1541, hasta el {corte_a_txt} "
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
        f"\\textit{{Goodput}} hacia el servidor público en la campaña, hasta el {corte_a_txt} (parcial).",
        "tab:campana_goodput", fuente_a,
        "solo las sesiones de las 10:00 y las 17:00, las únicas con iperf3 durante toda la campaña. CV entre "
        "días: desviación estándar de las medianas diarias dividida por su media.",
        alineacion=columnas(5, 0.24))

    # --- Cortes y anomalías --------------------------------------------------
    ev = cortes.eventos(valido)
    atipicos = cortes.minutos_atipicos(valido)
    caidas_dns = ev[ev["alcance"] == "DNS de la red"]
    ep_cortes = cortes.episodios(ev)
    ep_tabla = ep_cortes[(ep_cortes["duracion_max_s"] >= 10) | ep_cortes["alcance"].isin(["SGA y externos", "incluye GW", "DNS de la red"])]

    def hora_ep(r):
        ini = r.inicio.strftime("%d/%m %H:%M")
        return ini if r.cortes == 1 else f"{ini} a {r.fin.strftime('%H:%M')}"

    def dur_ep(r):
        if r.cortes == 1:
            return f"{num(r.duracion_total_s, 0)}~s"
        return f"{num(r.duracion_total_s, 0)}~s (máx. {num(r.duracion_max_s, 0)})"

    t_cortes = tabla_latex(
        pd.DataFrame([[hora_ep(r), str(r.cortes), dur_ep(r), r.destinos, r.alcance] for r in ep_tabla.itertuples()]),
        ["Inicio", "Cortes", "Duración", "Destinos sin respuesta", "Alcance"],
        f"Cortes de conectividad en la campaña del componente A, hasta el {corte_a_txt} (parcial).",
        "tab:campana_cortes", fuente_a,
        "un corte es una racha de tres o más sondas perdidas seguidas; las rachas de distintos destinos "
        "separadas por 2~s o menos forman un mismo corte. Cada fila agrupa los cortes del mismo alcance separados "
        "por 30~min o menos; la duración es la suma de sus cortes. Se muestran los grupos con algún corte de 10~s "
        "o más y todos los que afectan a la vez al segmento del SGA y a los destinos externos. "
        + ("Al menos un corte incluyó la puerta de enlace o los DNS de la red." if cortes.afectan_red_interna(ev)
           else "En ninguno dejaron de responder la puerta de enlace ni los DNS de la red.")
        + (" «DNS de la red»: caída de esos servidores de más de 10~min, con la puerta de enlace, el SGA y los "
           "destinos externos normales; se informa aparte." if len(caidas_dns) else ""),
        alineacion="|>{\\raggedright\\arraybackslash}p{0.16\\textwidth}|c|>{\\centering\\arraybackslash}p{0.13\\textwidth}|"
                   ">{\\raggedright\\arraybackslash}X|>{\\raggedright\\arraybackslash}p{0.14\\textwidth}|", largo=True)

    # --- Visitas Wi-Fi (componente B) ----------------------------------------
    res_vis = visitas.resumen_visitas(args.wifi, valido_wifi)
    res_vis = res_vis[res_vis["inicio"] <= hasta].reset_index(drop=True)
    validas = res_vis[res_vis["valida"]] if len(res_vis) else res_vis
    cob_vis = visitas.cobertura(res_vis)
    y_vis = visitas.contraste_visitas(res_vis, valido_wifi) if len(res_vis) else pd.DataFrame(columns=["visita", "ipdv"])
    comp = visitas.comparar_visitas_con_cable(res_vis, valido_ref, valido_wifi) if len(res_vis) else pd.DataFrame()
    y_idx = y_vis.set_index("visita")

    # --- Ruta hacia los destinos externos (mtr) -------------------------------
    nombres_ruta = {"1.1.1.1": "Resolutor 1.1.1.1", "8.8.8.8": "Resolutor 8.8.8.8", "IPERF": "Servidor iperf3 público"}
    auto = set(sesiones.loc[sesiones["nota"] == "automatica", "sesion_id"])
    def mtr(ruta_datos):   # destinos con su código (el nombre del servidor iperf3 no sale en las salidas)
        m = cargar.cargar_mtr(ruta_datos)
        return m.assign(destino=m["destino"].map(lambda d: codigos.get(d, d)))
    mtr_c = mtr(args.datos)
    mtr_c = mtr_c[mtr_c["sesion_id"].isin(auto) & mtr_c["hora"].between(DESDE, hasta_a)
                  & ~mtr_c["hora"].between(*cargar.SIN_CLASES)]
    mtr_w = mtr(args.wifi)
    mtr_w = mtr_w[mtr_w["sesion_id"].isin(set(validas["sesion_id"]))] if len(validas) else mtr_w.iloc[0:0]
    ruta = rutas.resumen(mtr_c)
    ev_ruta = rutas.eventos_perdida(mtr_c)
    convergencia = rutas.salto_de_convergencia(mtr_c, mtr_w) if len(mtr_w) else {}

    def nombre_ruta(r) -> str:
        n = {"IPERF": "Servidor iperf3"}.get(r.destino, r.destino)
        if (ruta["destino"] == r.destino).sum() > 1:
            n += f", {'hasta el ' + r.hasta.strftime('%d/%m') if r.hasta < ruta.loc[ruta['destino'] == r.destino, 'hasta'].max() else 'desde el ' + r.desde.strftime('%d/%m')}"
        return n

    t_ruta = tabla_latex(
        pd.DataFrame([[nombre_ruta(r), str(r.sesiones), str(r.saltos), num(r.rtt_puerta, 2), num(r.rtt_interna, 2),
                       num(r.rtt_borde, 1), num(r.rtt_primer_externo, 1), num(r.rtt_destino, 1)]
                      for r in ruta.itertuples()]),
        ["Ruta", "Sesiones", "Saltos", "Puerta de enlace", "Red interna", "Borde", "Proveedor", "Destino"],
        f"RTT mediano por segmento de la ruta hacia los destinos externos, hasta el {corte_a_txt} (ms).",
        "tab:rutas", fuente_a,
        "mtr con diez sondeos por salto en cada sesión del componente A. La red interna es el salto anterior al "
        "borde, el primero con una dirección pública, y la columna del proveedor corresponde al salto siguiente al "
        "borde. Las corridas que no alcanzaron el destino no se incluyen.",
        alineacion=columnas(8, 0.2), tamano="scriptsize")

    def segmento_txt(e) -> str:
        if e.segmento_inicio == "interna":
            return f"Red interna (salto {e.salto_inicio})"
        if e.segmento_inicio in ("acceso", "borde"):
            return {"acceso": "Puerta de enlace", "borde": "Borde"}[e.segmento_inicio] + f" (salto {e.salto_inicio})"
        n = ruta.loc[ruta["destino"] == e.destino, "saltos"]
        return "El propio destino" if e.llego and e.salto_inicio in set(n) else f"Fuera del borde (salto {e.salto_inicio})"

    def corte_txt_ruta(e) -> str:
        h = e.hora   # hora de término de la corrida, que dura unos 15 s
        sol = ev[(ev["inicio"] <= h) & (ev["fin"] >= h - pd.Timedelta("15s"))]
        if len(sol):
            return f"Sí ({sol['alcance'].iloc[0]})"
        en_franja = 7 <= h.hour < 12 or 14 <= h.hour < 19
        return "No" if en_franja else "Sin monitoreo"

    t_ev_ruta = tabla_latex(
        pd.DataFrame([[e.hora.strftime("%d/%m %H:%M"), nombres_ruta.get(e.destino, e.destino),
                       ("sin respuesta" if not e.llego else f"{num(e.perdida_destino, 0)}~\\%"),
                       f"{num(e.perdida_institucion, 0)}~\\%", segmento_txt(e), corte_txt_ruta(e)]
                      for e in ev_ruta.itertuples()]),
        ["Sesión", "Destino", "Pérdida en el destino", "Pérdida hasta el borde", "Dónde empieza la pérdida",
         "Corte en el monitoreo"],
        f"Corridas de mtr con pérdida en el destino, hasta el {corte_a_txt}.", "tab:rutas_perdida", fuente_a,
        "se incluyen las corridas con al menos dos de los diez sondeos perdidos en el destino. La pérdida empieza en "
        "el primer salto desde el cual se mantiene hasta el destino; la de los saltos intermedios que no llega a él "
        "se debe a que los enrutadores limitan sus respuestas.",
        alineacion=columnas(6, 0.13))

    # --- Correlación del OE4 (preliminar hasta completar las visitas) --------
    web_w = cargar.cargar_web(args.wifi)
    web_w["servicio"] = capturas.servicio_web(web_w, capturas.cargar_servicios(args.codigos))
    por_visita = validas.merge(y_vis[["visita", "ipdv_ms"]], on="visita", how="left").reset_index(drop=True)
    por_visita["carga_sga_ms"] = correlacion.carga_sga(por_visita, web_w)
    corr = correlacion.spearman_holm(por_visita)
    corr_lugar = correlacion.centrada_por_lugar(por_visita)
    mcs_por_lugar = correlacion.dentro_de_cada_lugar(por_visita, "mcs", "goodput_bajada").set_index("punto")
    n_corr = int(corr["n"].max()) if len(corr) else 0

    def p_txt(p: float) -> str:
        return "--" if math.isnan(p) else ("$<$0,001" if p < 0.001 else num(p, 3))

    def rho_txt(rho: float) -> str:
        return "--" if math.isnan(rho) else num(rho, 2).replace("-", "$-$")

    def holm_txt(r) -> str:
        return f"\\textbf{{{p_txt(r.p_holm)}}}" if r.significativa else p_txt(r.p_holm)

    t_corr = tabla_latex(
        pd.DataFrame([[correlacion.FISICAS[r.fisica], correlacion.DESEMPENO[r.desempeno],
                       rho_txt(r.rho), p_txt(r.p), holm_txt(r), rho_txt(c.rho), p_txt(c.p), holm_txt(c)]
                      for r, c in zip(corr.itertuples(), corr_lugar.itertuples())]),
        ["Indicador", "Parámetro de desempeño", "$\\rho$", "$p$", "$p$ (Holm)", "$\\rho_c$", "$p_c$",
         "$p_c$ (Holm)"],
        f"Correlación de Spearman entre los indicadores del adaptador y el desempeño de las visitas válidas, sin "
        f"ajustar y centrada por lugar, hasta el {corte_txt} (exploratoria).", "tab:correlacion", fuente,
        f"{n_corr} visitas válidas. $\\rho_c$ se calcula sobre las desviaciones de cada visita respecto de la mediana "
        f"de su lugar, y $p_c$, por permutación dentro de cada lugar. Los valores $p$ se ajustan por el procedimiento "
        f"de Holm sobre los diez pares; en negrita, los ajustados menores que 0,05. Con {n_corr} visitas, solo es "
        f"detectable, con una potencia del 80~\\%, un coeficiente de {num(correlacion.rho_detectable(n_corr), 2)} "
        "o más. El RTT, la IPDV y la pérdida se miden hacia la puerta de enlace de la red inalámbrica; el tiempo de "
        "carga es la mediana de los intentos al SGA por su dirección interna."
        + (" «--»: sin variación entre visitas." if corr["rho"].isna().any() else ""),
        alineacion="|l|>{\\raggedright\\arraybackslash}X|c|c|c|c|c|c|")

    def motivo_corto(r):
        if r.valida:
            return "Sí"
        partes = []
        codigos = [c for c in ("CV-1", "CV-2", "CV-3") if c in r.motivo]
        return "No: " + ", ".join(codigos)

    filas = []
    for r in res_vis.itertuples():
        ipdv = num(y_idx.loc[r.visita, "ipdv_ms"], 0) if r.visita in y_idx.index else "--"
        filas.append([r.inicio.strftime("%d/%m %H:%M"), f"{r.punto} {LUGAR_CORTO.get(r.lugar, r.lugar)}",
                      f"{r.banda.replace(' GHz', '')} ({r.canal})", num(r.rssi, 0).replace("-", "$-$"), str(r.mcs),
                      f"{num(r.goodput_bajada, 1)} / {num(r.goodput_subida, 1)}", num(r.rtt_gw_mediano, 1), ipdv,
                      num(r.perdida_gw_pct, 2), motivo_corto(r)])
    t_visitas = tabla_latex(
        pd.DataFrame(filas),
        ["Inicio", "Punto", "GHz (canal)", "RSSI (dBm)", "MCS", "\\textit{Goodput} (Mbit/s)", "RTT GW (ms)",
         "IPDV GW (ms)", "Pérd. GW (\\%)", "Válida"],
        f"Visitas Wi-Fi del componente B, hasta el {corte_txt}.", "tab:visitas",
        "Elaboración propia con los datos de las visitas del portátil",
        "\\textit{goodput} TCP de bajada / subida hacia el servidor público; RTT GW, mediana hacia la puerta de "
        "enlace de la red Wi-Fi; IPDV, solo en las visitas válidas. Si el punto de acceso cambia después de la "
        "sesión, el monitoreo se corta en el cambio. Validez según los criterios CV-1 a CV-3 de la "
        "Tabla~\\ref{tab:criterios_validez}; en CV-2, la RSSI y la banda se comparan con las del piloto B.",
        alineacion="|>{\\raggedright\\arraybackslash}p{0.085\\textwidth}|>{\\raggedright\\arraybackslash}X|"
                   + "".join(f">{{\\centering\\arraybackslash}}p{{{w}\\textwidth}}|"
                             for w in (0.065, 0.05, 0.035, 0.10, 0.05, 0.05, 0.05))
                   + ">{\\raggedright\\arraybackslash}p{0.085\\textwidth}|",
        tamano="scriptsize", largo=True)

    lugares_punto = res_vis[res_vis["valida"]].groupby("punto")["lugar"].agg(lambda v: ", ".join(sorted(set(v))))
    filas = []
    for punto in visitas.PUNTOS:
        m, t = cob_vis.loc[(punto, "mañana")], cob_vis.loc[(punto, "tarde")]
        filas.append([f"{punto} ({lugares_punto.get(punto, '--')})",
                      f"{int(m.validas)} de {int(m.realizadas)}", f"{int(t.validas)} de {int(t.realizadas)}",
                      str(int(m.faltan_minimo + t.faltan_minimo)), str(int(m.faltan + t.faltan))])
    t_cob_vis = tabla_latex(
        pd.DataFrame(filas), ["Punto (lugar de las visitas válidas)", "Mañana (válidas de realizadas)",
                              "Tarde (válidas de realizadas)", "Faltan para 4 por franja", "Faltan para 5 por franja"],
        f"Visitas válidas por punto y franja frente al diseño de cinco por estrato, hasta el {corte_txt}.",
        "tab:cobertura_visitas", "Elaboración propia con los datos de las visitas del portátil",
        "mañana, inicio antes de las 13:00. Cada estrato necesita cinco visitas válidas en días distintos, con un "
        "mínimo aceptado de cuatro (Sección~\\ref{sec:diseno_muestral}); dos visitas válidas del mismo punto y "
        "franja en un mismo día cuentan una sola vez.",
        alineacion=columnas(5, 0.30))

    nombres_vis = {**NOMBRES, "GW": "Puerta de enlace de cada red"}
    t_vis = tabla_latex(
        pd.DataFrame([[nombres_vis[r.destino], str(int(r.visitas)), num(r.rtt_wifi, 1), num(r.rtt_cable, 2),
                       f"{num(r.aporte_mediano, 1)} ({num(r.aporte_min, 1)} a {num(r.aporte_max, 1)})",
                       num(r.perdida_wifi, 2), num(r.perdida_cable, 2)] for r in comp.itertuples()]),
        ["Destino", "Visitas", "RTT Wi-Fi (ms)", "RTT cable (ms)", "Aporte del Wi-Fi (ms)", "Pérdida Wi-Fi (\\%)",
         "Pérdida cable (\\%)"],
        f"Aporte del tramo Wi-Fi al RTT en las visitas válidas, hasta el {corte_txt}.",
        "tab:wifi_vs_cable", "Elaboración propia con los datos de las visitas y del equipo fijo en las mismas ventanas",
        "por cada visita, RTT mediano por Wi-Fi y por cable en la misma ventana, sin las sondas a $\\pm5$~s de una "
        "prueba iperf3; la tabla da la mediana entre visitas y, para el aporte del Wi-Fi (diferencia entre las "
        "medianas, Sección~\\ref{sec:procesamiento}), también el mínimo y el máximo. El aporte por destino depende "
        "del orden de envío de las sondas, porque por Wi-Fi las primeras respuestas de cada segundo llegan juntas; "
        "el de la puerta de enlace es el que menos acusa ese efecto.",
        alineacion=columnas(7, 0.25))

    # --- Prueba de control del portátil (quinta revisión, M1) ----------------
    ctl = visitas.resumen_control(args.wifi)
    ctl = ctl[(ctl["inicio"] <= hasta) & ~ctl["interrumpida"]].sort_values("inicio")
    partes = {modo: g.iloc[-1] for modo, g in ctl.groupby("modo")}   # la última completa de cada modo
    comp_ctl = {modo: visitas.comparar_control(c, valido_ref, valido_wifi) for modo, c in partes.items()}
    titulos_ctl = {
        "cable": "Portátil por cable, en la oficina del equipo fijo ({h})",
        "wifi": "Portátil por Wi-Fi, junto a un punto de acceso ({h}; RSSI de {rssi}~dBm, {banda})"}
    filas = []
    for modo in ("cable", "wifi"):
        if modo not in comp_ctl or comp_ctl[modo].empty:
            continue
        c = partes[modo]
        filas.append([titulos_ctl[modo].format(h=c["inicio"].strftime("%d/%m, %H:%M"),
                                               rssi=num(c["rssi"], 0).replace("-", "$-$"), banda=c["banda"]),
                      "", "", "", "", "", ""])
        for r in comp_ctl[modo].itertuples():
            filas.append([nombres_vis[r.destino] if modo == "wifi" else NOMBRES[r.destino],
                          num(r.rtt_portatil, 2), num(r.rtt_fijo, 2), num(r.diferencia, 2),
                          num(r.ipdv_portatil, 1), num(r.ipdv_fijo, 1), num(r.perdida_portatil, 2)])
    t_ctl = tabla_latex(
        pd.DataFrame(filas, columns=range(7)) if filas else pd.DataFrame([["Sin datos", "", "", "", "", "", ""]]),
        ["Destino", "RTT portátil (ms)", "RTT equipo fijo (ms)", "Diferencia (ms)", "IPDV portátil (ms)",
         "IPDV equipo fijo (ms)", "Pérdida portátil (\\%)"],
        "Prueba de control del portátil frente al equipo fijo por cable en la misma ventana.", "tab:control",
        "Elaboración propia con los datos de la prueba de control y del equipo fijo",
        "RTT mediano de cada equipo en la ventana de cada parte, de 15~min, sin las sondas a $\\pm5$~s de una "
        "prueba iperf3; diferencia, mediana del portátil menos la del equipo fijo; IPDV, percentil 99,9 del RTT "
        "menos el mínimo (Ecuación~\\ref{eq:ipdv}). Por cable, la diferencia estima el efecto del instrumento; "
        "por Wi-Fi, el aporte del tramo inalámbrico, con su adaptador, junto a un punto de acceso.",
        alineacion=columnas(7, 0.25), tamano="scriptsize")

    # --- Entrega agrupada de las respuestas por Wi-Fi (sexta revisión, A2) ----
    entrega = visitas.entrega_por_visita(res_vis, valido_wifi) if len(res_vis) else pd.DataFrame()
    entrega_ctl = {modo: visitas.entrega_agrupada(
        valido_wifi[(valido_wifi["hora"] >= c["inicio"]) & (valido_wifi["hora"] <= c["fin"])])
        for modo, c in partes.items()}

    # --- Datos de la figura de la RSSI por visita (sexta revisión, A1 y P1) ---
    fig_rssi = pd.DataFrame({"rssi": validas["rssi"].to_numpy() if len(res_vis) else []})
    for punto in visitas.PUNTOS + ["CTL"]:
        for col in ("gp", "rtt"):
            fig_rssi[f"{col}{punto}"] = np.nan
    fig_rssi["ipdvP1"] = fig_rssi["ipdvP2"] = fig_rssi["ipdvP3"] = fig_rssi["ipdvCTL"] = np.nan
    for i, v in enumerate(validas.itertuples() if len(res_vis) else []):
        fig_rssi.loc[i, f"gp{v.punto}"] = v.goodput_bajada
        fig_rssi.loc[i, f"rtt{v.punto}"] = v.rtt_gw_mediano
        if v.visita in y_idx.index:
            fig_rssi.loc[i, f"ipdv{v.punto}"] = y_idx.loc[v.visita, "ipdv_ms"]
    if "wifi" in comp_ctl and not comp_ctl["wifi"].empty:
        c, gwc = partes["wifi"], comp_ctl["wifi"].set_index("destino")
        if "GW" in gwc.index:
            fig_rssi.loc[len(fig_rssi), ["rssi", "gpCTL", "rttCTL", "ipdvCTL"]] = [
                c["rssi"], c["goodput_bajada"], gwc.loc["GW", "rtt_portatil"], gwc.loc["GW", "ipdv_portatil"]]
    fig_rssi.to_csv(salida / "visitas_rssi.csv", index=False, float_format="%.3f", na_rep="nan")

    # --- Matriz de hallazgos -------------------------------------------------
    ip_publico = ip_campana[ip_campana["servidor"].astype(str).str.contains("masnet")]
    ipdv_ctl = {modo: float(c.set_index("destino").loc["GW", "ipdv_portatil"])
                for modo, c in comp_ctl.items() if (c["destino"] == "GW").any()}
    matriz = hallazgos.matriz_hallazgos(por_bloque, ev, ip_publico, y_vis,
                                        ipdv_ctl if len(ipdv_ctl) == 2 else None)
    yt = hallazgos.contexto_youtube(web)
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
        "Figura~\\ref{fig:matriz_riesgo}. "
        + ("H5 se contrasta con la prueba de control de la Tabla~\\ref{tab:control}. " if len(ipdv_ctl) == 2
           else "H5 es preliminar hasta la prueba de control del portátil. ")
        + "Preliminar: se recalcula al cerrar la campaña.",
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
    pico = atipicos.assign(dia=atipicos["minuto"].dt.strftime("%d/%m")).groupby("dia").size()
    cifras = {
        "FechaCorte": corte_txt, "FechaCorteCorta": hasta.strftime("%d/%m/%Y"),
        "FechaCorteCable": corte_a_txt, "FechaCorteCableCorta": ultimo_a.strftime("%d/%m/%Y"),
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
        "EpisodiosSGA": str(int((ep_cortes["alcance"] == "SGA y externos").sum())),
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
    for ep, clave in zip(cortes.episodios_pico(valido, atipicos, n=2), ("Episodio", "EpisodioDos")):
        cifras.update({
            f"{clave}Dia": ep["dia"], f"{clave}Hora": f"{ep['hora']:02d}:00",
            f"{clave}HoraFin": f"{ep['hora'] + 1:02d}:00", f"{clave}Minutos": str(ep["minutos"]),
            f"{clave}RTTcf": num(ep["rtt_cf"], 1), f"{clave}RTTcfRef": num(ep["rtt_cf_ref"], 1),
            f"{clave}PerdidaExt": num(ep["perdida_ext"], 1), f"{clave}PerdidaInt": num(ep["perdida_int"], 2),
        })
    if len(res_vis):
        gw = comp.set_index("destino").loc["GW"] if len(comp) else None
        no_cumple = int((y_vis["ipdv"] == "No cumple").sum())
        cafe = res_vis[res_vis["motivo"].str.contains("2,4 GHz")]
        cifras.update({
            "VisitasRealizadas": str(len(res_vis)), "VisitasValidas": str(len(validas)),
            "VisitasInvalidas": str(len(res_vis) - len(validas)),
            "VisitasDias": str(res_vis["inicio"].dt.date.nunique()),
            "VisitasFaltan": str(int(cob_vis["faltan"].sum())),
            "VisitasFaltanMinimo": str(int(cob_vis["faltan_minimo"].sum())),
            "EstratosBajoMinimo": str(int((cob_vis["faltan_minimo"] > 0).sum())),
            "VisitasRSSIPdosMin": num(validas.loc[validas["punto"] == "P2", "rssi"].min(), 0).replace("-", "$-$"),
            "VisitasRSSIPdosMax": num(validas.loc[validas["punto"] == "P2", "rssi"].max(), 0).replace("-", "$-$"),
            "VisitasRSSIPtresMin": num(validas.loc[validas["punto"] == "P3", "rssi"].min(), 0).replace("-", "$-$"),
            "VisitasRSSIPtresMax": num(validas.loc[validas["punto"] == "P3", "rssi"].max(), 0).replace("-", "$-$"),
            "VisitasRSSIPunoMin": num(validas.loc[validas["punto"] == "P1", "rssi"].min(), 0).replace("-", "$-$"),
            "VisitasRSSIPunoMax": num(validas.loc[validas["punto"] == "P1", "rssi"].max(), 0).replace("-", "$-$"),
            "VisitasBandaDos": str(len(cafe)),
            "VisitasCVtres": str(int(res_vis["cambio_en_sesion"].sum())),
            "VisitasCambioFuera": str(int((validas["cambio_ap"].notna() & ~validas["cambio_en_sesion"]).sum())),
            "VisitasPaquetes": entero(int(res_vis["tx_paquetes"].sum())),
            "VisitasReintentos": str(int(res_vis["tx_reintentos"].sum())),
            "VisitasRSSIMin": num(validas["rssi"].min(), 0).replace("-", "$-$"),
            "VisitasRSSIMax": num(validas["rssi"].max(), 0).replace("-", "$-$"),
            "VisitasGoodputBajadaMin": num(validas["goodput_bajada"].min(), 1),
            "VisitasGoodputBajadaMax": num(validas["goodput_bajada"].max(), 1),
            "VisitasGoodputSubidaMin": num(validas["goodput_subida"].min(), 1),
            "VisitasGoodputSubidaMax": num(validas["goodput_subida"].max(), 1),
            "VisitasEficienciaMediana": num(visitas.eficiencia_nominal(res_vis).median(), 0),
            "VisitasEficienciaMin": num(visitas.eficiencia_nominal(res_vis).min(), 0),
            "VisitasEficienciaMax": num(visitas.eficiencia_nominal(res_vis).max(), 0),
            "VisitasTasaNominalMax": num(validas["tasa_nominal"].max(), 0),
            "VisitasRTTgwMin": num(validas["rtt_gw_mediano"].min(), 1),
            "VisitasRTTgwMax": num(validas["rtt_gw_mediano"].max(), 1),
            "VisitasRTTgw": num(gw["rtt_wifi"], 1) if gw is not None else "--",
            "VisitasRTTgwCable": num(gw["rtt_cable"], 2) if gw is not None else "--",
            "VisitasAporteMin": num(comp["aporte_mediano"].min(), 0) if len(comp) else "--",
            "VisitasAporteMax": num(comp["aporte_mediano"].max(), 0) if len(comp) else "--",
            "VisitasIPDVNoCumple": str(no_cumple), "VisitasIPDVN": str(len(y_vis)),
            "VisitasIPDVMin": num(y_vis["ipdv_ms"].min(), 0), "VisitasIPDVMax": num(y_vis["ipdv_ms"].max(), 0),
            "CafeGoodputMin": num(cafe["goodput_bajada"].min(), 1) if len(cafe) else "--",
            "CafeGoodputMax": num(cafe["goodput_bajada"].max(), 1) if len(cafe) else "--",
            "CafePerdidaMin": num(cafe["perdida_gw_pct"].min(), 1) if len(cafe) else "--",
            "CafePerdidaMax": num(cafe["perdida_gw_pct"].max(), 1) if len(cafe) else "--",
        })
        for punto, clave in (("P1", "Puno"), ("P2", "Pdos"), ("P3", "Ptres")):
            gp = validas.loc[validas["punto"] == punto, "goodput_bajada"]
            cifras.update({f"VisitasGoodput{clave}Min": num(gp.min(), 1), f"VisitasGoodput{clave}Max": num(gp.max(), 1)})
        cifras.update({
            "EntregaVisitasPct": num(entrega["agrupadas_pct"].median(), 0),
            "EntregaVisitasPctMin": num(entrega["agrupadas_pct"].min(), 0),
            "EntregaVisitasPctMax": num(entrega["agrupadas_pct"].max(), 0),
            "EntregaVisitasLlegadaMin": num(entrega["llegada_ms"].min(), 0),
            "EntregaVisitasLlegadaMax": num(entrega["llegada_ms"].max(), 0)})
        if gw is not None:
            cifras.update({"VisitasAporteGW": num(gw["aporte_mediano"], 1),
                           "VisitasAporteGWMin": num(gw["aporte_min"], 1),
                           "VisitasAporteGWMax": num(gw["aporte_max"], 1)})
    cifras.update({
        "YoutubeIntentos": str(yt["intentos"]), "YoutubeFallidos": str(yt["fallidos"]),
        "CaidasDNS": str(len(caidas_dns)),
        "CaidaDNSInicio": caidas_dns["inicio"].iloc[0].strftime("%H:%M") if len(caidas_dns) else "--",
        "CaidaDNSFin": caidas_dns["fin"].iloc[0].strftime("%H:%M") if len(caidas_dns) else "--",
        "CaidaDNSDia": caidas_dns["inicio"].iloc[0].strftime("%d/%m") if len(caidas_dns) else "--",
    })
    r_idx = resumen.set_index("destino")
    if "1.1.1.1-R2" in r_idx.index:
        cifras.update({"RttCfAntes": num(r_idx.loc["1.1.1.1", "rtt_mediano"], 1),
                       "RttCfDespues": num(r_idx.loc["1.1.1.1-R2", "rtt_mediano"], 1)})
    for modo, clave in (("cable", "Cable"), ("wifi", "Wifi")):
        if modo not in comp_ctl or comp_ctl[modo].empty:
            continue
        c, cc = partes[modo], comp_ctl[modo].set_index("destino")
        cifras[f"EntregaControl{clave}Pct"] = num(entrega_ctl[modo]["agrupadas_pct"], 0)
        cifras.update({
            f"Control{clave}Fecha": c["inicio"].strftime("%d/%m"), f"Control{clave}Hora": c["inicio"].strftime("%H:%M"),
            f"Control{clave}GoodputBajada": num(c["goodput_bajada"], 1),
            f"Control{clave}GoodputSubida": num(c["goodput_subida"], 1),
            f"Control{clave}DifMin": num(cc["diferencia"].min(), 2), f"Control{clave}DifMax": num(cc["diferencia"].max(), 2),
        })
        if "GW" in cc.index:
            cifras.update({f"Control{clave}DifGW": num(cc.loc["GW", "diferencia"], 2),
                           f"Control{clave}RTTgw": num(cc.loc["GW", "rtt_portatil"], 2),
                           f"Control{clave}IPDVgw": num(cc.loc["GW", "ipdv_portatil"], 1),
                           f"Control{clave}IPDVgwFijo": num(cc.loc["GW", "ipdv_fijo"], 1)})
        if modo == "wifi":
            cifras.update({"ControlWifiRSSI": num(c["rssi"], 0).replace("-", "$-$"), "ControlWifiBanda": c["banda"],
                           "ControlWifiMCS": num(c["mcs"], 0)})
    m_dia = cob_dia.groupby(level="franja")[["horas_validas", "horas_programadas"]].sum()
    cifras.update({"CoberturaMananaPct": num(100 * m_dia.loc["mañana", "horas_validas"]
                                             / m_dia.loc["mañana", "horas_programadas"], 0),
                   "CoberturaTardePct": num(100 * m_dia.loc["tarde", "horas_validas"]
                                            / m_dia.loc["tarde", "horas_programadas"], 0)})
    mayor = corr.loc[corr["rho"].abs().idxmax()] if corr["rho"].notna().any() else None
    par = corr.set_index(["fisica", "desempeno"])
    par_l = corr_lugar.set_index(["fisica", "desempeno"])
    mg, rg, mi, mc = ("mcs", "goodput_bajada"), ("rssi", "goodput_bajada"), ("mcs", "ipdv_ms"), ("mcs", "carga_sga_ms")
    cifras.update({
        "CorrMcsGoodput": rho_txt(par.loc[mg, "rho"]), "CorrMcsGoodputPHolm": num(par.loc[mg, "p_holm"], 2),
        "CorrMcsGoodputLugar": rho_txt(par_l.loc[mg, "rho"]),
        "CorrMcsGoodputLugarPHolm": num(par_l.loc[mg, "p_holm"], 2),
        "CorrRssiGoodputLugar": rho_txt(par_l.loc[rg, "rho"]),
        "CorrMcsIpdvLugar": rho_txt(par_l.loc[mi, "rho"]), "CorrMcsCargaLugar": rho_txt(par_l.loc[mc, "rho"]),
        "CorrSignificativasLugar": str(int(corr_lugar["significativa"].sum())),
        "CorrMinPHolmLugar": num(corr_lugar["p_holm"].min(), 2),
        "CorrMcsGoodputBiblioteca": rho_txt(mcs_por_lugar["rho"].get("P1", float("nan"))),
        "CorrVisitasBiblioteca": str(int(mcs_por_lugar["n"].get("P1", 0))),
    })
    cifras.update({
        "CorrN": str(n_corr), "CorrDetectable": num(correlacion.rho_detectable(n_corr), 2) if n_corr > 3 else "--",
        "CorrSignificativas": str(int(corr["significativa"].sum())),
        "CorrMayorRho": num(mayor["rho"], 2).replace("-", "$-$") if mayor is not None else "--",
        "CorrMayorP": num(mayor["p"], 3) if mayor is not None else "--",
        "CorrMayorPHolm": num(mayor["p_holm"], 2) if mayor is not None else "--",
        "CorrRssiGoodput": num(corr.set_index(["fisica", "desempeno"]).loc[("rssi", "goodput_bajada"), "rho"], 2
                               ).replace("-", "$-$") if len(corr) else "--",
    })
    uno = ruta[ruta["destino"] == "1.1.1.1"].sort_values("desde")
    estables = ruta.groupby("destino").size()
    cifras.update({
        "RutaSesiones": str(int(ruta.loc[ruta["destino"] != "1.1.1.1", "sesiones"].max())) if len(ruta) else "--",
        "RutaInternaMs": num(ruta["rtt_interna"].median(), 2) if len(ruta) else "--",
        "RutaBordeMin": num(ruta["rtt_borde"].min(), 1) if len(ruta) else "--",
        "RutaBordeMax": num(ruta["rtt_borde"].max(), 1) if len(ruta) else "--",
        "RutaExternoMin": num(ruta["rtt_primer_externo"].min(), 1) if len(ruta) else "--",
        "RutaExternoMax": num(ruta["rtt_primer_externo"].max(), 1) if len(ruta) else "--",
        "RutaUnoSaltosAntes": str(int(uno["saltos"].iloc[0])) if len(uno) > 1 else "--",
        "RutaUnoSaltosDespues": str(int(uno["saltos"].iloc[-1])) if len(uno) > 1 else "--",
        "RutaUnoAntes": num(uno["rtt_destino"].iloc[0], 1) if len(uno) > 1 else "--",
        "RutaUnoDespues": num(uno["rtt_destino"].iloc[-1], 1) if len(uno) > 1 else "--",
        "RutaUnoCambio": fecha_larga(uno["desde"].iloc[-1]).rsplit(" de ", 1)[0] if len(uno) > 1 else "--",
        "RutaEstables": str(int((estables == 1).sum())),
        "RutaDestinoMin": num(ruta["rtt_destino"].min(), 1) if len(ruta) else "--",
        "RutaDestinoMax": num(ruta["rtt_destino"].max(), 1) if len(ruta) else "--",
        "RutaConvergencia": str(min(convergencia.values())) if convergencia else "--",
        "RutaVisitas": str(mtr_w["sesion_id"].nunique()),
        "RutaEventos": str(len(ev_ruta)),
        "RutaCorridas": str(mtr_c.groupby(["sesion_id", "destino"]).ngroups),
        "RutaCortesConMtr": str(int(rutas.cortes_con_mtr(mtr_c, sga_ev).sum())) if len(sga_ev) else "0",
        "RutaEventosInternos": str(int((ev_ruta["segmento_inicio"] == "interna").sum())),
    })
    escribir_cifras(cifras, salida / "cifras.tex")

    # --- Escritura y verificación de privacidad ------------------------------
    tablas = {"tab_validez.tex": t_validez, "tab_linea_base.tex": t_lb, "tab_y1541.tex": t_y,
              "tab_goodput.tex": t_gp, "tab_cortes.tex": t_cortes, "tab_cobertura.tex": t_cob_dia,
              "tab_visitas.tex": t_visitas, "tab_cobertura_visitas.tex": t_cob_vis, "tab_wifi_cable.tex": t_vis,
              "tab_hallazgos.tex": t_h, "tab_control.tex": t_ctl,
              "tab_correlacion.tex": t_corr, "tab_rutas.tex": t_ruta, "tab_rutas_perdida.tex": t_ev_ruta}
    for nombre, texto in tablas.items():
        (salida / nombre).write_text(texto, encoding="utf-8")
    resumen.to_csv(intermedias / "resumen_destino.csv", index=False)
    por_bloque.to_csv(intermedias / "contraste_por_bloque.csv", index=False)
    ev.to_csv(intermedias / "cortes.csv", index=False)
    ep_cortes.to_csv(intermedias / "episodios_cortes.csv", index=False)
    atipicos.to_csv(intermedias / "minutos_atipicos.csv", index=False)
    tabla_val.to_csv(intermedias / "validez.csv", index=False)
    res_vis.to_csv(intermedias / "visitas.csv", index=False)
    comp.to_csv(intermedias / "visitas_vs_cable.csv", index=False)
    y_vis.to_csv(intermedias / "visitas_y1541.csv", index=False)
    cob_vis.to_csv(intermedias / "cobertura_visitas.csv")
    ctl.to_csv(intermedias / "control.csv", index=False)
    corr.to_csv(intermedias / "correlacion.csv", index=False)
    corr_lugar.to_csv(intermedias / "correlacion_por_lugar.csv", index=False)
    ruta.to_csv(intermedias / "rutas.csv", index=False)
    ev_ruta.to_csv(intermedias / "rutas_perdida.csv", index=False)
    por_visita.to_csv(intermedias / "correlacion_visitas.csv", index=False)
    entrega.to_csv(intermedias / "entrega_agrupada.csv", index=False)
    for modo, c in comp_ctl.items():
        c.to_csv(intermedias / f"control_{modo}.csv", index=False)
    cob_dia.to_csv(intermedias / "cobertura_dia_franja.csv")
    matriz.to_csv(intermedias / "hallazgos.csv", index=False)

    registro = AQUI.parent / "REGISTRO_VISITAS.md"
    registro.write_text(visitas.registro_markdown(res_vis, cob_vis, corte_txt), encoding="utf-8")

    fugas = {}
    for archivo in list(salida.glob("*")) + list(intermedias.glob("*")) + [registro]:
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
