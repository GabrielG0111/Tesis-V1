"""Veredicto de tres valores frente a la Recomendación ITU-T Y.1541 (Capítulo II)."""
from __future__ import annotations

import pandas as pd
from scipy.stats import beta

# Objetivos de las clases 0 y 1
IPTD_MS = 100.0
IPDV_MS = 50.0
IPLR = 1e-3

CUMPLE, NO_CONCLUYENTE, NO_CUMPLE = "Cumple", "No concluyente", "No cumple"


def clopper_pearson(k: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Intervalo exacto de la proporción k/n. Sin pérdidas, la cota superior es la Ecuación eq:iplr."""
    if n <= 0:
        return float("nan"), float("nan")
    alfa = 1 - conf
    if k == 0:
        return 0.0, 1 - alfa ** (1 / n)
    inf = float(beta.ppf(alfa / 2, k, n - k + 1))
    sup = 1.0 if k == n else float(beta.ppf(1 - alfa / 2, k + 1, n - k))
    return inf, sup


def veredicto_umbral(valor: float, objetivo: float) -> str:
    """Cumple si no supera el objetivo; no cumple si supera el doble; no concluyente entre ambos."""
    if valor <= objetivo:
        return CUMPLE
    if valor > 2 * objetivo:
        return NO_CUMPLE
    return NO_CONCLUYENTE


def veredicto_perdida(k: int, n: int, objetivo: float = IPLR) -> str:
    """Con la cota superior para cumplir y la inferior para no cumplir (doble del objetivo)."""
    inf, sup = clopper_pearson(k, n)
    if sup <= objetivo:
        return CUMPLE
    if inf > 2 * objetivo:
        return NO_CUMPLE
    return NO_CONCLUYENTE


def _veredictos(fila: pd.Series) -> pd.Series:
    return pd.Series({
        "iptd": veredicto_umbral(fila["rtt_medio"], IPTD_MS),
        "ipdv_veredicto": veredicto_umbral(fila["ipdv"], IPDV_MS),
        "iplr": veredicto_perdida(int(fila["enviadas"] - fila["recibidas"]), int(fila["enviadas"])),
    })


def contraste(resumen: pd.DataFrame) -> pd.DataFrame:
    """Veredicto por destino sobre el resumen de `linea_base.resumen_destino`."""
    v = resumen.apply(_veredictos, axis=1).rename(columns={"ipdv_veredicto": "ipdv"})
    return pd.concat([resumen[["destino"]], v], axis=1)


def contraste_por_bloque(mon_valido: pd.DataFrame) -> pd.DataFrame:
    """Veredicto por bloque de monitoreo (franja de un día) y destino."""
    from .linea_base import resumen_destino

    partes = []
    for bloque, grupo in mon_valido.groupby("bloque_id", observed=True):
        r = resumen_destino(grupo)
        if r.empty:
            continue
        v = r.apply(_veredictos, axis=1).rename(columns={"ipdv_veredicto": "ipdv"})
        partes.append(pd.concat([r[["destino", "perdida_pct", "enviadas", "rtt_mediano"]], v], axis=1)
                      .assign(bloque_id=bloque))
    return pd.concat(partes, ignore_index=True) if partes else pd.DataFrame()
