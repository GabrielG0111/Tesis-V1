"""Ruta hacia los destinos externos (mtr): segmentos, estabilidad y localización de la pérdida.

Un salto se clasifica por su posición respecto del primer salto con dirección pública, que es el borde de la
institución: el primero es el acceso (la puerta de enlace), los anteriores al borde son la red interna y los
posteriores, la red del proveedor y el tránsito externo. La pérdida en un salto intermedio que no llega al
destino no es pérdida de la ruta: los enrutadores limitan sus respuestas ICMP. Por eso un evento exige pérdida en
el destino, y se localiza en el primer salto desde el cual la pérdida se mantiene hasta él.
"""
from __future__ import annotations

import ipaddress

import pandas as pd

SIN_RESPUESTA = "???"


def _publica(host: str) -> bool:
    try:
        return ipaddress.ip_address(host).is_global
    except ValueError:
        return False


def _borde(m: pd.DataFrame) -> pd.Series:
    """Salto del borde por destino: el primero cuya dirección más frecuente es pública."""
    resp = m[m["host"] != SIN_RESPUESTA]
    moda = resp.groupby(["destino", "salto"])["host"].agg(lambda s: s.value_counts().index[0]).reset_index()
    pub = moda[moda["host"].map(_publica)]
    return pub.groupby("destino")["salto"].min()


def clasificar(m: pd.DataFrame) -> pd.DataFrame:
    """Agrega la columna `segmento`: acceso, interna, borde o externa."""
    borde = m["destino"].map(_borde(m))
    seg = pd.Series("externa", index=m.index)
    seg[m["salto"] < borde] = "interna"
    seg[m["salto"] == borde] = "borde"
    seg[m["salto"] == 1] = "acceso"
    return m.assign(segmento=seg)


def _destino_de_cada_corrida(m: pd.DataFrame) -> pd.DataFrame:
    """Último salto de cada corrida (sesión y destino), y si es el destino (`llego`).

    La dirección del destino es la más frecuente en el último salto de las corridas que responden.
    """
    ult = m.sort_values("salto").groupby(["sesion_id", "destino"]).tail(1)
    final = ult[ult["host"] != SIN_RESPUESTA].groupby("destino")["host"].agg(lambda s: s.value_counts().index[0])
    ult = ult.assign(llego=ult["host"] == ult["destino"].map(final))
    return ult.set_index(["sesion_id", "destino"])


def resumen(m: pd.DataFrame) -> pd.DataFrame:
    """Una fila por destino y ruta (número de saltos hasta el destino), con el RTT mediano por segmento."""
    c = clasificar(m)
    ult = _destino_de_cada_corrida(c)
    c = c.join(ult[["salto", "llego"]].rename(columns={"salto": "saltos"}), on=["sesion_id", "destino"])
    c = c[c["llego"]]
    filas = []
    for (d, n), g in c.groupby(["destino", "saltos"], sort=False):
        resp = g[g["host"] != SIN_RESPUESTA]
        borde = int(g.loc[g["segmento"] == "borde", "salto"].min())

        def rtt(salto):
            return float(resp.loc[resp["salto"] == salto, "media_ms"].median())
        filas.append({"destino": d, "saltos": int(n), "sesiones": g["sesion_id"].nunique(),
                      "desde": g["hora"].min(), "hasta": g["hora"].max(), "borde": borde,
                      "rtt_puerta": rtt(1), "rtt_interna": rtt(borde - 1), "rtt_borde": rtt(borde),
                      "rtt_primer_externo": rtt(borde + 1), "rtt_destino": rtt(int(n))})
    return pd.DataFrame(filas).sort_values(["destino", "desde"]).reset_index(drop=True)


def eventos_perdida(m: pd.DataFrame, minimo: float = 20.0) -> pd.DataFrame:
    """Corridas con pérdida en el destino de al menos `minimo` %, y el salto en que empieza esa pérdida."""
    c = clasificar(m)
    responden = c[c["host"] != SIN_RESPUESTA].groupby("destino")["salto"].apply(set)
    llego = _destino_de_cada_corrida(c)["llego"]
    columnas = ["sesion_id", "hora", "destino", "llego", "perdida_destino", "perdida_institucion", "salto_inicio",
                "segmento_inicio"]
    filas = []
    for (s, d), g in c.groupby(["sesion_id", "destino"]):
        g = g[g["salto"].isin(responden.get(d, set()))].sort_values("salto")
        alcanzado = bool(llego.get((s, d), False))
        perdida = float(g["perdida_pct"].iloc[-1]) if alcanzado and len(g) else 100.0
        if g.empty or perdida < minimo:
            continue
        inicio = g.iloc[-1]
        for _, fila in g.iloc[::-1].iterrows():   # desde el destino hacia atrás, mientras haya pérdida
            if fila["perdida_pct"] <= 0:
                break
            inicio = fila
        inst = g[g["segmento"].isin(["acceso", "interna", "borde"])]["perdida_pct"]
        filas.append({"sesion_id": s, "hora": g["hora"].iloc[0], "destino": d, "llego": alcanzado,
                      "perdida_destino": perdida,
                      "perdida_institucion": float(inst.max()) if len(inst) else 0.0,
                      "salto_inicio": int(inicio["salto"]), "segmento_inicio": inicio["segmento"]})
    return pd.DataFrame(filas, columns=columnas).sort_values("hora").reset_index(drop=True)


def salto_de_convergencia(cable: pd.DataFrame, wifi: pd.DataFrame) -> dict[str, int]:
    """Por destino, el primer salto en que el Wi-Fi y el cable pasan por la misma dirección (la más frecuente)."""
    def moda(m):
        r = m[m["host"] != SIN_RESPUESTA]
        return r.groupby(["destino", "salto"])["host"].agg(lambda s: s.value_counts().index[0])
    a, b = moda(cable), moda(wifi)
    comun = pd.concat([a.rename("cable"), b.rename("wifi")], axis=1, join="inner")
    iguales = comun[comun["cable"] == comun["wifi"]].reset_index()
    return {d: int(g["salto"].min()) for d, g in iguales.groupby("destino")}


def cortes_con_mtr(m: pd.DataFrame, cortes: pd.DataFrame, duracion: str = "15s") -> pd.Series:
    """Si cada corte (`inicio`, `fin`) se solapa con alguna corrida de mtr.

    La hora de mtr se registra al terminar la corrida, que dura unos 15 s con diez sondeos.
    """
    fin = m.groupby(["sesion_id", "destino"])["hora"].first().to_numpy()
    ini = fin - pd.Timedelta(duracion)
    return pd.Series([bool(((ini <= c.fin) & (fin >= c.inicio)).any()) for c in cortes.itertuples()],
                     index=cortes.index)
