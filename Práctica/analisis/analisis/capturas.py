"""Disección de las capturas de las pruebas web (OE3): fases, anomalías de TCP y limitación por ventana.

tshark lee cada captura y clasifica los segmentos (retransmitidos, fuera de orden, redundantes); este módulo
reconstruye cada conexión y la une a la fila de curl que la produjo. Las direcciones y los nombres reales
solo se usan para identificar el servicio, con la sección [servicios] de codigos.toml.
"""
from __future__ import annotations

import io
import os
import shutil
import subprocess
import tomllib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

TSHARK_LOCAL = Path.home() / ".local/opt/tshark/tshark.sh"
ANALISIS = ("retransmission", "spurious_retransmission", "out_of_order", "window_full", "zero_window")
CAMPOS = ["frame.time_epoch", "tcp.stream", "ip.src", "ip.dst", "tcp.srcport", "tcp.dstport", "tcp.seq", "tcp.ack",
          "tcp.len", "tcp.flags.str", "tcp.options.mss_val", "tls.handshake.type",
          "tls.handshake.extensions_server_name", "tls.handshake.extensions.supported_version",
          "tcp.options.sack.dsack"] + [f"tcp.analysis.{a}" for a in ANALISIS]
MSS_POR_DEFECTO = 1448


def buscar_tshark() -> str:
    """El tshark del sistema o, si no está, el extraído en ~/.local/opt/tshark."""
    ruta = shutil.which("tshark") or (str(TSHARK_LOCAL) if TSHARK_LOCAL.exists() else None)
    if ruta is None:
        raise FileNotFoundError("tshark no está instalado (paquete tshark de Ubuntu)")
    return ruta


def leer_captura(archivo: Path, tshark: str) -> pd.DataFrame:
    orden = [tshark, "-r", str(archivo), "-Y", "tcp.port == 443", "-T", "fields", "-E", "separator=/t",
             "-E", "occurrence=a"]
    for campo in CAMPOS:
        orden += ["-e", campo]
    res = subprocess.run(orden, capture_output=True, text=True, timeout=120)
    if res.returncode != 0:
        raise RuntimeError(f"tshark no pudo leer {archivo.name}: {res.stderr.strip()[-200:]}")
    df = pd.read_csv(io.StringIO(res.stdout), sep="\t", names=CAMPOS, dtype=str, keep_default_na=False, quoting=3)
    df["sesion_id"] = archivo.stem
    return df


def _diseccionar(archivo: Path, tshark: str) -> pd.DataFrame:
    return conexiones(leer_captura(archivo, tshark))


def leer_capturas(carpeta: Path, sesiones: set[str]) -> pd.DataFrame:
    """Conexiones de las capturas de esas sesiones, en paralelo y con la mitad de los núcleos."""
    tshark = buscar_tshark()
    archivos = [a for a in sorted(Path(carpeta).glob("*.pcapng")) if a.stem in sesiones]
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as grupo:
        partes = list(grupo.map(_diseccionar, archivos, [tshark] * len(archivos)))
    return pd.concat(partes, ignore_index=True) if partes else pd.DataFrame()


def _primero(serie: pd.Series) -> float:
    return float(serie.iloc[0]) if len(serie) else np.nan


def conexiones(paquetes: pd.DataFrame) -> pd.DataFrame:
    """Una fila por conexión TLS: RTT del saludo TCP, saludo TLS y anomalías en cada sentido."""
    p = paquetes.copy()
    p["t"] = p["frame.time_epoch"].astype(float) * 1000
    for col, campo in (("seq", "tcp.seq"), ("ack", "tcp.ack"), ("largo", "tcp.len")):
        p[col] = pd.to_numeric(p[campo], errors="coerce").fillna(0).astype(int)
    p["cli"] = p["tcp.dstport"] == "443"
    p["syn"] = p["tcp.flags.str"].str.contains("S")
    filas = []
    for (sesion, _), x in p.groupby(["sesion_id", "tcp.stream"], sort=False):
        c, s = x[x["cli"]], x[~x["cli"]]
        syn, synack = c[c["syn"]], s[s["syn"]]
        hola = c[c["tls.handshake.type"].str.split(",").map(lambda t: "1" in t)]
        if syn.empty or synack.empty or hola.empty:
            continue
        t_synack = synack["t"].iloc[0]
        previos = syn[syn["t"] < t_synack]
        rtt = t_synack - previos["t"].iloc[-1]
        datos = c[c["largo"] > 0]
        inicio_hola, fin = datos["t"].iloc[0], hola["seq"].iloc[0] + hola["largo"].iloc[0]
        resp = s[s["t"] > inicio_hola]
        parcial = _primero(resp.loc[(resp["ack"] > 1) & (resp["ack"] < fin), "t"]) - inicio_hola
        confirmacion = _primero(resp.loc[resp["ack"] >= fin, "t"]) - hola["t"].iloc[0]
        hello = _primero(resp.loc[resp["largo"] > 0, "t"]) - hola["t"].iloc[0]
        mss = pd.to_numeric(synack["tcp.options.mss_val"].iloc[0], errors="coerce")
        mss = MSS_POR_DEFECTO if np.isnan(mss) else min(int(mss), MSS_POR_DEFECTO)
        fila = {"sesion_id": sesion, "inicio": syn["t"].iloc[0], "ip": c["ip.dst"].iloc[0],
                "host": hola["tls.handshake.extensions_server_name"].iloc[0].split(",")[0],
                "tls13": "0x0304" in ",".join(s["tls.handshake.extensions.supported_version"]),
                "rtt_ms": rtt, "syn_repetidos": len(previos) - 1, "hello_ms": hello,
                "servidor_tls_ms": max(0.0, hello - rtt) if not np.isnan(hello) else np.nan,
                "confirmacion_ms": confirmacion, "acuse_parcial_ms": parcial, "acuse_anticipado": bool(parcial < rtt / 2),
                "dsack_srv": bool((s["tcp.options.sack.dsack"] != "").any())}
        for lado, y in (("srv", s), ("cli", c)):
            seg = np.ceil(y["largo"] / mss)
            es = {a: y[f"tcp.analysis.{a}"] != "" for a in ANALISIS}
            fila.update({f"segmentos_{lado}": int(seg.sum()),
                         f"retransmitidos_{lado}": int(seg[es["retransmission"] & ~es["spurious_retransmission"]].sum()),
                         f"redundantes_{lado}": int(seg[es["spurious_retransmission"]].sum()),
                         f"desordenados_{lado}": int(seg[es["out_of_order"]].sum()),
                         f"ventana_{lado}": int((es["window_full"] | es["zero_window"]).sum())})
        filas.append(fila)
    return pd.DataFrame(filas)


def cargar_servicios(ruta: Path) -> dict[str, str]:
    """Sección [servicios] de codigos.toml: «nombre» o «nombre|dirección» → código del servicio."""
    with open(ruta, "rb") as f:
        return dict(tomllib.load(f)["servicios"])


def servicio(host: str, ip: str, tabla: dict[str, str]) -> str:
    codigo = tabla.get(f"{host}|{ip}", tabla.get(host))
    if codigo is None:
        raise KeyError(f"servicio sin código en la sección [servicios] de codigos.toml: {host}")
    return codigo


def servicio_web(web: pd.DataFrame, tabla: dict[str, str]) -> pd.Series:
    """Código del servicio de cada prueba web, por su nombre y por la dirección forzada o la que usó curl."""
    forzada = web["ip_forzada"].fillna("").astype(str)
    ip = forzada.where(forzada != "", web["ip_remota"].fillna("").astype(str))
    host = web["url"].str.extract(r"https?://([^/:]+)")[0]
    return pd.Series([servicio(h, i, tabla) for h, i in zip(host, ip)], index=web.index)


def unir_web(web: pd.DataFrame, con: pd.DataFrame) -> pd.DataFrame:
    """Empareja cada intento de curl con su conexión, por orden dentro de la sesión y el servicio.

    Si una sesión no tiene el mismo número de intentos que de conexiones para un servicio, no se empareja.
    """
    clave = ["sesion_id", "servicio"]
    w, c = web.sort_values("hora").copy(), con.sort_values("inicio").copy()
    for d in (w, c):
        d["orden"] = d.groupby(clave).cumcount()
        d["cuantos"] = d.groupby(clave)["orden"].transform("size")
    return w.merge(c, on=clave + ["orden", "cuantos"])


def atribuir(m: pd.DataFrame) -> pd.DataFrame:
    """Reparte el tiempo total entre la red, el servidor, la transferencia y el cliente.

    La red aporta tres idas y vueltas: el saludo TCP, el saludo TLS 1.3 y la petición. Al servidor se le
    atribuye lo que exceden esa ida y vuelta el saludo TLS y la espera de la respuesta. El resto es del
    cliente: la resolución del nombre, la verificación del certificado y el cifrado.
    """
    m = m.copy()
    m["red_ms"] = 3 * m["rtt_ms"]
    m["servidor_ms"] = m["servidor_tls_ms"] + (m["t_espera_ms"] - m["rtt_ms"]).clip(lower=0)
    m["transferencia_ms"] = m["t_transferencia_ms"]
    m["cliente_ms"] = m["t_total_ms"] - m["red_ms"] - m["servidor_ms"] - m["transferencia_ms"]
    m["vueltas"] = m["t_transferencia_ms"] / m["rtt_ms"]
    return m


def anomalias(con: pd.DataFrame) -> pd.DataFrame:
    """Anomalías de TCP por servicio, en porcentaje de los segmentos con datos."""
    def fila(x: pd.DataFrame) -> pd.Series:
        srv, cli = x["segmentos_srv"].sum(), x["segmentos_cli"].sum()
        return pd.Series({
            "conexiones": len(x), "segmentos": srv,
            "retransmitidos_pct": 100 * x["retransmitidos_srv"].sum() / srv,
            "redundantes_pct": 100 * x["redundantes_srv"].sum() / srv,
            "desordenados_pct": 100 * x["desordenados_srv"].sum() / srv,
            "retransmitidos_cli_pct": 100 * (x["retransmitidos_cli"] + x["redundantes_cli"]).sum() / cli,
            "con_anomalia_pct": 100 * ((x["retransmitidos_srv"] + x["desordenados_srv"]) > 0).mean(),
            "syn_repetidos": x["syn_repetidos"].sum(), "ventana": (x["ventana_srv"] + x["ventana_cli"]).sum(),
            "anticipado_pct": 100 * x["acuse_anticipado"].mean(),
            "acuse_ms": x.loc[x["acuse_anticipado"], "acuse_parcial_ms"].median(),
            "dsack_pct": 100 * x["dsack_srv"].mean(), "rtt_ms": x["rtt_ms"].median()})
    return con.groupby("servicio").apply(fila, include_groups=False).reset_index()


def ventana_subida(ip: pd.DataFrame) -> dict:
    """Ventana de congestión de los flujos TCP de subida frente al producto ancho de banda por retardo."""
    s = ip[(ip["protocolo"].str.upper() == "TCP") & (ip["modo"] == "individual") & (ip["sentido"] == "subida")
           & (ip["error"].fillna("") == "")].dropna(subset=["cwnd_max_kb", "goodput_mbps", "rtt_base_ms"])
    bdp = s["goodput_mbps"] * s["rtt_base_ms"] / 8  # Mbit/s × ms / 8 = kB
    return {"pruebas": len(s), "bdp_kb": bdp.median(), "cwnd_kb": s["cwnd_max_kb"].median(),
            "razon": (s["cwnd_max_kb"] / bdp).median(), "sistema_kb": s["ventana_max_sistema_kb"].median(),
            "retransmisiones": s["retransmisiones"].median() if "retransmisiones" in s else np.nan}
