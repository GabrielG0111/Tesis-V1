"""Matriz de hallazgos según la NIST SP 800-30 adaptada en el Capítulo II."""
from __future__ import annotations

import pandas as pd

from .cargar import ZONA

PROBABILIDADES = ["Muy baja", "Baja", "Moderada", "Alta", "Muy alta"]
IMPACTOS = ["Muy bajo", "Bajo", "Moderado", "Alto", "Muy alto"]
NIVELES = ["Muy bajo", "Bajo", "Moderado", "Alto", "Muy alto"]
# Figura fig:matriz_riesgo: filas = probabilidad (muy baja → muy alta), columnas = impacto
MATRIZ = [[1, 1, 1, 2, 2], [1, 2, 2, 2, 3], [1, 2, 3, 3, 4], [1, 2, 3, 4, 5], [1, 2, 3, 4, 5]]
ACCESO_MBPS = 1000.0


def clase_probabilidad(p: float) -> str:
    """Cortes del Capítulo II: <5 %, 5–20 %, 20–50 %, 50–80 % y >80 % (límite superior incluido)."""
    for limite, clase in ((0.05, "Muy baja"), (0.20, "Baja"), (0.50, "Moderada"), (0.80, "Alta")):
        if p < limite or (clase != "Muy baja" and p <= limite):
            return clase
    return "Muy alta"


def criticidad(probabilidad: str, impacto: str) -> str:
    return NIVELES[MATRIZ[PROBABILIDADES.index(probabilidad)][IMPACTOS.index(impacto)] - 1]


def bloque_de(t: pd.Timestamp) -> str:
    t = t.tz_convert(ZONA)
    return t.strftime("%Y%m%d") + ("-0700-mañana" if t.hour < 13 else "-1400-tarde")


EXTERNOS = ["1.1.1.1", "1.1.1.1-R2", "IPERF", "LMS"]


def contexto_youtube(web: pd.DataFrame) -> dict:
    """Intentos hacia YouTube y cuántos no superaron la verificación TLS.

    No entra en la matriz: al abrir el sitio con un navegador desde el acceso
    cableado aparece una página de bloqueo, así que es una política de filtrado
    de contenidos de la institución y no una condición del desempeño.
    """
    yt = web[web["url"].str.contains("youtube", na=False)]
    return {"intentos": len(yt), "fallidos": int((yt["verificacion_tls"] != 0).sum())}


def matriz_hallazgos(por_bloque: pd.DataFrame, eventos: pd.DataFrame, iperf3: pd.DataFrame,
                     visitas: pd.DataFrame | None = None, control: dict | None = None) -> pd.DataFrame:
    """Hallazgos preliminares con su probabilidad medida, impacto (escala del Capítulo II) y criticidad.

    `visitas`: una fila por visita Wi-Fi válida, con el veredicto de la IPDV hacia
    la puerta de enlace (columna `ipdv`). `control`: IPDV del portátil hacia la puerta
    de enlace en las dos partes de la prueba de control, {"cable": ms, "wifi": ms}.
    """
    bloques = sorted(por_bloque["bloque_id"].unique())
    n_bloques = len(bloques)
    externos = por_bloque[por_bloque["destino"].isin(EXTERNOS)]
    sga = por_bloque[por_bloque["destino"] == "SGA-I"].set_index("bloque_id")["rtt_mediano"]
    dnsb = por_bloque[por_bloque["destino"] == "DNS-B"].set_index("bloque_id")["rtt_mediano"]
    comunes = sga.index.intersection(dnsb.index)
    eventos_sga = eventos[eventos["alcance"] == "SGA y externos"]
    bloques_con_corte = {bloque_de(t) for t in eventos_sga["inicio"]} & set(bloques)
    tcp = iperf3[(iperf3["protocolo"] == "TCP") & (iperf3["error"] == "")].dropna(subset=["goodput_mbps"])

    def fila(codigo, hallazgo, evidencia, p, impacto, recomendacion):
        prob = clase_probabilidad(p)
        return {"codigo": codigo, "hallazgo": hallazgo, "evidencia": evidencia, "probabilidad_pct": 100 * p,
                "probabilidad": prob, "impacto": impacto, "criticidad": criticidad(prob, impacto),
                "recomendacion": recomendacion}

    p1 = len(bloques_con_corte) / n_bloques if n_bloques else 0.0
    p2 = (float(externos.groupby("bloque_id")["iplr"].apply(lambda v: bool((v == "No cumple").any())).mean())
          if len(externos) else 0.0)
    p3 = float((sga[comunes] > 5 * dnsb[comunes]).mean()) if len(comunes) else 0.0
    p4 = float((tcp["goodput_mbps"] < 0.2 * ACCESO_MBPS).mean()) if len(tcp) else 0.0
    filas = [
        fila("H1", "Cortes de conectividad más allá de la puerta de enlace",
             f"{len(eventos_sga)} cortes simultáneos hacia el segmento del SGA y los destinos externos, "
             f"en {len(bloques_con_corte)} de {n_bloques} franjas", p1, "Muy alto",
             "Revisar en los horarios registrados el elemento común al SGA y a la salida a internet; la ruta sitúa "
             "un corte desde el segundo salto, antes del borde de la institución"),
        fila("H2", "Pérdida hacia los destinos externos por encima del objetivo de $10^{-3}$",
             "franjas en que algún destino externo no cumple el IPLR", float(p2), "Alto",
             "Separar la pérdida de los cortes (H1) de la que empieza fuera del borde, y revisar esta última con "
             "el proveedor"),
        fila("H3", "Segmento del SGA con más retardo que el resto de la red interna",
             "franjas en que el RTT mediano de SGA-I supera cinco veces el de DNS-B", p3, "Muy bajo",
             "Revisar la ruta hacia el segmento del SGA"),
        fila("H4", "\\textit{Goodput} sostenido muy por debajo del acceso de 1 Gbit/s",
             "pruebas TCP con \\textit{goodput} inferior al 20~\\% de la velocidad negociada", p4, "Bajo",
             "Confirmar el ancho de banda contratado y si existe un limitador por equipo"),
    ]
    if visitas is not None and len(visitas):
        no_cumple = int((visitas["ipdv"] == "No cumple").sum())
        evidencia = f"{no_cumple} de {len(visitas)} visitas válidas con IPDV hacia la puerta de enlace sobre el objetivo"
        recomendacion = ("Si la prueba de control descarta el portátil, revisar la carga y la configuración de radio "
                         "de los puntos de acceso de los espacios medidos")
        if control:
            evidencia += (f"; en la prueba de control, el mismo portátil midió {control['cable']:.0f}~ms por cable y "
                          f"{control['wifi']:.0f}~ms junto a un punto de acceso")
            recomendacion = ("Repetir la medición con otro adaptador, para separar su efecto del de la red, y revisar "
                             "la carga y la configuración de radio de los puntos de acceso")
        filas.append(fila("H5", "Variación del retardo en el tramo Wi-Fi por encima del objetivo de 50~ms",
                          evidencia, no_cumple / len(visitas), "Alto", recomendacion))
    orden = {n: i for i, n in enumerate(reversed(NIVELES))}
    m = pd.DataFrame(filas)
    return m.sort_values("criticidad", key=lambda s: s.map(orden), kind="stable").reset_index(drop=True)
