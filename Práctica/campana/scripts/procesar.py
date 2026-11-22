#!/usr/bin/env python3
"""Procesamiento de la campaña (Capítulo II, Secciones 2.6.4 a 2.6.8).

  procesar.py verificar   DIR          indicadores disponibles con el adaptador (Tabla 7)
  procesar.py estabilidad DIR          RSSI en reposo: clase del punto y umbral de CV-2
  procesar.py ocupacion   DIR [DIR…]   ocupación del canal por bloque (delimitación de franjas)
  procesar.py sesiones    [--umbral-rssi 6]   conjunto de datos: procesados/sesiones.csv y fases.csv
  procesar.py publicar                 copias seudonimizadas de las salidas crudas en crudos/

Solo usa la biblioteca estándar de Python 3. Si tshark está instalado, analiza
además las capturas (retransmisiones, segmentos fuera de orden, ventana llena).
"""
import csv
import json
import math
import re
import shutil
import statistics as st
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
LOCALES = RAIZ / "locales"
PROCESADOS = RAIZ / "procesados"
CRUDOS = RAIZ / "crudos"

# Columnas del diccionario de datos (Tabla 11)
COLUMNAS = ["id_sesion", "fecha", "hora_inicio", "punto", "franja", "destino", "origen", "psm",
            "rssi", "ruido", "snr", "canal", "ancho", "mcs", "tasa_nominal", "reintentos", "ocupacion",
            "mtu", "pmtud_ok", "rtt_min", "rtt_mediana", "rtt_media", "rtt_p95", "ipdv", "sondas", "perdidas",
            "goodput", "retx", "eficiencia_tcp", "rwnd_max", "retardo_bufer",
            "jitter_udp", "perdida_udp", "fuera_orden_udp", "limitacion",
            "t_dns", "t_tcp", "t_tls", "t_primer_byte", "t_transferencia", "t_total",
            "volumen", "valida", "motivo"]


# ---------------------------------------------------------------- utilidades
def leer_env(ruta):
    datos = {}
    if ruta.exists():
        for linea in ruta.read_text(errors="replace").splitlines():
            if "=" in linea:
                k, v = linea.split("=", 1)
                datos[k.strip()] = v.strip()
    return datos


def cuantil(xs, q):
    """Cuantil con interpolación lineal (equivale al tipo 7 de R y al de numpy por omisión)."""
    s = sorted(xs)
    if not s:
        return None
    p = (len(s) - 1) * q
    i = math.floor(p)
    return s[i] + (s[min(i + 1, len(s) - 1)] - s[i]) * (p - i)


def mediana(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None


def moda(xs):
    xs = [x for x in xs if x is not None]
    return Counter(xs).most_common(1)[0][0] if xs else None


def r(x, d=3):
    return None if x is None else round(x, d)


def canal_de(freq):
    if freq is None:
        return None
    f = int(round(freq))
    if 2412 <= f <= 2472:
        return (f - 2407) // 5
    if f == 2484:
        return 14
    if 5000 < f < 5900:
        return (f - 5000) // 5
    if 5925 < f < 7125:
        return (f - 5950) // 5
    return None


# ---------------------------------------------------------------- iw
RE_NUM = re.compile(r"-?\d+(?:\.\d+)?")


def tasa(texto):
    """De «650.0 MBit/s VHT-MCS 7 80MHz short GI VHT-NSS 2» extrae tasa, MCS, NSS y ancho."""
    m = re.search(r"([\d.]+)\s*MBit/s", texto)
    mcs = re.search(r"(?:VHT|HE|EHT)-MCS (\d+)", texto) or re.search(r"\bMCS (\d+)", texto)
    nss = re.search(r"(?:VHT|HE|EHT)-NSS (\d+)", texto)
    ancho = re.search(r"(\d+)MHz", texto)
    return (float(m.group(1)) if m else None, int(mcs.group(1)) if mcs else None,
            int(nss.group(1)) if nss else None, int(ancho.group(1)) if ancho else None)


def leer_iw(ruta):
    """Devuelve una muestra por bloque «### <tiempo>» del registro de muestreo_iw.sh."""
    muestras, actual, sec = [], None, None
    if not ruta.exists():
        return muestras
    for linea in ruta.read_text(errors="replace").splitlines():
        if linea.startswith("### "):
            if actual:
                muestras.append(actual)
            actual, sec = {"t": float(linea[4:].split()[0]), "survey": []}, None
            continue
        if actual is None:
            continue
        l = linea.strip()
        if l.startswith("Connected to"):
            actual["bssid"], actual["conectado"], sec = l.split()[2], True, "link"
        elif l.startswith("Not connected"):
            actual["conectado"] = False
        elif l.startswith("Station "):
            sec = "station"
        elif l.startswith("Survey data from"):
            sec = "survey"
            actual["survey"].append({})
        elif l.startswith("Interface "):
            sec = "info"
        elif l.startswith("Power save:"):
            actual["psm"] = l.split(":", 1)[1].strip()
        elif ":" in l:
            k, v = [x.strip() for x in l.split(":", 1)]
            nums = RE_NUM.findall(v)
            if sec == "link":
                if k == "SSID":
                    actual["ssid"] = v
                elif k == "freq" and nums:
                    actual["freq"] = float(nums[0])
                elif k == "signal" and nums:
                    actual.setdefault("signal", int(float(nums[0])))
                elif k == "tx bitrate":
                    actual["tx"] = tasa(v)
            elif sec == "station":
                if k == "signal" and nums:
                    actual["signal"] = int(float(nums[0]))
                elif k == "tx packets" and nums:
                    actual["tx_packets"] = int(nums[0])
                elif k == "tx retries" and nums:
                    actual["tx_retries"] = int(nums[0])
                elif k == "tx failed" and nums:
                    actual["tx_failed"] = int(nums[0])
                elif k == "tx bitrate":
                    actual["tx"] = tasa(v)
            elif sec == "survey" and actual["survey"]:
                s = actual["survey"][-1]
                if k == "frequency":
                    s["freq"], s["en_uso"] = float(nums[0]) if nums else None, "[in use]" in v
                elif k == "noise" and nums:
                    s["noise"] = int(float(nums[0]))
                elif k == "channel active time" and nums:
                    s["active"] = int(nums[0])
                elif k == "channel busy time" and nums:
                    s["busy"] = int(nums[0])
        elif sec == "info" and l.startswith("channel"):
            m = re.search(r"channel (\d+) \(([\d.]+) MHz\)(?:, width: (\d+) MHz)?", l)
            if m:
                actual["canal"], actual["freq_info"] = int(m.group(1)), float(m.group(2))
                if m.group(3):
                    actual["ancho"] = int(m.group(3))
    if actual:
        muestras.append(actual)
    for m in muestras:  # entrada del canal en uso
        uso = [s for s in m["survey"] if s.get("en_uso")]
        m["uso"] = uso[0] if uso else {}
    return muestras


def delta_contador(valores):
    """Suma de incrementos positivos (tolera reinicios del contador)."""
    vals = [v for v in valores if v is not None]
    return sum(b - a for a, b in zip(vals, vals[1:]) if b >= a) if len(vals) > 1 else None


def indicadores(muestras):
    """Indicadores de una sesión a partir de las muestras por segundo (Ecuaciones 3 y 4)."""
    if not muestras:
        return {}
    señal = [m.get("signal") for m in muestras]
    ruido = [m["uso"].get("noise") for m in muestras]
    tx = [m.get("tx") or (None, None, None, None) for m in muestras]
    paquetes = delta_contador([m.get("tx_packets") for m in muestras])
    reint = delta_contador([m.get("tx_retries") for m in muestras])
    activo = delta_contador([m["uso"].get("active") for m in muestras])
    ocupado = delta_contador([m["uso"].get("busy") for m in muestras])
    rssi, nz = mediana(señal), mediana(ruido)
    freq = moda([m.get("freq") or m.get("freq_info") for m in muestras])
    return {
        "rssi": rssi, "ruido": nz, "snr": (rssi - nz) if rssi is not None and nz is not None else None,
        "canal": moda([m.get("canal") for m in muestras]) or canal_de(freq),
        "ancho": moda([m.get("ancho") for m in muestras]) or moda([t[3] for t in tx]),
        "mcs": moda([t[1] for t in tx]), "tasa_nominal": mediana([t[0] for t in tx]),
        "reintentos": 100 * reint / paquetes if paquetes and reint is not None else None,
        "ocupacion": 100 * ocupado / activo if activo and ocupado is not None else None,
        "psm": "on" if any(m.get("psm") == "on" for m in muestras) else ("off" if any(m.get("psm") for m in muestras) else None),
        "bssids": sorted({m["bssid"] for m in muestras if m.get("bssid")}),
    }


# ---------------------------------------------------------------- modos del piloto
def modo_verificar(dir_):
    ms = leer_iw(Path(dir_) / "iw.log")
    if not ms:
        sys.exit("No hay muestras de iw en " + str(dir_))
    periodo = mediana([b["t"] - a["t"] for a, b in zip(ms, ms[1:])])
    campos = [
        ("RSSI (dBm)", lambda m: m.get("signal")),
        ("Ruido (dBm)", lambda m: m["uso"].get("noise")),
        ("Canal", lambda m: m.get("canal") or canal_de(m.get("freq"))),
        ("Ancho de canal (MHz)", lambda m: m.get("ancho") or (m.get("tx") or [None] * 4)[3]),
        ("MCS", lambda m: (m.get("tx") or [None] * 4)[1]),
        ("Tasa nominal (Mbit/s)", lambda m: (m.get("tx") or [None] * 4)[0]),
        ("Reintentos (contador)", lambda m: m.get("tx_retries")),
        ("Tramas transmitidas (contador)", lambda m: m.get("tx_packets")),
        ("Tiempo de canal activo (ms)", lambda m: m["uso"].get("active")),
        ("Tiempo de canal ocupado (ms)", lambda m: m["uso"].get("busy")),
        ("Ahorro de energía", lambda m: m.get("psm")),
    ]
    filas = []
    print(f"\nMuestras: {len(ms)} · periodo mediano entre lecturas: {periodo:.2f} s\n" if periodo else f"\nMuestras: {len(ms)}\n")
    print(f"{'Indicador':32} {'Disponible':11} {'Cambia':7} Ejemplo")
    for nombre, f in campos:
        vals = [f(m) for m in ms]
        presentes = [v for v in vals if v is not None]
        disp = f"{100 * len(presentes) / len(ms):.0f} %"
        cambia = "sí" if len(set(presentes)) > 1 else "no"
        ej = presentes[len(presentes) // 2] if presentes else "—"
        print(f"{nombre:32} {disp:11} {cambia:7} {ej}")
        filas.append({"indicador": nombre, "disponible_pct": disp, "cambia": cambia, "ejemplo": ej})
    ind = indicadores(ms)
    print(f"\nSNR calculable: {'sí' if ind.get('snr') is not None else 'no (el controlador no informa el ruido)'}")
    print(f"Reintentos de la ventana: {r(ind.get('reintentos'), 2)} % · ocupación: {r(ind.get('ocupacion'), 1)} %")
    with open(Path(dir_) / "verificacion.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)


def clase_punto(rssi):
    return "P1 (señal alta)" if rssi >= -60 else ("P2 (señal media)" if rssi >= -70 else "P3 (señal baja)")


def modo_estabilidad(dir_):
    ms = leer_iw(Path(dir_) / "iw.log")
    rs = [m.get("signal") for m in ms if m.get("signal") is not None]
    if not rs:
        sys.exit("No hay lecturas de RSSI.")
    med = st.median(rs)
    p95 = cuantil([abs(x - med) for x in rs], 0.95)
    umbral = 6 if p95 <= 3 else 2 * p95
    env = leer_env(Path(dir_) / "sesion.env")
    print(f"\nPunto {env.get('punto', '?')} · {env.get('lugar', '')}")
    print(f"Lecturas: {len(rs)} · RSSI mediana: {med:.1f} dBm · rango: {min(rs)} a {max(rs)} dBm")
    print(f"Percentil 95 de |RSSI − mediana|: {p95:.1f} dB")
    print(f"Clase según la mediana: {clase_punto(med)}")
    print(f"Umbral del criterio CV-2: {umbral:.1f} dB" + (" (se mantiene 6 dB)" if p95 <= 3 else " (ajustado: doble del percentil 95)"))
    with open(Path(dir_) / "estabilidad.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["punto", "lugar", "lecturas", "rssi_mediana", "rssi_min", "rssi_max", "p95_desviacion", "clase", "umbral_cv2"])
        w.writerow([env.get("punto"), env.get("lugar"), len(rs), med, min(rs), max(rs), round(p95, 2), clase_punto(med), round(umbral, 2)])


def modo_ocupacion(dirs):
    from datetime import datetime
    filas = []
    for d in dirs:
        ms = leer_iw(Path(d) / "iw.log")
        if not ms:
            continue
        ind = indicadores(ms)
        ini = datetime.fromtimestamp(ms[0]["t"])
        filas.append((ini, leer_env(Path(d) / "sesion.env").get("punto", "?"), (ms[-1]["t"] - ms[0]["t"]) / 60, ind.get("ocupacion"), ind.get("rssi")))
    print(f"\n{'Inicio':17} {'Punto':6} {'Minutos':>8} {'Ocupación':>10} {'RSSI':>6}")
    for ini, p, mins, oc, rs in sorted(filas):
        print(f"{ini:%Y-%m-%d %H:%M} {p:6} {mins:8.1f} {('—' if oc is None else f'{oc:.1f} %'):>10} {('—' if rs is None else rs):>6}")
    if len(filas) > 1:
        validas = [f for f in filas if f[3] is not None]
        if validas:
            baja, alta = min(validas, key=lambda f: f[3]), max(validas, key=lambda f: f[3])
            print(f"\nMenor ocupación: {baja[0]:%H:%M} ({baja[3]:.1f} %) · mayor ocupación: {alta[0]:%H:%M} ({alta[3]:.1f} %)")


# ---------------------------------------------------------------- salidas de cada herramienta
def leer_fping(dir_):
    rtts = [float(m.group(1)) for m in re.finditer(r"\], \d+ bytes, ([\d.]+) ms", (dir_ / "fping.txt").read_text(errors="replace"))] \
        if (dir_ / "fping.txt").exists() else []
    xmt = rcv = None
    res = dir_ / "fping_resumen.txt"
    if res.exists():
        m = re.search(r"xmt/rcv/%loss = (\d+)/(\d+)/", res.read_text(errors="replace"))
        if m:
            xmt, rcv = int(m.group(1)), int(m.group(2))
    if xmt is None and rtts:
        xmt, rcv = len(rtts), len(rtts)
    return rtts, xmt, rcv


def leer_mtu(dir_):
    mtu = pmtud = None
    tp = dir_ / "tracepath.txt"
    if tp.exists():
        m = re.search(r"pmtu (\d+)", tp.read_text(errors="replace").split("Resume")[-1])
        mtu = int(m.group(1)) if m else None
    df = dir_ / "ping_df.txt"
    if df.exists():
        bloques = re.split(r"### tamano=(\d+) codigo=(\d+)", df.read_text(errors="replace"))
        intentos = [(int(bloques[i]), int(bloques[i + 1]), bloques[i - 1]) for i in range(1, len(bloques) - 1, 3)]
        exito = [t for t, c, _ in intentos if c == 0]
        if exito:
            mtu_ping = max(exito) + 28
            mtu = mtu or mtu_ping
            fallidos = [txt for t, c, txt in intentos if c != 0]
            if not fallidos:
                pmtud = "no requerido"
            else:
                aviso = any(re.search(r"Frag needed|message too long|mtu ?=", txt) for txt in fallidos)
                pmtud = "si" if aviso else "no"
    return mtu, pmtud


def leer_json(ruta):
    try:
        return json.loads(ruta.read_text(errors="replace"))
    except Exception:
        return None


def leer_tcp(dir_, mtu):
    runs, incompletas = [], 0
    for ruta in sorted(dir_.glob("iperf_tcp_*.json")):
        j = leer_json(ruta)
        if not j or "error" in j or "end" not in j:
            incompletas += 1
            continue
        fin = j["end"]
        rec, env = fin.get("sum_received", {}), fin.get("sum_sent", {})
        dur = rec.get("seconds") or 0
        if dur and dur < 0.9 * j.get("start", {}).get("test_start", {}).get("duration", dur):
            incompletas += 1
        runs.append({"bps": rec.get("bits_per_second"), "bytes_rx": rec.get("bytes", 0), "bytes_tx": env.get("bytes"),
                     "retx": env.get("retransmits"), "rcvbuf": j.get("start", {}).get("rcvbuf_actual")})
    if not runs:
        return {"incompleta": incompletas > 0}
    retx = sum(x["retx"] for x in runs if x["retx"] is not None) if any(x["retx"] is not None for x in runs) else None
    tx = sum(x["bytes_tx"] for x in runs if x["bytes_tx"]) or None
    mss = (mtu or 1500) - 40
    return {"goodput": mediana([x["bps"] / 1e6 for x in runs if x["bps"]]), "retx": retx,
            "eficiencia_tcp": 100 * (tx - retx * mss) / tx if tx and retx is not None else None,
            "bytes": sum(x["bytes_rx"] for x in runs), "rcvbuf": mediana([x["rcvbuf"] for x in runs]),
            "incompleta": incompletas > 0}


def leer_udp(dir_):
    j = leer_json(dir_ / "iperf_udp.json")
    if not j or "error" in j or "end" not in j:
        return {"incompleta": True}
    s = j["end"].get("sum", {})
    ooo = sum(x.get("udp", {}).get("out_of_order", 0) for x in j["end"].get("streams", []))
    return {"jitter_udp": s.get("jitter_ms"), "perdida_udp": s.get("lost_percent"), "fuera_orden_udp": ooo,
            "bytes": s.get("bytes", 0), "incompleta": False}


def leer_ping_carga(dir_):
    rtts = []
    for ruta in dir_.glob("ping_carga_*.txt"):
        rtts += [float(x) for x in re.findall(r"time=([\d.]+) ms", ruta.read_text(errors="replace"))]
    return rtts


def leer_curl(dir_):
    filas = []
    ruta = dir_ / "curl.txt"
    if ruta.exists():
        for linea in ruta.read_text(errors="replace").splitlines():
            kv = dict(x.split("=", 1) for x in linea.split() if "=" in x)
            if "total" not in kv:
                continue
            try:
                v = {k: float(kv[k].replace(",", ".")) * 1000 for k in ("namelookup", "connect", "appconnect", "starttransfer", "total")}
            except ValueError:
                continue
            if kv.get("codigo", "000") == "000":
                continue
            tls = v["appconnect"] > 0                      # sin TLS (http://), curl informa appconnect = 0
            base = v["appconnect"] if tls else v["connect"]
            filas.append({"servicio": kv.get("servicio"), "t_dns": r(v["namelookup"]), "t_tcp": r(v["connect"] - v["namelookup"]),
                          "t_tls": r(v["appconnect"] - v["connect"]) if tls else None, "t_primer_byte": r(v["starttransfer"] - base),
                          "t_transferencia": r(v["total"] - v["starttransfer"]), "t_total": r(v["total"]), "bytes": float(kv.get("tamano", 0))})
    return filas


def leer_dig(dir_):
    tiempos = defaultdict(list)
    ruta = dir_ / "dig.txt"
    if ruta.exists():
        actual = None
        for linea in ruta.read_text(errors="replace").splitlines():
            m = re.match(r"### servicio=(\S+)", linea)
            if m:
                actual = m.group(1)
            m = re.search(r"Query time: (\d+) msec", linea)
            if m and actual:
                tiempos[actual].append(int(m.group(1)))
    return tiempos


def leer_captura(dir_, puerto=5201):
    """Anomalías de transporte del flujo iperf3, si tshark está disponible."""
    cap = dir_ / "captura.pcap"
    if not cap.exists() or not shutil.which("tshark"):
        return {}
    banderas = {"retransmission": "retx_cap", "fast_retransmission": "retx_rapidas", "out_of_order": "fuera_orden_tcp",
                "duplicate_ack": "ack_duplicados", "window_full": "ventana_llena", "zero_window": "ventana_cero"}
    res = {}
    for bandera, clave in banderas.items():
        p = subprocess.run(["tshark", "-r", str(cap), "-Y", f"tcp.port=={puerto} && tcp.analysis.{bandera}", "-T", "fields", "-e", "frame.number"],
                           capture_output=True, text=True)
        res[clave] = len([x for x in p.stdout.splitlines() if x.strip()])
    p = subprocess.run(["tshark", "-r", str(cap), "-Y", f"tcp.dstport=={puerto}", "-T", "fields", "-e", "tcp.window_size"],
                       capture_output=True, text=True)
    ventanas = [int(x) for x in p.stdout.split() if x.isdigit()]
    res["rwnd_cap"] = max(ventanas) if ventanas else None
    # Heurística coherente con la Sección 2.6.4: ventana llena → rwnd; pérdidas → cwnd; si no, capacidad
    res["limitacion"] = "rwnd" if res["ventana_llena"] else ("cwnd" if res["retx_cap"] + res["retx_rapidas"] else "capacidad")
    return res


# ---------------------------------------------------------------- conjunto de datos
def procesar_sesion(dir_):
    env = leer_env(dir_ / "sesion.env")
    fila = dict.fromkeys(COLUMNAS)
    fila.update({k: env.get(k) for k in ("id_sesion", "fecha", "hora_inicio", "franja", "destino", "origen")})
    fila["punto"] = env.get("punto", "").lower() if env.get("punto") == "CABLE" else env.get("punto")
    motivos, revisar = [], []

    ind = indicadores(leer_iw(dir_ / "iw.log")) if env.get("medio") == "wifi" else {}
    for k in ("rssi", "ruido", "snr", "canal", "ancho", "mcs", "tasa_nominal", "reintentos", "ocupacion"):
        fila[k] = r(ind.get(k), 2) if isinstance(ind.get(k), float) else ind.get(k)
    psm = "on" if "on" in (env.get("psm_inicio"), env.get("psm_fin"), ind.get("psm")) else (ind.get("psm") or env.get("psm_inicio") or None)
    fila["psm"] = psm
    if psm == "on":
        motivos.append("CV-1 ahorro de energía activo")
    if len(ind.get("bssids", [])) > 1 or (env.get("bssid_inicio") and env.get("bssid_fin") and env["bssid_inicio"] != env["bssid_fin"]):
        motivos.append("CV-3 cambio de punto de acceso")
    if env.get("ip_fin") and env.get("ip_propia") and env["ip_fin"] != env["ip_propia"]:
        motivos.append("CV-3 cambio de dirección IP")

    mtu, pmtud = leer_mtu(dir_)
    fila["mtu"], fila["pmtud_ok"] = mtu, pmtud
    rtts, xmt, rcv = leer_fping(dir_)
    if rtts:
        fila.update({"rtt_min": r(min(rtts)), "rtt_mediana": r(st.median(rtts)), "rtt_media": r(st.mean(rtts)),
                     "rtt_p95": r(cuantil(rtts, 0.95)), "ipdv": r(cuantil(rtts, 1 - 1e-3) - min(rtts))})
    fila["sondas"], fila["perdidas"] = xmt, (xmt - rcv) if xmt is not None else None
    if xmt is None or xmt < int(env.get("fping_sondas", 1000)):
        motivos.append("CV-4 fping incompleto")

    tcp = leer_tcp(dir_, mtu)
    fila.update({k: r(tcp.get(k), 2) for k in ("goodput", "eficiencia_tcp")})
    fila["retx"] = tcp.get("retx")
    if tcp.get("incompleta"):
        motivos.append("CV-4 iperf3 TCP incompleto")
    carga = leer_ping_carga(dir_)
    if carga and rtts:
        fila["retardo_bufer"] = r(100 * (st.mean(carga) - min(rtts)) / min(rtts), 1)
    udp = leer_udp(dir_)
    fila.update({k: r(udp.get(k), 4) if isinstance(udp.get(k), float) else udp.get(k) for k in ("jitter_udp", "perdida_udp", "fuera_orden_udp")})
    if udp.get("incompleta"):
        motivos.append("CV-4 iperf3 UDP incompleto")

    cap = leer_captura(dir_)
    fila["limitacion"] = cap.get("limitacion")
    rmem = env.get("tcp_rmem", "").split()
    rwnd = cap.get("rwnd_cap") or tcp.get("rcvbuf") or (int(rmem[-1]) if rmem else None)
    fila["rwnd_max"] = r(rwnd / 1024, 0) if rwnd else None

    fases = leer_curl(dir_)
    for k in ("t_dns", "t_tcp", "t_tls", "t_primer_byte", "t_transferencia", "t_total"):
        fila[k] = r(mediana([f[k] for f in fases]), 2)
    vol = tcp.get("bytes", 0) + udp.get("bytes", 0) + (xmt or 0) * 84 + len(carga) * 84 + sum(f["bytes"] for f in fases)
    fila["volumen"] = r(vol / 1e6, 1)

    if env.get("ntp_inicio") != "yes" or env.get("ntp_fin") not in (None, "yes"):
        revisar.append("CV-5 reloj sin sincronizar")
    if env.get("incidentes"):
        revisar.append("CV-5 incidente en la bitácora")
    if env.get("interrumpida") == "si":
        motivos.append("CV-4 sesión interrumpida")
    fila["valida"] = 0 if motivos else 1
    fila["motivo"] = "; ".join(motivos + [f"revisar: {x}" for x in revisar])
    detalle = [{"id_sesion": fila["id_sesion"], **f} for f in fases]
    dig = leer_dig(dir_)
    for d in detalle:
        d["t_dns_dig"] = mediana(dig.get(d["servicio"], []))
    detalle = [{k: (r(v) if isinstance(v, float) else v) for k, v in d.items()} for d in detalle]
    return fila, detalle, cap


def modo_sesiones(umbral_rssi=6.0):
    dirs = sorted(p.parent for p in LOCALES.glob("*/*/sesion.env") if p.parent.parent.name != "piloto")
    if not dirs:
        sys.exit("No hay sesiones en " + str(LOCALES))
    filas, fases, capturas = [], [], []
    for d in dirs:
        fila, det, cap = procesar_sesion(d)
        filas.append(fila)
        fases += det
        if cap:
            capturas.append({"id_sesion": fila["id_sesion"], **cap})
    # CV-2: RSSI de la sesión frente a la mediana del punto (sesiones aún válidas)
    por_punto = defaultdict(list)
    for f in filas:
        if f["rssi"] is not None and f["valida"]:
            por_punto[f["punto"]].append(f["rssi"])
    for f in filas:
        ref = st.median(por_punto[f["punto"]]) if por_punto.get(f["punto"]) else None
        if f["valida"] and ref is not None and abs(f["rssi"] - ref) > umbral_rssi:
            f["valida"] = 0
            f["motivo"] = "; ".join(x for x in [f"CV-2 señal apartada {abs(f['rssi'] - ref):.1f} dB de la mediana del punto", f["motivo"]] if x)
    # CV-6: límites exteriores de Tukey (3 × RIC) por estrato; solo marca para revisión
    por_estrato = defaultdict(list)
    for f in filas:
        if f["valida"]:
            por_estrato[(f["punto"], f["franja"], f["destino"])].append(f)
    for grupo in por_estrato.values():
        if len(grupo) < 4:
            continue
        for var in ("goodput", "rtt_mediana"):
            xs = [f[var] for f in grupo if f[var] is not None]
            if len(xs) < 4:
                continue
            q1, q3 = cuantil(xs, 0.25), cuantil(xs, 0.75)
            for f in grupo:
                if f[var] is not None and not (q1 - 3 * (q3 - q1) <= f[var] <= q3 + 3 * (q3 - q1)):
                    f["motivo"] = "; ".join(x for x in [f["motivo"], f"revisar: CV-6 {var} fuera de los límites de Tukey"] if x)
    PROCESADOS.mkdir(exist_ok=True)
    escribir(PROCESADOS / "sesiones.csv", filas, COLUMNAS)
    seud = cargar_seudonimos()
    for d in fases:
        d["servicio"] = codigo(seud, "SERV", d["servicio"])
    guardar_seudonimos(seud)
    escribir(PROCESADOS / "fases.csv", fases, ["id_sesion", "servicio", "t_dns", "t_dns_dig", "t_tcp", "t_tls", "t_primer_byte", "t_transferencia", "t_total", "bytes"])
    if capturas:
        escribir(PROCESADOS / "capturas.csv", capturas, list(capturas[0]))
    validas = sum(f["valida"] for f in filas)
    print(f"{len(filas)} sesiones procesadas: {validas} válidas, {len(filas) - validas} descartadas.")
    for f in filas:
        estado = "válida" if f["valida"] else "DESCARTADA"
        print(f"  {f['id_sesion']}: {estado}" + (f" ({f['motivo']})" if f["motivo"] else "")
              + f" · goodput {f['goodput']} Mbit/s · RTT mediano {f['rtt_mediana']} ms · IPDV {f['ipdv']} ms")
    print(f"Escrito {PROCESADOS / 'sesiones.csv'} y fases.csv" + (" y capturas.csv" if capturas else " (sin tshark: no se analizaron las capturas)"))


def escribir(ruta, filas, columnas):
    with open(ruta, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=columnas, extrasaction="ignore")
        w.writeheader()
        for f in filas:
            w.writerow({k: ("" if f.get(k) is None else f.get(k)) for k in columnas})


# ---------------------------------------------------------------- seudonimización
RE_MAC = re.compile(r"\b(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}\b")
RE_IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
RE_IPV6 = re.compile(r"(?<![\w:])(?=[0-9a-fA-F:]*[a-fA-F]|[0-9a-fA-F:]*::)(?:[0-9a-fA-F]{0,4}:){2,7}[0-9a-fA-F]{0,4}(?![\w:])")


def cargar_seudonimos():
    ruta = LOCALES / "seudonimos.json"
    return json.loads(ruta.read_text()) if ruta.exists() else {}


def guardar_seudonimos(seud):
    LOCALES.mkdir(exist_ok=True)
    (LOCALES / "seudonimos.json").write_text(json.dumps(seud, indent=1, ensure_ascii=False))


def codigo(seud, prefijo, valor):
    if valor is None:
        return None
    clave = f"{prefijo}|{valor}"
    if clave not in seud:
        seud[clave] = f"{prefijo}-{sum(1 for k in seud if k.startswith(prefijo + '|')) + 1}"
    return seud[clave]


def seudonimizar(texto, seud, env):
    for k, pre in (("ip_destino", "DEST-" + env.get("destino", "x").upper()), ("ip_propia", "EQUIPO-IP"), ("resolutor", "RESOLUTOR")):
        if env.get(k):
            seud.setdefault(f"FIJO|{env[k]}", pre)
    for clave, cod in list(seud.items()):  # nombres de servicios y destinos ya conocidos
        if clave.startswith(("SERV|", "FIJO|")):
            texto = texto.replace(clave.split("|", 1)[1], cod)
    texto = re.sub(r"(SSID: ).*", lambda m: m.group(1) + codigo(seud, "RED", m.group(0)[6:]), texto)
    texto = re.sub(r"(HOST: )(\S+)", r"\1EQUIPO", texto)
    texto = RE_MAC.sub(lambda m: codigo(seud, "MAC", m.group(0).lower()), texto)
    texto = RE_IPV6.sub(lambda m: codigo(seud, "IP6", m.group(0).lower()), texto)
    texto = RE_IPV4.sub(lambda m: m.group(0) if m.group(0).startswith(("127.", "0.0.0.0", "255.")) else codigo(seud, "IP", m.group(0)), texto)
    return texto


def modo_publicar():
    seud = cargar_seudonimos()
    n = 0
    for env_ruta in sorted(LOCALES.glob("*/*/sesion.env")):
        d = env_ruta.parent
        if d.parent.name == "piloto":
            continue
        env = leer_env(env_ruta)
        for url in re.findall(r"servicio=(\S+)", (d / "curl.txt").read_text(errors="replace") if (d / "curl.txt").exists() else ""):
            codigo(seud, "SERV", url)
            host = re.sub(r"^[a-z]+://", "", url).split("/")[0].split(":")[0]
            seud.setdefault(f"FIJO|{host}", seud[f"SERV|{url}"] + "-HOST")
        if env.get("ip_destino") and not RE_IPV4.fullmatch(env["ip_destino"]):
            seud.setdefault(f"FIJO|{env['ip_destino']}", "DEST-" + env.get("destino", "x").upper())
        destino = CRUDOS / d.parent.name / d.name
        destino.mkdir(parents=True, exist_ok=True)
        for f in sorted(d.iterdir()):
            if f.name.startswith(".") or f.suffix in (".pcap", ".pcapng") or f.name == "SHA256SUMS":
                continue
            (destino / f.name).write_text(seudonimizar(f.read_text(errors="replace"), seud, env), encoding="utf-8")
        # sumas de verificación: las de las copias y la del original de la captura
        lineas = []
        for f in sorted(destino.iterdir()):
            if f.name != "SHA256SUMS":
                lineas.append(f"{subprocess.run(['sha256sum', str(f)], capture_output=True, text=True).stdout.split()[0]}  {f.name}")
        orig = d / "SHA256SUMS"
        if orig.exists():
            lineas += [f"{x}  (original, no versionado)" for x in orig.read_text().splitlines() if x.endswith(".pcap")]
        (destino / "SHA256SUMS").write_text("\n".join(lineas) + "\n")
        n += 1
    guardar_seudonimos(seud)
    print(f"{n} sesiones publicadas en {CRUDOS} (seudonimizadas; tabla de códigos en locales/seudonimos.json, que no se versiona).")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "verificar":
        modo_verificar(a[1])
    elif a[0] == "estabilidad":
        modo_estabilidad(a[1])
    elif a[0] == "ocupacion":
        modo_ocupacion(a[1:])
    elif a[0] == "sesiones":
        modo_sesiones(float(a[a.index("--umbral-rssi") + 1]) if "--umbral-rssi" in a else 6.0)
    elif a[0] == "publicar":
        modo_publicar()
    else:
        sys.exit(__doc__)
