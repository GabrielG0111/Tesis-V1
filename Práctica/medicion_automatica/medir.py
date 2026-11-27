#!/usr/bin/env python3
"""
medir.py: una sesión de medición del desempeño extremo a extremo (TFG Tema 1).

Pasos, con ráfagas cortas y pausas entre pruebas:
  1. Contexto: interfaz, IP, gateway, DNS, enlace, NTP, contadores.
  2. Sondas ICMP (fping): RTT, variación del retardo y pérdida por destino.
  3. Trazado de ruta (mtr): pérdida y RTT por salto.
  4. MTU de la ruta (tracepath + ping con bit DF).
  5. DNS (dig): tiempo de resolución por servidor y dominio.
  6. Web (curl): tiempo por fase (DNS, TCP, TLS, espera, transferencia).
     Durante 5 y 6 se captura el tráfico propio (dumpcap) para Wireshark.
  7. iperf3 (si está activado): goodput TCP (RFC 6349) y jitter/pérdida UDP.
  8. Indicadores WiFi (iw), solo si la interfaz es inalámbrica.

Cada resultado se agrega como fila a un CSV en la carpeta de datos. Las
salidas originales de cada herramienta quedan en datos/crudo/<sesion>/.
Solo se observa el tráfico del propio equipo; no se escanea la red.

Modo Wi-Fi (componente B en el mismo equipo fijo, desde la v1.6):
  python3 medir.py --interfaz wifi
ata cada herramienta a la interfaz inalámbrica (fping/ping/mtr -I, curl
--interface, iperf3 --bind-dev, dig -b) y guarda en datos_wifi/. Sin
--interfaz, la sesión es idéntica a la de la v1.5 (componente A, por cable).
La configuración de red que necesita la deja wifi_fijo.sh configurar.
"""

import argparse
import csv
import fcntl
import json
import os
import re
import shutil
import signal
import socket
import statistics
import subprocess
import tempfile
import time
import tomllib
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

VERSION = "1.6"
BASE = Path(__file__).resolve().parent
# Interfaz a la que se atan todas las herramientas (modo Wi-Fi). None = por
# cable, como hasta la v1.5: cada herramienta sale por la ruta por defecto.
ATAR = None
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]

COLUMNAS = {
    "sesiones": [
        "sesion_id", "inicio_local", "inicio_utc", "duracion_s", "punto", "franja",
        "dia_semana", "nota", "equipo", "interfaz", "tipo_acceso", "ip", "gateway",
        "servidores_dns", "velocidad_enlace_mbps", "duplex", "mtu_interfaz",
        "ntp_sincronizado", "carga_cpu_1min", "rx_mb_sesion", "tx_mb_sesion",
        "errores_interfaz_sesion", "descartes_interfaz_sesion", "captura",
        "advertencias", "pasos_con_error", "version_script",
    ],
    "ping": [
        "sesion_id", "hora", "destino", "tipo_destino", "enviadas", "recibidas",
        "perdida_pct", "rtt_min_ms", "rtt_media_ms", "rtt_mediana_ms", "rtt_p95_ms",
        "rtt_max_ms", "rtt_desv_ms", "jitter_consecutivo_ms", "ipdv_p95_menos_min_ms",
        "error", "ip",
    ],
    "ping_crudo": ["sesion_id", "destino", "tipo_destino", "secuencia", "rtt_ms"],
    "mtr_saltos": [
        "sesion_id", "hora", "destino", "salto", "host", "perdida_pct", "enviados",
        "ultimo_ms", "media_ms", "mejor_ms", "peor_ms", "desv_ms",
    ],
    "mtu": [
        "sesion_id", "hora", "destino", "mtu_interfaz", "pmtu_tracepath",
        "mtu_ping_df", "coinciden", "error",
    ],
    "dns": [
        "sesion_id", "hora", "servidor", "dominio", "intento", "estado", "tiempo_ms",
        "respuestas", "ips_respuesta", "error",
    ],
    "web": [
        "sesion_id", "hora", "url", "categoria", "intento", "codigo_http",
        "version_http", "ip_remota", "t_dns_ms", "t_tcp_ms", "t_tls_ms", "t_espera_ms",
        "t_transferencia_ms", "t_total_ms", "bytes", "velocidad_mbps",
        "verificacion_tls", "emisor_certificado", "error", "ip_forzada",
    ],
    "iperf3": [
        "sesion_id", "hora_inicio", "hora_fin", "servidor", "puerto", "protocolo", "modo",
        "sentido", "duracion_s", "omitidos_s", "ventana_pedida", "ventana_max_sistema_kb",
        "mss_bytes", "goodput_mbps", "volumen_mb", "retransmisiones", "eficiencia_tcp_pct",
        "rtt_base_ms", "rtt_medio_transferencia_ms", "retardo_buffer_pct", "ttr",
        "cwnd_max_kb", "jitter_ms", "perdida_pct", "paquetes", "error",
    ],
    "wifi": [
        "sesion_id", "hora", "interfaz", "ssid", "bssid", "frecuencia_mhz", "canal",
        "ancho_canal_mhz", "estandar", "senal_inicio_dbm", "senal_fin_dbm",
        "senal_media_dbm", "ruido_dbm", "snr_db", "tx_bitrate_mbps", "tx_mcs",
        "tx_nss", "rx_bitrate_mbps", "rx_mcs", "tx_paquetes_sesion",
        "tx_reintentos_sesion", "tx_fallidos_sesion", "tasa_reintentos_pct", "error",
    ],
    # monitor.py en modo Wi-Fi: indicadores de iw cada 5 minutos
    "monitoreo_wifi": [
        "bloque_id", "inicio_intervalo", "muestras", "bssid", "bssids_distintos",
        "frecuencia_mhz", "rssi_mediana_dbm", "rssi_min_dbm", "rssi_max_dbm",
        "ruido_mediana_dbm", "snr_db", "mcs_moda", "ancho_canal_mhz",
        "tasa_tx_mediana_mbps", "tx_paquetes", "tx_reintentos", "reintentos_pct",
        "tx_fallidos", "ocupacion_canal_pct", "ahorro_energia", "error",
    ],
    # monitor.py (ping continuo durante cada bloque horario)
    "monitoreo_resumen": [
        "bloque_id", "inicio_intervalo", "destino", "ip", "tipo_destino", "enviadas",
        "recibidas", "perdida_pct", "rtt_min_ms", "rtt_media_ms", "rtt_mediana_ms",
        "rtt_p95_ms", "rtt_max_ms", "rtt_desv_ms", "jitter_consecutivo_ms",
        "ipdv_p95_menos_min_ms", "error",
    ],
    "monitoreo_bloques": [
        "bloque_id", "fecha", "dia_semana", "franja", "inicio", "fin", "destino", "ip",
        "tipo_destino", "enviadas", "recibidas", "perdida_pct", "rtt_min_ms",
        "rtt_media_ms", "rtt_mediana_ms", "rtt_p95_ms", "rtt_p99_ms", "rtt_p999_ms",
        "rtt_max_ms", "rtt_desv_ms", "jitter_consecutivo_ms", "ipdv_p999_menos_min_ms",
        "max_perdidas_seguidas", "cortes_3s_o_mas", "advertencias",
    ],
}

ERRORES = []  # pasos que fallaron (se guardan en sesiones.csv)


# ---------------------------------------------------------------- utilidades

def ahora():
    return datetime.now().astimezone()


def hora():
    return ahora().isoformat(timespec="seconds")


def ejecutar(cmd, timeout, crudo=None):
    """Ejecuta un comando y devuelve (código, salida, errores). No lanza excepciones."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        rc, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        out = e.stdout or ""
        if isinstance(out, bytes):
            out = out.decode(errors="replace")
        rc, err = -1, f"tiempo agotado ({timeout:.0f} s)\n"
    except FileNotFoundError:
        rc, out, err = -2, "", f"no está instalado: {cmd[0]}\n"
    if crudo is not None:
        with open(crudo, "a", encoding="utf-8") as f:
            f.write(f"### {hora()}  $ {' '.join(cmd)}\n{out}{err}\n")
    return rc, out, err


def leer(ruta):
    try:
        return Path(ruta).read_text().strip()
    except OSError:
        return None


def atar(herramienta, ip=None):
    """Argumentos para que la herramienta salga por la interfaz ATAR (modo Wi-Fi).
    Por cable (ATAR = None) no añade nada: el comando es el mismo de la v1.5."""
    if not ATAR:
        return []
    if herramienta in ("fping", "ping", "mtr"):
        return ["-I", ATAR]
    if herramienta == "curl":
        return ["--interface", f"if!{ATAR}"]
    if herramienta == "iperf3":
        return ["--bind-dev", ATAR]
    if herramienta == "dig":  # dig no se ata a una interfaz: usa la IP de origen y la regla de origen
        return ["-b", ip] if ip else []
    return []


def interfaz_wifi(pedida="wifi"):
    """'wifi' = la primera interfaz inalámbrica del equipo; si no, el nombre dado."""
    if pedida != "wifi":
        if not Path(f"/sys/class/net/{pedida}").exists():
            raise RuntimeError(f"no existe la interfaz {pedida}")
        return pedida
    for d in sorted(Path("/sys/class/net").glob("*/wireless")):
        return d.parent.name
    raise RuntimeError("no hay interfaz Wi-Fi: ¿está conectado el adaptador USB?")


def entero(texto):
    try:
        return int(texto)
    except (TypeError, ValueError):
        return None


def percentil(valores, p):
    v = sorted(valores)
    if not v:
        return None
    k = (len(v) - 1) * p / 100
    i = int(k)
    if i + 1 >= len(v):
        return v[i]
    return v[i] + (v[i + 1] - v[i]) * (k - i)


def analizar_fping(texto):
    """Salida de 'fping -q -C N' -> {destino: [rtt_ms o None si se perdió, ...]}."""
    resultados = {}
    for linea in texto.splitlines():
        m = re.match(r"^(\S+)\s+:\s+(.*)$", linea)
        if not m:
            continue
        fichas = m.group(2).split()
        if fichas and all(re.match(r"^(-|[\d.]+)$", t) for t in fichas):
            resultados[m.group(1)] = [None if t == "-" else float(t) for t in fichas]
    return resultados


def estadisticas(rtts):
    """Estadísticas de una serie de sondas en orden de envío (None = perdida)."""
    n = len(rtts)
    ok = [x for x in rtts if x is not None]
    consecutivos = [abs(b - a) for a, b in zip(rtts, rtts[1:]) if a is not None and b is not None]
    e = {"enviadas": n, "recibidas": len(ok),
         "perdida_pct": 100.0 * (n - len(ok)) / n if n else None}
    if ok:
        e.update(
            rtt_min_ms=min(ok), rtt_media_ms=statistics.fmean(ok),
            rtt_mediana_ms=statistics.median(ok), rtt_p95_ms=percentil(ok, 95),
            rtt_max_ms=max(ok), rtt_desv_ms=statistics.pstdev(ok),
            jitter_consecutivo_ms=statistics.fmean(consecutivos) if consecutivos else None,
            ipdv_p95_menos_min_ms=percentil(ok, 95) - min(ok),
        )
    return e


def ip_de(cfg, nombre):
    """IP de un destino: la fijada en [ip_fija] (DNS dividido) o la del DNS del sistema."""
    fija = cfg.get("ip_fija", {}).get(nombre)
    if fija:
        return fija
    try:
        return socket.gethostbyname(nombre)
    except OSError:
        return None


def paginas_web(cfg):
    """[(url, categoria, ip_forzada o None)]. Una página puede ser un texto (URL) o
    { url = "...", ip = "..." } para medirla por una IP concreta."""
    paginas = []
    for clave, categoria in (("institucionales", "institucional"), ("externas", "externo")):
        for e in cfg["web"].get(clave, []):
            if isinstance(e, dict):
                paginas.append((e["url"], categoria, e.get("ip")))
            else:
                paginas.append((e, categoria, cfg.get("ip_fija", {}).get(urlparse(e).hostname)))
    return paginas


def nombre_archivo(texto):
    return re.sub(r"[^\w.-]", "_", texto)


def formato(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return 1 if v else 0
    if isinstance(v, float):
        return round(v, 3)
    if isinstance(v, str):
        return " ".join(v.split())  # sin saltos de línea dentro de una celda
    return v


def pausa(cfg):
    time.sleep(float(cfg["sesion"].get("pausa_s", 2)))


def reparar_nulos(ruta):
    """Un apagado de golpe (corte de luz) puede dejar el final de un archivo lleno
    de bytes nulos: el sistema de archivos ya había anotado el tamaño nuevo pero
    no llegó a escribir los datos. Se quitan esos bytes junto con la fila que
    haya quedado a medias delante de ellos, para que las filas nuevas no queden
    pegadas a la basura. Devuelve cuántos bytes se quitaron (0 si estaba bien)."""
    ruta = Path(ruta)
    if not ruta.exists():
        return 0
    with open(ruta, "r+b") as f:
        datos = f.read()
        if b"\x00" not in datos:
            return 0
        limpio = re.sub(rb"[^\n]*\x00+", b"", datos)
        f.seek(0)
        f.write(limpio)
        f.truncate()
        f.flush()
        os.fsync(f.fileno())
    quitados = len(datos) - len(limpio)
    print(f"AVISO: {ruta.name} tenía {quitados} bytes dañados por un apagado inesperado; se quitaron.",
          flush=True)
    return quitados


class Datos:
    """Agrega filas a los CSV de la carpeta de datos."""

    @staticmethod
    def _actualizar_columnas(ruta, columnas):
        """Si una versión nueva del script añadió columnas, reescribe el CSV con ellas."""
        if not ruta.exists() or ruta.stat().st_size == 0:
            return
        with open(ruta, newline="", encoding="utf-8") as f:
            lector = csv.DictReader(f)
            if lector.fieldnames == columnas:
                return
            filas = list(lector)
        respaldo = ruta.with_suffix(".csv.bak")
        shutil.copy2(ruta, respaldo)
        with open(ruta, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=columnas, extrasaction="ignore")
            w.writeheader()
            w.writerows(filas)

    def __init__(self, carpeta, sid, crear_crudo=True):
        self.carpeta = carpeta
        self.sid = sid
        self.crudo = carpeta / "crudo" / sid
        if crear_crudo:
            self.crudo.mkdir(parents=True, exist_ok=True)

    def agregar(self, tabla, filas):
        if not filas:
            return
        ruta = self.carpeta / f"{tabla}.csv"
        reparar_nulos(ruta)
        self._actualizar_columnas(ruta, COLUMNAS[tabla])
        nuevo = not ruta.exists() or ruta.stat().st_size == 0
        with open(ruta, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNAS[tabla], extrasaction="ignore")
            if nuevo:
                w.writeheader()
            for fila in filas:
                w.writerow({k: formato(v) for k, v in {"sesion_id": self.sid, **fila}.items()})
            f.flush()
            os.fsync(f.fileno())  # a disco ya: un corte de luz no deja el final del CSV en blanco


# ---------------------------------------------------------------- 1. contexto

def contadores(iface):
    base = f"/sys/class/net/{iface}/statistics/"
    claves = ("rx_bytes", "tx_bytes", "rx_errors", "tx_errors", "rx_dropped", "tx_dropped")
    return {k: entero(leer(base + k)) or 0 for k in claves}


def ruta_wifi(iface, origen=None):
    """Ruta hacia Internet por la interfaz Wi-Fi (ip route get ... oif): (gateway, dev).
    Con 'origen', la que toma un paquete con esa IP de origen (sirve para dig -b)."""
    cmd = ["ip", "-j", "route", "get", "1.1.1.1"] + (["from", origen] if origen else ["oif", iface])
    _, out, _ = ejecutar(cmd, 5)
    try:
        r = json.loads(out)[0]
    except (ValueError, IndexError):
        return None, None
    return r.get("gateway"), r.get("dev")


def dns_wifi(iface):
    """DNS que ofrece la red Wi-Fi. wifi_fijo.sh configura la conexión para que el
    sistema no los use (ignore-auto-dns), así que se leen de la concesión DHCP."""
    _, out, _ = ejecutar(["nmcli", "-t", "-f", "DHCP4", "device", "show", iface], 5)
    m = re.search(r"domain_name_servers\s*=\s*([0-9. ]+)", out)
    if m:
        return m.group(1).split()
    _, out, _ = ejecutar(["resolvectl", "dns", iface], 5)
    return [t for t in out.split(":", 1)[-1].split() if re.match(r"^[0-9a-fA-F.:]+$", t)]


def contexto(cfg):
    ctx = {}
    if ATAR:  # modo Wi-Fi: la ruta por defecto es la del cable; se usa la de la interfaz
        iface = ATAR
        ctx["interfaz"] = iface
        ctx["gateway"], dev = ruta_wifi(iface)
        if dev != iface:
            ctx["gateway"] = None
    else:
        _, out, _ = ejecutar(["ip", "-j", "route", "show", "default"], 5)
        try:
            rutas = json.loads(out)
        except ValueError:
            rutas = []
        pedida = cfg["sesion"].get("interfaz", "auto")
        if pedida != "auto":
            rutas = [r for r in rutas if r.get("dev") == pedida] or [{"dev": pedida}]
        if not rutas:
            raise RuntimeError("no hay ruta por defecto: ¿está conectado el cable o el WiFi?")
        iface = rutas[0].get("dev")
        ctx["interfaz"] = iface
        ctx["gateway"] = rutas[0].get("gateway")

    _, out, _ = ejecutar(["ip", "-j", "-4", "addr", "show", "dev", iface], 5)
    try:
        ctx["ip"] = json.loads(out)[0]["addr_info"][0]["local"]
    except (ValueError, IndexError, KeyError):
        ctx["ip"] = None

    if ATAR:
        ctx["dns"] = dns_wifi(iface)
        # dig no puede atarse a la interfaz: sale por Wi-Fi solo si la regla de
        # origen de wifi_fijo.sh configurar está puesta.
        ctx["origen_ok"] = bool(ctx["ip"]) and ruta_wifi(iface, ctx["ip"])[1] == iface
    else:
        _, out, _ = ejecutar(["resolvectl", "dns", iface], 5)
        ctx["dns"] = [t for t in out.split(":", 1)[-1].split() if re.match(r"^[0-9a-fA-F.:]+$", t)]

    ctx["wifi"] = Path(f"/sys/class/net/{iface}/wireless").exists()
    ctx["velocidad"] = entero(leer(f"/sys/class/net/{iface}/speed"))
    if ctx["velocidad"] is not None and ctx["velocidad"] < 0:
        ctx["velocidad"] = None
    ctx["duplex"] = leer(f"/sys/class/net/{iface}/duplex")
    ctx["mtu"] = entero(leer(f"/sys/class/net/{iface}/mtu")) or 1500
    _, out, _ = ejecutar(["timedatectl", "show", "-p", "NTPSynchronized", "--value"], 5)
    ctx["ntp"] = out.strip() == "yes"
    ctx["carga"] = os.getloadavg()[0]
    ctx["contadores"] = contadores(iface)
    return ctx


# ---------------------------------------------------------------- 2. ping

def medir_ping(destinos, cfg, d):
    n = int(cfg["ping"]["sondas"])
    periodo = int(cfg["ping"]["periodo_ms"])
    ips = {destino: ip_de(cfg, destino) for destino, _ in destinos}
    unicas = sorted({ip for ip in ips.values() if ip})
    resultados = {}
    if unicas:
        cmd = ["fping", "-q", "-C", str(n), "-p", str(periodo)] + atar("fping") + unicas
        _, out, err = ejecutar(cmd, n * periodo / 1000 + 60, d.crudo / "fping.txt")
        resultados = {k: v for k, v in analizar_fping(out + err).items() if len(v) == n}

    filas, crudas = [], []
    for destino, tipo in destinos:
        ip = ips[destino]
        rtts = resultados.get(ip) if ip else None
        fila = {"hora": hora(), "destino": destino, "tipo_destino": tipo, "enviadas": n, "ip": ip}
        if not ip:
            fila["error"] = "no se pudo resolver el nombre"
        elif rtts is None:
            fila["error"] = "fping no dio resultado"
        else:
            fila.update(estadisticas(rtts))
            for i, x in enumerate(rtts, 1):
                crudas.append({"destino": destino, "tipo_destino": tipo, "secuencia": i, "rtt_ms": x})
        filas.append(fila)
    d.agregar("ping", filas)
    d.agregar("ping_crudo", crudas)
    return filas


# ---------------------------------------------------------------- 3. mtr

def medir_mtr(cfg, d):
    ciclos = int(cfg["mtr"]["ciclos"])
    filas = []
    for destino in cfg["mtr"]["destinos"]:
        _, out, err = ejecutar(["mtr", "-n", "--json", "-c", str(ciclos)] + atar("mtr") + [destino],
                              ciclos * 3 + 60)
        (d.crudo / f"mtr_{nombre_archivo(destino)}.json").write_text(out + err)
        try:
            saltos = json.loads(out)["report"]["hubs"]
        except (ValueError, KeyError):
            ERRORES.append(f"mtr {destino}: {err.strip() or 'salida no válida'}")
            continue
        for s in saltos:
            filas.append({
                "hora": hora(), "destino": destino, "salto": s.get("count"),
                "host": s.get("host"), "perdida_pct": s.get("Loss%"), "enviados": s.get("Snt"),
                "ultimo_ms": s.get("Last"), "media_ms": s.get("Avg"), "mejor_ms": s.get("Best"),
                "peor_ms": s.get("Wrst"), "desv_ms": s.get("StDev"),
            })
        pausa(cfg)
    d.agregar("mtr_saltos", filas)
    return filas


# ---------------------------------------------------------------- 4. MTU

def medir_mtu(cfg, ctx, d):
    destino = cfg["mtu"]["destino"]
    crudo = d.crudo / "mtu.txt"
    fila = {"hora": hora(), "destino": destino, "mtu_interfaz": ctx["mtu"]}

    if ATAR:  # tracepath no permite elegir la interfaz: saldría por el cable
        fila["pmtu_tracepath"] = None
    else:
        _, out, _ = ejecutar(["tracepath", "-n", "-m", "12", destino], 60, crudo)
        m = re.search(r"Resume: pmtu (\d+)", out) or re.search(r"pmtu (\d+)", out)
        fila["pmtu_tracepath"] = int(m.group(1)) if m else None

    def pasa(carga):  # ping con "no fragmentar" de carga + 28 bytes de cabeceras
        _, o, _ = ejecutar(["ping", "-M", "do", "-s", str(carga), "-c", "2", "-i", "0.5",
                            "-W", "2", "-q"] + atar("ping") + [destino], 15, crudo)
        r = re.search(r"(\d+) received", o)
        return bool(r and int(r.group(1)) > 0)

    alto, bajo = ctx["mtu"] - 28, 548 - 28
    if pasa(alto):
        fila["mtu_ping_df"] = alto + 28
    elif not pasa(bajo):
        fila["error"] = "el destino no responde a ping con DF ni con paquetes pequeños"
    else:  # búsqueda binaria entre un tamaño que pasa y uno que no
        while alto - bajo > 1:
            medio = (alto + bajo) // 2
            if pasa(medio):
                bajo = medio
            else:
                alto = medio
        fila["mtu_ping_df"] = bajo + 28
    if fila.get("pmtu_tracepath") and fila.get("mtu_ping_df"):
        fila["coinciden"] = fila["pmtu_tracepath"] == fila["mtu_ping_df"]
    d.agregar("mtu", [fila])
    return fila


# ---------------------------------------------------------------- 5. DNS

def medir_dns(cfg, ctx, d):
    servidores = [("sistema", None)] + [(s, s) for s in ctx["dns"]]
    if ATAR:
        # El DNS "del sistema" (127.0.0.53) consulta por el cable: en modo Wi-Fi se
        # usan los DNS que ofrece la red Wi-Fi, con la IP de origen de la interfaz.
        if not ctx.get("origen_ok"):
            raise RuntimeError("las consultas DNS no saldrían por el Wi-Fi: falta la regla de "
                               "origen (ejecute wifi_fijo.sh configurar)")
        servidores = servidores[1:]
    servidores += [(s, s) for s in cfg["dns"].get("servidores_extra", []) if s not in ctx["dns"]]
    filas = []
    for intento in range(1, int(cfg["dns"]["repeticiones"]) + 1):
        for nombre, ip in servidores:
            for dominio in cfg["dns"]["dominios"]:
                cmd = ["dig"] + atar("dig", ctx["ip"]) + ([f"@{ip}"] if ip else []) + [
                    dominio, "A", "+tries=1", "+time=3", "+noall", "+comments", "+stats", "+answer"]
                rc, out, err = ejecutar(cmd, 10, d.crudo / "dns.txt")
                estado = re.search(r"status: (\w+)", out)
                tiempo = re.search(r"Query time: (\d+) msec", out)
                resp = re.search(r"ANSWER: (\d+)", out)
                fila = {
                    "hora": hora(), "servidor": nombre, "dominio": dominio, "intento": intento,
                    "estado": estado.group(1) if estado else "SIN_RESPUESTA",
                    "tiempo_ms": int(tiempo.group(1)) if tiempo else None,
                    "respuestas": int(resp.group(1)) if resp else None,
                    "ips_respuesta": " ".join(re.findall(r"\sIN\s+A{1,4}\s+(\S+)", out)) or None,
                }
                if rc != 0 or not estado:
                    fila["error"] = (err or out).strip().splitlines()[-1][:200] if (err or out).strip() else f"dig código {rc}"
                filas.append(fila)
        pausa(cfg)
    d.agregar("dns", filas)
    return filas


# ---------------------------------------------------------------- 6. web

FORMATO_CURL = "\t".join([
    "%{http_code}", "%{http_version}", "%{remote_ip}", "%{time_namelookup}",
    "%{time_connect}", "%{time_appconnect}", "%{time_pretransfer}",
    "%{time_starttransfer}", "%{time_total}", "%{size_download}",
    "%{speed_download}", "%{ssl_verify_result}",
]) + "\t%{certs}"  # %{certs}: cadena de certificados (texto de varias líneas)


def medir_web(cfg, d):
    tmax = int(cfg["web"].get("tiempo_max_s", 20))
    filas = []
    for intento in range(1, int(cfg["web"]["repeticiones"]) + 1):
        for url, categoria, ip in paginas_web(cfg):
            cmd = ["curl", "-o", "/dev/null", "-s", "-S", "--max-time", str(tmax), "-w", FORMATO_CURL]
            cmd += atar("curl")
            destino_ip = ip
            if ATAR and not ip and not re.match(r"^[0-9.]+$", urlparse(url).hostname or ""):
                # Modo Wi-Fi: curl preguntaría al DNS del sistema, que sale por el cable. Se
                # resuelve antes, igual que el cable (mismo servidor), y se conecta por Wi-Fi.
                # La resolución por Wi-Fi se mide aparte, en dns.csv. t_dns_ms queda en ~0.
                destino_ip = ip_de(cfg, urlparse(url).hostname)
            if destino_ip:  # conectar a esa IP sin preguntar al DNS (mismo nombre en TLS y HTTP)
                u = urlparse(url)
                cmd += ["--resolve", f"{u.hostname}:{u.port or (443 if u.scheme == 'https' else 80)}:{destino_ip}"]
            rc, out, err = ejecutar(cmd + [url], tmax + 10, d.crudo / "web.txt")
            fila = {"hora": hora(), "url": url, "categoria": categoria, "intento": intento,
                    "ip_forzada": ip}
            c = out.split("\t", 12)
            emisor = re.search(r"^Issuer:(.*)$", c[12], re.M) if len(c) == 13 else None
            if emisor:  # emisor del certificado del servidor: "Organización (CN)"
                org = re.search(r"\bO ?= ?([^,]+)", emisor.group(1))
                cn = re.search(r"\bCN ?= ?([^,]+)", emisor.group(1))
                fila["emisor_certificado"] = " ".join(filter(None, [
                    org.group(1).strip() if org else None,
                    f"({cn.group(1).strip()})" if cn else None])) or emisor.group(1).strip()
            if len(c) >= 12:
                ms = lambda x: float(x) * 1000.0
                dns, con, tls, pre, ttfb, total = (ms(x) for x in c[3:9])
                fila.update(
                    codigo_http=c[0], version_http=c[1], ip_remota=c[2] or None,
                    t_dns_ms=dns,
                    t_tcp_ms=con - dns if con > 0 else None,
                    t_tls_ms=tls - con if tls > 0 else None,
                    t_espera_ms=ttfb - pre if ttfb > 0 else None,
                    t_transferencia_ms=total - ttfb if ttfb > 0 else None,
                    t_total_ms=total, bytes=int(c[9]),
                    velocidad_mbps=float(c[10]) * 8 / 1e6,
                    verificacion_tls=c[11],
                )
            if rc != 0:
                fila["error"] = (err.strip().splitlines() or [f"curl código {rc}"])[0][:200]
            filas.append(fila)
            pausa(cfg)
    d.agregar("web", filas)
    return filas


# ---------------------------------------------------------------- captura

def iniciar_captura(cfg, ctx, d):
    if not ctx.get("ip"):
        ERRORES.append("captura: la interfaz no tiene IPv4")
        return None
    # Se trabaja en /tmp porque el perfil AppArmor de Ubuntu solo deja a tshark
    # leer/escribir capturas allí; al final la captura filtrada se mueve a datos/.
    archivo = Path(tempfile.mkdtemp(prefix="tfg-captura-")) / "completa.pcapng"
    kb = int(cfg["captura"].get("tamano_max_mb", 50)) * 1000
    # -p: sin modo promiscuo; filtro: solo paquetes de/para la IP de este equipo
    cmd = ["dumpcap", "-q", "-p", "-i", ctx["interfaz"], "-f", f"host {ctx['ip']}",
           "-w", str(archivo), "-a", "duration:900", "-a", f"filesize:{kb}"]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    time.sleep(2)
    if proc.poll() is not None:
        ERRORES.append(f"captura: {proc.stderr.read().strip()[:200]}")
        return None
    return proc, archivo


def ips_de_dominios(completa, dominios):
    """IPs que el DNS devolvió (dentro de la captura) para los dominios de prueba."""
    if not dominios:
        return set()
    lista = ", ".join(f'"{x}"' for x in sorted(dominios))
    _, out, _ = ejecutar(["tshark", "-r", str(completa), "-Y",
                          f"dns.flags.response == 1 && dns.qry.name in {{{lista}}}",
                          "-T", "fields", "-e", "dns.a", "-e", "dns.aaaa"], 120)
    return set(re.findall(r"[0-9a-fA-F:.]*[.:][0-9a-fA-F:.]+", out))


def detener_captura(captura, web, cfg, d):
    """Detiene dumpcap y deja solo los paquetes de las pruebas (DNS + servidores web)."""
    proc, completa = captura
    proc.send_signal(signal.SIGINT)
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
    if not completa.exists():
        ERRORES.append("captura: no se generó el archivo")
        shutil.rmtree(completa.parent, ignore_errors=True)
        return None
    filtrada = completa.parent / "filtrada.pcapng"
    final = d.carpeta / "capturas" / f"{d.sid}.pcapng"
    final.parent.mkdir(exist_ok=True)
    # curl no informa la IP cuando falla (p. ej. certificado TLS rechazado), así que
    # también se toman las IPs que el DNS devolvió para los dominios de prueba.
    paginas = paginas_web(cfg)
    hosts = {urlparse(u).hostname for u, _, _ in paginas if urlparse(u).hostname}
    literales = {h for h in hosts if re.match(r"^[0-9.]+$|:", h)}
    literales |= {ip for _, _, ip in paginas if ip}
    dominios = (hosts - literales) | set(cfg["dns"].get("dominios", []))
    ips = {f["ip_remota"] for f in web if f.get("ip_remota")} | literales
    ips = sorted(ips | ips_de_dominios(completa, dominios))
    v4 = [i for i in ips if ":" not in i]
    v6 = [i for i in ips if ":" in i]
    filtro = ("dns or (icmp and icmp.type != 0 and icmp.type != 8)"
              " or (icmpv6 and icmpv6.type != 128 and icmpv6.type != 129)")
    if v4:
        filtro += " or ip.addr in {" + ", ".join(v4) + "}"
    if v6:
        filtro += " or ipv6.addr in {" + ", ".join(v6) + "}"
    rc, _, err = ejecutar(["tshark", "-r", str(completa), "-Y", filtro, "-w", str(filtrada)], 300)
    if rc == 0 and filtrada.exists():
        shutil.move(filtrada, final)
    else:
        ERRORES.append(f"captura: no se pudo filtrar ({err.strip()[:150]}); se guarda completa")
        shutil.move(completa, final)
    shutil.rmtree(completa.parent, ignore_errors=True)
    return final


# ---------------------------------------------------------------- 7. iperf3

def leer_json_iperf(ruta):
    try:
        texto = Path(ruta).read_text()
    except OSError:
        return {"error": "sin salida"}
    try:
        return json.loads(texto)
    except ValueError:
        return {"error": " ".join(texto.split())[:200] or "sin salida"}


def lanzar_iperf3(base, servidor, puertos, lados, duracion, d, etiqueta, medir_rtt):
    """
    Lanza 1 o 2 clientes iperf3 a la vez (lados = [(nombre, argumentos), ...]),
    cada uno en un puerto distinto del servidor. Si un puerto está ocupado por
    otro usuario, detiene todo y reintenta con otros puertos (los servidores
    públicos atienden una prueba por puerto). Mientras dura la transferencia
    mide el RTT con fping (1 sonda/s): RFC 6349, Buffer Delay.
    Si una prueba termina con error sin haber transferido nada (el servidor
    acepta la conexión de control y luego la corta, p. ej. "unable to receive
    control message"), se repite una vez en otro puerto, tanto si falla en los
    primeros 3 s como después: no consumió ancho de banda.
    Devuelve ({nombre: (puerto, json, hora_inicio, hora_fin)}, [rtt durante]).
    """
    ocupados = set()
    repetida_sin_datos = False
    for intento in range(8):
        libres = [p for p in puertos if p not in ocupados]
        if len(libres) < len(lados):
            if intento >= 5:
                break
            time.sleep(30)  # todos ocupados: esperar y volver a probar
            ocupados.clear()
            libres = list(puertos)
        procs = {}
        inicio = hora()
        for (nombre, extra), puerto in zip(lados, libres):
            salida = d.crudo / f"iperf3_{etiqueta}_{nombre}.json"
            f = open(salida, "w")
            p = subprocess.Popen(base + ["-p", str(puerto)] + extra, stdout=f, stderr=subprocess.STDOUT)
            procs[nombre] = (puerto, salida, p, f)
        time.sleep(3)  # un puerto ocupado responde con error en menos de 3 s
        if any(p.poll() is not None for _, _, p, _ in procs.values()):
            for _, _, p, f in procs.values():
                if p.poll() is None:
                    p.terminate()
                p.wait()
                f.close()
            res = {n: leer_json_iperf(s) for n, (_, s, _, _) in procs.items()}
            hubo_ocupado = False
            for n, (puerto, _, _, _) in procs.items():
                if "busy" in (res[n].get("error") or ""):
                    ocupados.add(puerto)
                    hubo_ocupado = True
            if hubo_ocupado:
                time.sleep(3)
                continue
            sin_datos = [n for n in res if res[n].get("error") and not res[n].get("intervals")]
            if sin_datos and not repetida_sin_datos:
                repetida_sin_datos = True
                for n in sin_datos:
                    ocupados.add(procs[n][0])
                print(f"    {etiqueta}: el servidor cortó al empezar, sin transferir datos; "
                      f"se repite en otro puerto", flush=True)
                time.sleep(3)
                continue
            return {n: (procs[n][0], res[n], inicio, hora()) for n in procs}, []
        rtts = []
        if medir_rtt:
            sondas = max(1, int(duracion) - 4)
            _, out, err = ejecutar(["fping", "-q", "-C", str(sondas), "-p", "1000"] + atar("fping") + [servidor],
                                   sondas + 30, d.crudo / f"iperf3_{etiqueta}_rtt.txt")
            rtts = next(iter(analizar_fping(out + err).values()), [])
        for _, _, p, f in procs.values():
            try:
                p.wait(timeout=duracion + 60)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
            f.close()
        fin = hora()
        res = {n: leer_json_iperf(s) for n, (_, s, _, _) in procs.items()}
        sin_datos = [n for n in res if res[n].get("error") and not res[n].get("intervals")]
        if sin_datos and not repetida_sin_datos:
            repetida_sin_datos = True
            for n in sin_datos:
                ocupados.add(procs[n][0])
            print(f"    {etiqueta}: el servidor cortó sin transferir datos; se repite en otro puerto", flush=True)
            time.sleep(3)
            continue
        return {n: (procs[n][0], res[n], inicio, fin) for n in procs}, rtts
    ahora_txt = hora()
    return {n: (None, {"error": "servidor ocupado en todos los puertos"}, ahora_txt, ahora_txt)
            for n, _ in lados}, []


def medir_iperf(cfg, ctx, d):
    c = cfg["iperf3"]
    pausa_iperf = float(c.get("pausa_s", 10))
    filas = []
    rmem = (leer("/proc/sys/net/ipv4/tcp_rmem") or "0 0 0").split()[-1]
    wmem = (leer("/proc/sys/net/ipv4/tcp_wmem") or "0 0 0").split()[-1]
    ref = float(c.get("ancho_banda_referencia_mbps", 0) or 0)
    limite = ["-b", c["tasa_maxima"]] if c.get("tasa_maxima") else []

    # ---- TCP: goodput según RFC 6349
    srv = c["servidor_tcp"]
    puertos = c.get("puertos_tcp", [5201])
    dur, omit = int(c.get("duracion_s", 30)), int(c.get("omitir_s", 2))
    base = ["iperf3", "-c", srv, "--json", "--connect-timeout", "5000"] + atar("iperf3")
    extra = ["-t", str(dur), "-O", str(omit)] + limite
    if c.get("ventana"):
        extra += ["-w", c["ventana"]]

    # RTT base (RFC 6349 3.2.1): el mínimo de una serie de sondas sin carga
    _, out, err = ejecutar(["fping", "-q", "-C", "10", "-p", "500"] + atar("fping") + [srv], 30,
                           d.crudo / "iperf3_rtt_base.txt")
    sin_carga = [x for x in next(iter(analizar_fping(out + err).values()), []) if x is not None]
    rtt_base = min(sin_carga) if sin_carga else None

    for prueba in c.get("pruebas_tcp", ["bajada", "subida", "simultanea"]):
        if prueba == "simultanea":  # RFC 6349 3.3: ambos sentidos a la vez
            lados = [("subida", extra), ("bajada", extra + ["-R"])]
        else:
            lados = [(prueba, extra + (["-R"] if prueba == "bajada" else []))]
        res, rtts = lanzar_iperf3(base, srv, puertos, lados, dur + omit, d, f"tcp_{prueba}", True)
        con_carga = [x for x in rtts if x is not None]
        rtt_trans = statistics.fmean(con_carga) if con_carga else None
        for nombre, (puerto, j, ini, fin) in res.items():
            fila = {
                "hora_inicio": ini, "hora_fin": fin, "servidor": srv, "puerto": puerto,
                "protocolo": "TCP", "modo": "simultanea" if prueba == "simultanea" else "individual",
                "sentido": nombre, "duracion_s": dur, "omitidos_s": omit,
                "ventana_pedida": c.get("ventana") or None,
                "ventana_max_sistema_kb": int(rmem if nombre == "bajada" else wmem) / 1024,
                "rtt_base_ms": rtt_base, "rtt_medio_transferencia_ms": rtt_trans,
            }
            if j.get("error"):
                fila["error"] = j["error"]
            else:
                e = j.get("end", {})
                enviado, recibido = e.get("sum_sent", {}), e.get("sum_received", {})
                emisor = (e.get("streams") or [{}])[0].get("sender", {})
                mss = j.get("start", {}).get("tcp_mss_default") or 1448
                datos = enviado.get("bytes") or 0
                retr = enviado.get("retransmits")
                goodput = recibido.get("bits_per_second", 0) / 1e6
                fila.update(
                    mss_bytes=mss, goodput_mbps=goodput, volumen_mb=datos / 1e6,
                    retransmisiones=retr,
                    cwnd_max_kb=emisor["max_snd_cwnd"] / 1000 if emisor.get("max_snd_cwnd") else None,
                )
                if retr is not None and datos:  # RFC 6349 4.2: % de bytes no retransmitidos
                    fila["eficiencia_tcp_pct"] = 100.0 * datos / (datos + retr * mss)
                if rtt_base and rtt_trans:  # RFC 6349 4.3
                    fila["retardo_buffer_pct"] = 100.0 * (rtt_trans - rtt_base) / rtt_base
                if ref > 0 and goodput > 0:  # RFC 6349 4.1: tiempo real / tiempo ideal
                    ideal = ref * (ctx["mtu"] - 40) / (ctx["mtu"] + 38)
                    fila["ttr"] = ideal / goodput
            filas.append(fila)
        d.agregar("iperf3", filas[-len(res):])
        time.sleep(pausa_iperf)

    # ---- UDP: jitter y pérdida (ITU-T Y.1540)
    srv_u = c.get("servidor_udp")
    if srv_u:
        du = int(c.get("udp_duracion_s", 10))
        base_u = ["iperf3", "-c", srv_u, "--json", "--connect-timeout", "5000"] + atar("iperf3")
        for sentido in c.get("sentidos_udp", ["bajada", "subida"]):
            extra_u = ["-u", "-b", c.get("udp_ancho_banda", "5M"), "-t", str(du)]
            if sentido == "bajada":
                extra_u.append("-R")
            res, _ = lanzar_iperf3(base_u, srv_u, c.get("puertos_udp", [5201]), [(sentido, extra_u)],
                                   du, d, "udp", False)
            for nombre, (puerto, j, ini, fin) in res.items():
                fila = {"hora_inicio": ini, "hora_fin": fin, "servidor": srv_u, "puerto": puerto,
                        "protocolo": "UDP", "modo": "individual", "sentido": nombre,
                        "duracion_s": du, "omitidos_s": 0}
                if j.get("error"):
                    fila["error"] = j["error"]
                else:
                    e = j.get("end", {})
                    r = e.get("sum_received") or e.get("sum", {})
                    fila.update(goodput_mbps=r.get("bits_per_second", 0) / 1e6,
                                volumen_mb=(r.get("bytes") or 0) / 1e6, jitter_ms=r.get("jitter_ms"),
                                perdida_pct=r.get("lost_percent"), paquetes=r.get("packets"))
                filas.append(fila)
                d.agregar("iperf3", [fila])
            time.sleep(pausa_iperf)
    return filas


# ---------------------------------------------------------------- 8. WiFi

def wifi_estado(iface, crudo):
    e = {}
    _, out, _ = ejecutar(["iw", "dev", iface, "link"], 5, crudo)
    for clave, patron, tipo in [
        ("bssid", r"Connected to ([0-9a-fA-F:]{17})", str), ("ssid", r"SSID: (.*)", str),
        ("frecuencia_mhz", r"freq: ([\d.]+)", float), ("senal_dbm", r"signal: (-?\d+) dBm", int),
        ("tx", r"tx bitrate: (.*)", str), ("rx", r"rx bitrate: (.*)", str),
    ]:
        m = re.search(patron, out)
        e[clave] = tipo(m.group(1).strip()) if m else None
    _, out, _ = ejecutar(["iw", "dev", iface, "info"], 5, crudo)
    m = re.search(r"channel (\d+) \([\d.]+ MHz\), width: (\d+) MHz", out)
    e["canal"], e["ancho"] = (int(m.group(1)), int(m.group(2))) if m else (None, None)
    _, out, _ = ejecutar(["iw", "dev", iface, "station", "dump"], 5, crudo)
    for clave, patron in [("tx_paquetes", r"tx packets:\s+(\d+)"), ("tx_reintentos", r"tx retries:\s+(\d+)"),
                          ("tx_fallidos", r"tx failed:\s+(\d+)"), ("senal_media", r"signal avg:\s+(-?\d+)")]:
        m = re.search(patron, out)
        e[clave] = int(m.group(1)) if m else None
    _, out, _ = ejecutar(["iw", "dev", iface, "survey", "dump"], 5, crudo)
    e["ruido"] = None
    for bloque in out.split("Survey data from"):
        if "[in use]" in bloque:
            m = re.search(r"noise:\s+(-?\d+) dBm", bloque)
            e["ruido"] = int(m.group(1)) if m else None
    return e


def tasa_bits(texto):
    """'433.3 MBit/s VHT-MCS 9 80MHz short GI VHT-NSS 1' -> (433.3, 9, 1, 'VHT')"""
    if not texto:
        return None, None, None, None
    v = re.search(r"([\d.]+) MBit/s", texto)
    mcs = re.search(r"(?:(HE|VHT|EHT)-)?MCS (\d+)", texto)
    nss = re.search(r"NSS (\d+)", texto)
    return (float(v.group(1)) if v else None, int(mcs.group(2)) if mcs else None,
            int(nss.group(1)) if nss else None, (mcs.group(1) or "HT") if mcs else None)


def fila_wifi(iface, ini, fin):
    tx_v, tx_mcs, tx_nss, fam = tasa_bits(ini.get("tx"))
    rx_v, rx_mcs, _, _ = tasa_bits(ini.get("rx"))
    estandar = {"HT": "802.11n", "VHT": "802.11ac", "HE": "802.11ax", "EHT": "802.11be"}.get(fam, "802.11a/b/g" if tx_v else None)

    def delta(k):
        a, b = ini.get(k), fin.get(k)
        return b - a if a is not None and b is not None else None

    paq, rein = delta("tx_paquetes"), delta("tx_reintentos")
    return {
        "hora": hora(), "interfaz": iface, "ssid": ini.get("ssid"), "bssid": ini.get("bssid"),
        "frecuencia_mhz": ini.get("frecuencia_mhz"), "canal": ini.get("canal"),
        "ancho_canal_mhz": ini.get("ancho"), "estandar": estandar,
        "senal_inicio_dbm": ini.get("senal_dbm"), "senal_fin_dbm": fin.get("senal_dbm"),
        "senal_media_dbm": fin.get("senal_media"), "ruido_dbm": ini.get("ruido"),
        "snr_db": ini["senal_dbm"] - ini["ruido"] if ini.get("senal_dbm") is not None and ini.get("ruido") is not None else None,
        "tx_bitrate_mbps": tx_v, "tx_mcs": tx_mcs, "tx_nss": tx_nss, "rx_bitrate_mbps": rx_v,
        "rx_mcs": rx_mcs, "tx_paquetes_sesion": paq, "tx_reintentos_sesion": rein,
        "tx_fallidos_sesion": delta("tx_fallidos"),
        "tasa_reintentos_pct": 100.0 * rein / paq if paq and rein is not None else None,
        "error": None if ini.get("bssid") else "la interfaz WiFi no está asociada a un punto de acceso",
    }


# ---------------------------------------------------------------- principal

def esperar_sesion_cable(max_s=600):
    """Modo Wi-Fi: si hay una sesión por cable en curso (bloqueo de datos/), espera a
    que termine, hasta 10 min, para que su iperf3 y el del Wi-Fi no se solapen.
    Solo prueba el bloqueo y lo suelta en el acto: nunca lo retiene."""
    ruta = BASE / "datos" / ".bloqueo"
    if not ruta.exists():
        return True
    limite = time.monotonic() + max_s
    while True:
        with open(ruta, "a") as f:  # "a": no vaciar el archivo de la otra sesión
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(f, fcntl.LOCK_UN)
                return True
            except BlockingIOError:
                pass
        if time.monotonic() > limite:
            return False
        print("    hay una sesión por cable en curso; se espera a que termine", flush=True)
        time.sleep(15)


def franja_de(cfg, momento):
    for f in cfg["sesion"].get("franjas", []):
        if f["desde"] <= momento.hour < f["hasta"]:
            return f["nombre"]
    return "fuera_de_franja"


def paso(numero, titulo, funcion, *args):
    print(f"[{numero}] {titulo}...", flush=True)
    try:
        return funcion(*args)
    except Exception as e:  # un paso que falla no detiene la sesión
        ERRORES.append(f"{titulo}: {e}")
        print(f"    ERROR: {e}", flush=True)
        return None


def resumen(sid, carpeta, ping, dns, web, mtu, iperf):
    print(f"\n===== Resumen de la sesión {sid} =====")
    if ping:
        print("Ping (ms)                               media    p95 jitter  pérdida")
        for f in ping:
            if f.get("rtt_media_ms") is not None:
                print(f"  {f['destino'][:27]:<27} {f['tipo_destino']:<8} {f['rtt_media_ms']:6.1f} {f['rtt_p95_ms']:6.1f} "
                      f"{f['jitter_consecutivo_ms'] or 0:6.1f}   {f['perdida_pct']:5.1f} %")
            else:
                print(f"  {f['destino'][:27]:<27} {f['tipo_destino']:<8} sin respuesta ({f.get('error') or '100 % pérdida'})")
    if dns:
        print("DNS: mediana de tiempo por servidor (ms)")
        por = {}
        for f in dns:
            por.setdefault(f["servidor"], []).append(f)
        for s, fs in por.items():
            t = [f["tiempo_ms"] for f in fs if f["tiempo_ms"] is not None]
            fallos = sum(1 for f in fs if f["estado"] != "NOERROR")
            print(f"  {s:<16} {statistics.median(t) if t else float('nan'):6.1f}   fallos: {fallos}/{len(fs)}")
    if web:
        print("Web: mediana por página (ms)   DNS    TCP    TLS  espera  total")
        por = {}
        for f in web:
            u = f["url"] if not f.get("ip_forzada") else f"{f['ip_forzada']} {urlparse(f['url']).hostname}"
            por.setdefault(u, []).append(f)
        for u, fs in por.items():
            def med(k):
                v = [f[k] for f in fs if f.get(k) is not None]
                return statistics.median(v) if v else float("nan")
            error = next((f["error"] for f in fs if f.get("error")), "")
            print(f"  {u[:30]:<30} {med('t_dns_ms'):6.0f} {med('t_tcp_ms'):6.0f} {med('t_tls_ms'):6.0f} "
                  f"{med('t_espera_ms'):6.0f} {med('t_total_ms'):6.0f}  {('ERROR: ' + error[:45]) if error else ''}")
    if mtu:
        print(f"MTU de la ruta: tracepath={mtu.get('pmtu_tracepath')}  ping DF={mtu.get('mtu_ping_df')}")
    if iperf:
        print("iperf3:")
        for f in iperf:
            nombre = f"  {f['protocolo']} {f['modo']:<10} {f['sentido']:<7}"
            if f.get("error"):
                print(f"{nombre} ERROR: {f['error'][:80]}")
            elif f["protocolo"] == "TCP":
                partes = [f"{f['goodput_mbps']:.1f} Mbit/s", f"{f['volumen_mb']:.0f} MB",
                          f"retransmisiones {f.get('retransmisiones')}"]
                if f.get("eficiencia_tcp_pct") is not None:
                    partes.append(f"eficiencia {f['eficiencia_tcp_pct']:.2f} %")
                if f.get("retardo_buffer_pct") is not None:
                    partes.append(f"buffer delay {f['retardo_buffer_pct']:.0f} %")
                print(nombre, ", ".join(partes))
            else:
                print(f"{nombre} {f['goodput_mbps']:.1f} Mbit/s, jitter {f.get('jitter_ms') or 0:.2f} ms, "
                      f"pérdida {f.get('perdida_pct') or 0:.2f} %")
    if ERRORES:
        print("Pasos con error:")
        for e in ERRORES:
            print(f"  - {e}")
    print(f"Datos guardados en: {carpeta}")


def main():
    ap = argparse.ArgumentParser(description="Una sesión de medición (TFG Tema 1).")
    ap.add_argument("--punto", help="nombre del punto de medición (si no, el de la configuración)")
    ap.add_argument("--nota", default="", help="observación libre que se guarda con la sesión")
    ap.add_argument("--sin-captura", action="store_true", help="no capturar paquetes")
    ap.add_argument("--con-iperf3", action="store_true", help="hacer iperf3 aunque no sea una hora programada")
    ap.add_argument("--sin-iperf3", action="store_true", help="no hacer iperf3 en esta sesión")
    ap.add_argument("--interfaz", metavar="IF",
                    help="modo Wi-Fi: atar todas las pruebas a esta interfaz ('wifi' = la inalámbrica); "
                         "los datos van a datos_wifi/")
    ap.add_argument("--config", default=str(BASE / "configuracion.toml"))
    ap.add_argument("--datos", help="carpeta de datos (por defecto datos/, o datos_wifi/ con --interfaz)")
    args = ap.parse_args()

    global ATAR
    if args.interfaz:
        try:
            ATAR = interfaz_wifi(args.interfaz)
        except RuntimeError as e:
            print(f"ERROR: {e}")
            return 1
    with open(args.config, "rb") as f:
        cfg = tomllib.load(f)
    carpeta = Path(args.datos or (BASE / ("datos_wifi" if ATAR else "datos")))
    carpeta.mkdir(parents=True, exist_ok=True)
    bloqueo = open(carpeta / ".bloqueo", "w")
    try:
        fcntl.flock(bloqueo, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("Ya hay una sesión de medición en curso. Espera a que termine.")
        return 1

    inicio = ahora()
    sid = inicio.strftime("%Y%m%d-%H%M%S")
    d = Datos(carpeta, sid)
    punto = args.punto or (cfg.get("wifi", {}).get("punto", "Oficina-wifi") if ATAR
                           else cfg["sesion"].get("punto", "sin_nombre"))
    print(f"Sesión {sid} | punto: {punto} | franja: {franja_de(cfg, inicio)}", flush=True)

    ctx, ping, dns, web, mtu, iperf, captura, archivo_captura = {}, None, None, None, None, None, None, None
    trafico_iperf_mb = 0.0
    wifi_ini = None
    try:
        ctx = paso(1, "Contexto de red", contexto, cfg) or {}
        if not ctx:
            return 1
        if ctx["wifi"]:
            wifi_ini = wifi_estado(ctx["interfaz"], d.crudo / "wifi.txt")

        destinos = []
        if ctx.get("gateway"):
            destinos.append((ctx["gateway"], "gateway"))
        destinos += [(s, "dns_red") for s in ctx["dns"]]
        destinos += [(s, "interno") for s in cfg["ping"].get("internos", [])]
        destinos += [(s, "externo") for s in cfg["ping"].get("externos", [])]
        vistos, unicos = set(), []
        for x, t in destinos:
            if x not in vistos:
                vistos.add(x)
                unicos.append((x, t))
        ping = paso(2, f"Ping a {len(unicos)} destinos ({cfg['ping']['sondas']} sondas c/u)", medir_ping, unicos, cfg, d)
        pausa(cfg)
        paso(3, "Trazado de ruta (mtr)", medir_mtr, cfg, d)
        mtu = paso(4, "MTU de la ruta", medir_mtu, cfg, ctx, d)
        pausa(cfg)

        if cfg["captura"].get("activada", True) and not args.sin_captura:
            captura = paso(5, "Iniciando captura del tráfico propio", iniciar_captura, cfg, ctx, d)
        dns = paso(5, "Resolución DNS", medir_dns, cfg, ctx, d)
        web = paso(6, "Tiempos por fase de páginas web", medir_web, cfg, d)
        if captura:
            archivo_captura = paso(6, "Guardando captura", detener_captura, captura, web or [], cfg, d)
            captura = None

        c3 = cfg.get("iperf3", {})
        horas = c3.get("horas", [])
        if not c3.get("activado") or not c3.get("servidor_tcp"):
            print("[7] iperf3: desactivado en la configuración (se omite)")
        elif args.sin_iperf3:
            print("[7] iperf3: omitido por --sin-iperf3")
        elif ATAR and (args.con_iperf3 or inicio.hour in horas) and not esperar_sesion_cable():
            ERRORES.append("iperf3: omitido, la sesión por cable seguía en curso después de 10 min")
            print("[7] iperf3: omitido, la sesión por cable sigue en curso")
        elif args.con_iperf3 or inicio.hour in horas:
            c_ini = contadores(ctx["interfaz"])
            try:
                iperf = paso(7, f"iperf3 contra {c3['servidor_tcp']} (TCP) y {c3.get('servidor_udp')} (UDP)",
                             medir_iperf, cfg, ctx, d)
            finally:
                c_fin = contadores(ctx["interfaz"])
                trafico_iperf_mb = sum(c_fin[k] - c_ini[k] for k in ("rx_bytes", "tx_bytes")) / 1e6
        else:
            print(f"[7] iperf3: no corresponde a esta hora (horas programadas: {horas})")

        if ctx["wifi"] and wifi_ini is not None:
            wifi_fin = wifi_estado(ctx["interfaz"], d.crudo / "wifi.txt")
            d.agregar("wifi", [fila_wifi(ctx["interfaz"], wifi_ini, wifi_fin)])
    except KeyboardInterrupt:
        ERRORES.append("sesión interrumpida por el usuario (Ctrl+C)")
    finally:
        if captura:
            captura[0].kill()
            shutil.rmtree(captura[1].parent, ignore_errors=True)
        if ctx:
            fin = ahora()
            c0, c1 = ctx["contadores"], contadores(ctx["interfaz"])
            dc = {k: c1[k] - c0[k] for k in c0}
            avisos = []
            if not ctx["ntp"]:
                avisos.append("reloj no sincronizado por NTP")
            if ctx["carga"] > (os.cpu_count() or 1):
                avisos.append("carga de CPU alta")
            if dc["rx_errors"] + dc["tx_errors"] > 0:
                avisos.append("errores en la interfaz")
            if ATAR and not ctx.get("gateway"):
                avisos.append("sin ruta por la interfaz Wi-Fi: ¿desconectada o sin configurar?")
            if ATAR and wifi_ini is not None and not wifi_ini.get("bssid"):
                avisos.append("la interfaz Wi-Fi no estaba asociada a un punto de acceso")
            gw = next((f for f in (ping or []) if f["tipo_destino"] == "gateway"), None)
            if gw and (gw.get("perdida_pct") or 0) > 0:
                avisos.append("pérdida hacia el gateway")
            # Lo que pasó por la interfaz durante el paso 7 es de iperf3 y se descuenta
            # entero. (Hasta la v1.4 se descontaba volumen_mb + 10 %, pero volumen_mb no
            # incluye los 2 s omitidos -O, que solos son ~200 MB: el aviso era falso.)
            trafico = (dc["rx_bytes"] + dc["tx_bytes"]) / 1e6 - trafico_iperf_mb
            if trafico > float(cfg["sesion"].get("umbral_trafico_fondo_mb", 10)):
                avisos.append(f"tráfico ajeno alto durante la sesión ({trafico:.1f} MB): ¿AnyDesk o descargas?")
            d.agregar("sesiones", [{
                "inicio_local": inicio.isoformat(timespec="seconds"),
                "inicio_utc": inicio.astimezone(timezone.utc).isoformat(timespec="seconds"),
                "duracion_s": round((fin - inicio).total_seconds()),
                "punto": punto, "franja": franja_de(cfg, inicio),
                "dia_semana": DIAS[inicio.weekday()], "nota": args.nota,
                "equipo": socket.gethostname(), "interfaz": ctx["interfaz"],
                "tipo_acceso": "wifi" if ctx["wifi"] else "cable", "ip": ctx["ip"],
                "gateway": ctx["gateway"], "servidores_dns": " ".join(ctx["dns"]),
                "velocidad_enlace_mbps": ctx["velocidad"], "duplex": ctx["duplex"],
                "mtu_interfaz": ctx["mtu"], "ntp_sincronizado": ctx["ntp"],
                "carga_cpu_1min": ctx["carga"],
                "rx_mb_sesion": dc["rx_bytes"] / 1e6, "tx_mb_sesion": dc["tx_bytes"] / 1e6,
                "errores_interfaz_sesion": dc["rx_errors"] + dc["tx_errors"],
                "descartes_interfaz_sesion": dc["rx_dropped"] + dc["tx_dropped"],
                "captura": str(archivo_captura.relative_to(carpeta)) if archivo_captura else None,
                "advertencias": "; ".join(avisos), "pasos_con_error": " | ".join(ERRORES),
                "version_script": VERSION,
            }])
            resumen(sid, carpeta, ping, dns, web, mtu, iperf)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
