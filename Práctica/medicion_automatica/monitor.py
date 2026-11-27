#!/usr/bin/env python3
"""
monitor.py: monitoreo continuo durante un bloque horario (TFG Tema 1).

Envía 1 sonda ICMP por segundo a cada destino (gateway, DNS de la red, SGA,
Canvas, Internet y el servidor iperf3) durante todo el bloque (5 h por defecto),
sin detenerse. Con unas 18 000 sondas por destino y bloque se puede estimar el
cuantil 10^-3 que la Recomendación ITU-T Y.1541 usa para la variación del
retardo (IPDV) y medir pérdidas del orden de 10^-3. Con las 30 sondas por
sesión de medir.py eso no es posible.

Archivos que genera en la carpeta de datos:
  monitoreo/<bloque>.csv    cada sonda: hora, destino, tipo, rtt_ms (vacío = perdida)
  monitoreo_resumen.csv     una fila por destino cada 5 minutos
  monitoreo_bloques.csv     una fila por destino al terminar el bloque

Las sondas se envían en tandas de 5 minutos (fping -C); entre una tanda y la
siguiente queda un hueco de alrededor de 1 segundo sin sondas.

Modo Wi-Fi (componente B en el mismo equipo fijo, desde la v1.6):
  python3 monitor.py --interfaz wifi
ata las sondas a la interfaz inalámbrica (fping -I) y guarda en datos_wifi/.
Además lee cada segundo los indicadores de iw (señal, tasa, reintentos,
ocupación del canal y ahorro de energía):
  iw/<bloque>.csv           una fila por segundo
  monitoreo_wifi.csv        una fila cada 5 minutos, alineada con monitoreo_resumen

Si el equipo se apaga de golpe (corte de luz), el bloque queda sin resumen:
  python3 monitor.py --resumir-crudo datos/monitoreo/<bloque>.csv
lo calcula a partir del archivo crudo (antes quita los bytes nulos que un corte
de luz puede dejar al final del archivo). Al volver a arrancar, el temporizador
tfg-monitoreo-reanudar ejecuta "monitor.py --reanudar", que continúa el
monitoreo hasta el final del bloque programado si el arranque cae dentro de él.
"""

import argparse
import csv
import fcntl
import os
import re
import signal
import socket
import statistics
import subprocess
import threading
import time
import tomllib
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import medir
from medir import (BASE, DIAS, Datos, ahora, analizar_fping, atar, contexto, estadisticas,
                   franja_de, interfaz_wifi, percentil, reparar_nulos, tasa_bits)

DETENER = False
PROCESO = None


def al_detener(signum, frame):
    """Ctrl+C o 'systemctl stop': se cierra la tanda en curso y se guarda lo medido."""
    global DETENER
    DETENER = True
    if PROCESO is not None and PROCESO.poll() is None:
        PROCESO.send_signal(signal.SIGINT)  # fping entrega las sondas hechas hasta ese momento


def resolver(destino, cfg):
    fija = cfg.get("ip_fija", {}).get(destino)  # DNS dividido: IP fijada en la configuración
    if fija:
        return fija
    try:
        return socket.gethostbyname(destino)
    except OSError:
        return None


def resumen_bloque(bloque, franja, inicio, fin, lista, periodo, avisos):
    """Una fila por destino con las estadísticas de todo el bloque (Y.1541)."""
    minutos = (fin - inicio).total_seconds() / 60
    filas = []
    print(f"\nResumen del bloque {bloque} ({minutos:.0f} min)")
    print("  destino                       sondas  pérdida   media   p99.9   IPDV(p99.9-min)  cortes>=3s")
    for x in lista:
        rtts = x["rtts"]
        ok = [r for r in rtts if r is not None]
        rachas, actual = [], 0
        for r in rtts:
            if r is None:
                actual += 1
            elif actual:
                rachas.append(actual)
                actual = 0
        if actual:
            rachas.append(actual)
        fila = {"bloque_id": bloque, "fecha": inicio.date().isoformat(), "dia_semana": DIAS[inicio.weekday()],
                "franja": franja, "inicio": inicio.isoformat(timespec="seconds"),
                "fin": fin.isoformat(timespec="seconds"), "destino": x["destino"], "ip": x["ip"],
                "tipo_destino": x["tipo"], **estadisticas(rtts),
                "max_perdidas_seguidas": max(rachas, default=0),
                "cortes_3s_o_mas": sum(1 for r in rachas if r * periodo >= 3000),
                "advertencias": "; ".join(avisos)}
        if ok:
            fila.update(rtt_p99_ms=percentil(ok, 99), rtt_p999_ms=percentil(ok, 99.9),
                        ipdv_p999_menos_min_ms=percentil(ok, 99.9) - min(ok))
            print(f"  {x['destino'][:28]:<28} {len(rtts):7d} {fila['perdida_pct']:7.3f} % {fila['rtt_media_ms']:7.1f} "
                  f"{fila['rtt_p999_ms']:7.1f} {fila['ipdv_p999_menos_min_ms']:12.1f} {fila['cortes_3s_o_mas']:10d}")
        else:
            print(f"  {x['destino'][:28]:<28} sin respuestas")
        filas.append(fila)
    return filas


def resumir_crudo(ruta, carpeta, duracion, periodo):
    """Calcula el resumen de un bloque que quedó sin cerrar (apagado inesperado)."""
    ruta = Path(ruta)
    bloque = ruta.stem
    tabla = carpeta / "monitoreo_bloques.csv"
    if tabla.exists():
        with open(tabla, newline="", encoding="utf-8") as f:
            if any(r["bloque_id"] == bloque for r in csv.DictReader(f)):
                print(f"El bloque {bloque} ya tiene resumen en {tabla.name}; no se agrega otro.")
                return 1
    nulos = reparar_nulos(ruta)
    lista, horas, malas = {}, [], 0
    with open(ruta, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            if r.get("hora") == "hora":  # encabezado repetido
                continue
            try:  # una fila dañada (p. ej. cortada por el apagado) se descarta y se cuenta
                momento = datetime.fromisoformat(r["hora"])
                rtt = float(r["rtt_ms"]) if r["rtt_ms"] else None
                if not r["destino"] or not r["tipo_destino"]:
                    raise ValueError("fila incompleta")
            except (KeyError, TypeError, ValueError):
                malas += 1
                continue
            x = lista.setdefault(r["destino"], {"destino": r["destino"], "tipo": r["tipo_destino"],
                                                "ip": None, "rtts": []})
            x["rtts"].append(rtt)
            horas.append(momento)
    if not horas:
        print(f"{ruta} no tiene sondas.")
        return 1
    resumen = carpeta / "monitoreo_resumen.csv"
    if resumen.exists():  # la IP de cada destino quedó anotada en el resumen de 5 minutos
        with open(resumen, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["bloque_id"] == bloque and r["destino"] in lista and r["ip"]:
                    lista[r["destino"]]["ip"] = r["ip"]
    inicio = min(horas)
    fin = max(horas) + timedelta(milliseconds=periodo)
    franja = bloque.split("-", 2)[2] if bloque.count("-") >= 2 else ""
    avisos = []
    minutos = (fin - inicio).total_seconds() / 60
    if minutos < duracion - 1:
        avisos.append(f"bloque incompleto: {minutos:.0f} de {duracion:.0f} min")
    avisos.append("resumen calculado después con --resumir-crudo (el monitoreo se cortó sin cerrar, "
                  "p. ej. por un apagado inesperado; se pierde la última tanda de 5 min)")
    if nulos:
        avisos.append(f"se quitaron {nulos} bytes nulos que el apagado dejó al final del archivo crudo")
    if malas:
        avisos.append(f"se descartaron {malas} filas dañadas del archivo crudo")
    filas = resumen_bloque(bloque, franja, inicio, fin, list(lista.values()), periodo, avisos)
    Datos(carpeta, bloque, crear_crudo=False).agregar("monitoreo_bloques", filas)
    print(f"Resumen agregado a {tabla}")
    return 0


def sin_resumen(carpeta):
    """Archivos crudos de monitoreo cuyo bloque no tiene filas en monitoreo_bloques.csv."""
    tabla = carpeta / "monitoreo_bloques.csv"
    hechos = set()
    if tabla.exists():
        with open(tabla, newline="", encoding="utf-8") as f:
            hechos = {r["bloque_id"] for r in csv.DictReader(f)}
    return sorted(r for r in (carpeta / "monitoreo").glob("*.csv") if r.stem not in hechos)


def ventana_para_reanudar(cfg, momento, duracion):
    """Si 'momento' cae dentro de un bloque programado (lunes a viernes, como el
    temporizador), devuelve (inicio_programado, fin_programado); si no, None."""
    if momento.weekday() >= 5:
        return None
    for h in cfg.get("monitoreo", {}).get("horas_inicio", [7, 14]):
        ini = momento.replace(hour=int(h), minute=0, second=0, microsecond=0)
        fin = ini + timedelta(minutes=duracion)
        if ini <= momento < fin - timedelta(minutes=5):  # quedan al menos 5 min
            return ini, fin
    return None


# ---------------------------------------------------------------- Wi-Fi: iw cada segundo

COLUMNAS_IW = ["hora", "bssid", "frecuencia_mhz", "senal_dbm", "senal_media_dbm", "ruido_dbm",
               "tx_tasa_mbps", "tx_mcs", "tx_nss", "ancho_mhz", "rx_tasa_mbps", "tx_paquetes",
               "tx_reintentos", "tx_fallidos", "canal_activo_ms", "canal_ocupado_ms", "ahorro_energia"]


def iw(iface, *orden):
    try:
        return subprocess.run(["iw", "dev", iface, *orden], capture_output=True, text=True, timeout=3).stdout
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return ""


def lectura_iw(iface):
    """Una lectura de los indicadores que expone el controlador (Tabla 7 del Capítulo II)."""
    m = {"hora": ahora().isoformat(timespec="milliseconds")}
    est = iw(iface, "station", "dump")
    num = lambda patron, txt=est: (int(x.group(1)) if (x := re.search(patron, txt, re.M)) else None)
    if (x := re.search(r"^Station ([0-9a-fA-F:]{17})", est, re.M)):
        m["bssid"] = x.group(1).lower()
        m["senal_dbm"] = num(r"^\s*signal:\s+(-?\d+)")
        m["senal_media_dbm"] = num(r"^\s*signal avg:\s+(-?\d+)")
        m["tx_paquetes"] = num(r"^\s*tx packets:\s+(\d+)")
        m["tx_reintentos"] = num(r"^\s*tx retries:\s+(\d+)")
        m["tx_fallidos"] = num(r"^\s*tx failed:\s+(\d+)")
        tx = (x.group(1) if (x := re.search(r"^\s*tx bitrate:\s+(.*)$", est, re.M)) else None)
        rx = (x.group(1) if (x := re.search(r"^\s*rx bitrate:\s+(.*)$", est, re.M)) else None)
        m["tx_tasa_mbps"], m["tx_mcs"], m["tx_nss"], _ = tasa_bits(tx)
        m["rx_tasa_mbps"] = tasa_bits(rx)[0]
        m["ancho_mhz"] = (int(x.group(1)) if tx and (x := re.search(r"(\d+)MHz", tx)) else None)
    for bloque in iw(iface, "survey", "dump").split("Survey data from")[1:]:
        if "[in use]" in bloque:
            m["frecuencia_mhz"] = num(r"frequency:\s+(\d+)", bloque)
            m["ruido_dbm"] = num(r"noise:\s+(-?\d+)", bloque)
            m["canal_activo_ms"] = num(r"channel active time:\s+(\d+)", bloque)
            m["canal_ocupado_ms"] = num(r"channel busy time:\s+(\d+)", bloque)
            break
    x = re.search(r"Power save:\s*(\w+)", iw(iface, "get", "power_save"))
    m["ahorro_energia"] = x.group(1) if x else None
    return m


class MuestreoIW(threading.Thread):
    """Lee iw cada segundo en segundo plano y guarda cada lectura en iw/<bloque>.csv."""

    def __init__(self, iface, ruta, periodo_s=1.0):
        super().__init__(daemon=True)
        self.iface, self.ruta, self.periodo_s = iface, ruta, periodo_s
        self.alto = threading.Event()
        self.cerrojo = threading.Lock()
        self.tanda = []

    def run(self):
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        reparar_nulos(self.ruta)
        nuevo = not self.ruta.exists() or self.ruta.stat().st_size == 0
        with open(self.ruta, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNAS_IW, extrasaction="ignore")
            if nuevo:
                w.writeheader()
            siguiente, n = time.monotonic(), 0
            while not self.alto.is_set():
                try:
                    m = lectura_iw(self.iface)
                except Exception as e:  # una lectura fallida no detiene el monitoreo
                    print(f"iw: {e!r}", flush=True)
                    m = {"hora": ahora().isoformat(timespec="milliseconds")}
                w.writerow({k: ("" if v is None else v) for k, v in m.items()})
                with self.cerrojo:
                    self.tanda.append(m)
                n += 1
                if n % 60 == 0:
                    f.flush()
                    os.fsync(f.fileno())
                siguiente += self.periodo_s
                espera = siguiente - time.monotonic()
                if espera < 0:  # iw tardó más de un periodo: no acumular retraso
                    siguiente, espera = time.monotonic(), 0
                self.alto.wait(espera)
            f.flush()
            os.fsync(f.fileno())

    def recoger(self):
        """Las lecturas desde la última llamada (una tanda de 5 min)."""
        with self.cerrojo:
            tanda, self.tanda = self.tanda, []
        return tanda


def incremento(valores):
    """Suma de los incrementos positivos de un contador (tolera que se reinicie)."""
    v = [x for x in valores if x is not None]
    return sum(b - a for a, b in zip(v, v[1:]) if b >= a) if len(v) > 1 else None


def resumen_iw(bloque, t0, muestras):
    """Una fila de monitoreo_wifi.csv: indicadores inalámbricos de una tanda de 5 min."""
    fila = {"bloque_id": bloque, "inicio_intervalo": t0.isoformat(timespec="seconds"),
            "muestras": len(muestras)}
    asociadas = [m for m in muestras if m.get("bssid")]
    if not asociadas:
        fila["error"] = "sin lecturas de iw" if not muestras else "la interfaz no estuvo asociada"
        return fila
    mediana = lambda k: statistics.median(v) if (v := [m[k] for m in asociadas if m.get(k) is not None]) else None
    moda = lambda k: Counter(v).most_common(1)[0][0] if (v := [m[k] for m in asociadas if m.get(k) is not None]) else None
    senal = [m["senal_dbm"] for m in asociadas if m.get("senal_dbm") is not None]
    paq = incremento([m.get("tx_paquetes") for m in asociadas])
    rein = incremento([m.get("tx_reintentos") for m in asociadas])
    act = [m.get("canal_activo_ms") for m in asociadas if m.get("canal_activo_ms") is not None]
    ocu = [m.get("canal_ocupado_ms") for m in asociadas if m.get("canal_ocupado_ms") is not None]
    # Algunos controladores acumulan los tiempos del canal y otros los reinician en
    # cada lectura: si casi siempre crecen se usan los incrementos; si no, la suma.
    crecen = sum(b >= a for a, b in zip(act, act[1:])) >= 0.9 * max(len(act) - 1, 1)
    activo, ocupado = (incremento(act), incremento(ocu)) if crecen else (sum(act), sum(ocu))
    rssi, ruido = mediana("senal_dbm"), mediana("ruido_dbm")
    psm = {m.get("ahorro_energia") for m in muestras}
    fila.update(
        bssid=moda("bssid"), bssids_distintos=len({m["bssid"] for m in asociadas}),
        frecuencia_mhz=moda("frecuencia_mhz"), rssi_mediana_dbm=rssi,
        rssi_min_dbm=min(senal) if senal else None, rssi_max_dbm=max(senal) if senal else None,
        ruido_mediana_dbm=ruido, snr_db=rssi - ruido if rssi is not None and ruido is not None else None,
        mcs_moda=moda("tx_mcs"), ancho_canal_mhz=moda("ancho_mhz"),
        tasa_tx_mediana_mbps=mediana("tx_tasa_mbps"), tx_paquetes=paq, tx_reintentos=rein,
        reintentos_pct=100.0 * rein / paq if paq and rein is not None else None,
        tx_fallidos=incremento([m.get("tx_fallidos") for m in asociadas]),
        ocupacion_canal_pct=100.0 * ocupado / activo if activo and ocupado is not None else None,
        ahorro_energia="on" if "on" in psm else ("off" if "off" in psm else None),
    )
    if len(asociadas) < len(muestras):
        fila["error"] = f"{len(muestras) - len(asociadas)} lecturas sin asociación"
    return fila


def main():
    global PROCESO
    ap = argparse.ArgumentParser(description="Ping continuo durante un bloque horario (TFG Tema 1).")
    ap.add_argument("--duracion-min", type=float, help="minutos de monitoreo (si no, el de la configuración)")
    ap.add_argument("--interfaz", metavar="IF",
                    help="modo Wi-Fi: atar las sondas a esta interfaz ('wifi' = la inalámbrica), "
                         "leer iw cada segundo y guardar en datos_wifi/")
    ap.add_argument("--config", default=str(BASE / "configuracion.toml"))
    ap.add_argument("--datos", help="carpeta de datos (por defecto datos/, o datos_wifi/ con --interfaz)")
    ap.add_argument("--reanudar", action="store_true",
                    help="(al arrancar el equipo) si se está dentro de un bloque programado, "
                         "monitorear hasta su final; si no, no hacer nada")
    ap.add_argument("--resumir-crudo", metavar="ARCHIVO",
                    help="calcular el resumen de un bloque cortado a partir de datos/monitoreo/<bloque>.csv")
    args = ap.parse_args()

    if args.interfaz and not args.resumir_crudo:
        try:
            medir.ATAR = interfaz_wifi(args.interfaz)
        except RuntimeError as e:
            print(f"ERROR: {e}")
            return 0 if args.reanudar else 1
    with open(args.config, "rb") as f:
        cfg = tomllib.load(f)
    mon = cfg.get("monitoreo", {})
    duracion = args.duracion_min or float(mon.get("duracion_min", 300))
    periodo = int(mon.get("periodo_ms", 1000))
    tanda_s = int(mon.get("intervalo_resumen_s", 300))

    carpeta = Path(args.datos or (BASE / ("datos_wifi" if args.interfaz else "datos")))
    if args.resumir_crudo:
        return resumir_crudo(args.resumir_crudo, carpeta, duracion, periodo)

    (carpeta / "monitoreo").mkdir(parents=True, exist_ok=True)
    bloqueo = open(carpeta / ".bloqueo_monitoreo", "w")
    try:
        fcntl.flock(bloqueo, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("Ya hay un monitoreo en curso.")
        return 0 if args.reanudar else 1

    avisos = []
    if args.reanudar:
        # Tras un apagado de golpe, los CSV que se estaban escribiendo pueden
        # tener bytes nulos al final: se limpian todos antes de seguir.
        for tabla in sorted(carpeta.glob("*.csv")):
            try:
                reparar_nulos(tabla)
            except OSError as e:
                print(f"ERROR al revisar {tabla.name}: {e!r}", flush=True)
        # Con el bloqueo tomado ningún bloque está en curso: los que no tienen
        # resumen se cortaron sin cerrar (apagado inesperado) y se resumen ahora.
        for crudo_viejo in sin_resumen(carpeta):
            print(f"Bloque sin cerrar: {crudo_viejo.name}", flush=True)
            try:  # un archivo dañado no debe impedir que el monitoreo continúe
                resumir_crudo(crudo_viejo, carpeta, duracion, periodo)
            except Exception as e:
                print(f"ERROR al resumir {crudo_viejo.name}: {e!r}. Se puede reintentar a mano con "
                      f"--resumir-crudo. El monitoreo continúa.", flush=True)
        ventana = ventana_para_reanudar(cfg, ahora(), duracion)
        if ventana is None:
            print("El equipo arrancó fuera de un bloque de monitoreo: no hay nada que reanudar.")
            return 0
        for _ in range(24):  # recién encendido: esperar hasta 2 min a que la red tenga gateway
            if contexto(cfg).get("gateway"):
                break
            time.sleep(5)
        duracion = (ventana[1] - ahora()).total_seconds() / 60
        avisos.append(f"reanudado tras un reinicio del equipo (bloque programado "
                      f"{ventana[0]:%H:%M}-{ventana[1]:%H:%M})")
    signal.signal(signal.SIGTERM, al_detener)
    signal.signal(signal.SIGINT, al_detener)

    inicio = ahora()
    fin_previsto = inicio + timedelta(minutes=duracion)
    franja = franja_de(cfg, inicio)
    bloque = f"{inicio:%Y%m%d-%H%M}-{franja}"
    d = Datos(carpeta, bloque, crear_crudo=False)

    ctx = contexto(cfg)
    destinos = []
    if ctx.get("gateway"):
        destinos.append((ctx["gateway"], "gateway"))
    destinos += [(s, "dns_red") for s in ctx["dns"]]
    destinos += [(s, "interno") for s in mon.get("internos", [])]
    destinos += [(s, "externo") for s in mon.get("externos", [])]
    vistos, lista = set(), []
    for nombre, tipo in destinos:
        if nombre not in vistos:
            vistos.add(nombre)
            lista.append({"destino": nombre, "tipo": tipo, "ip": resolver(nombre, cfg), "rtts": []})

    print(f"Monitoreo {bloque}: {len(lista)} destinos, 1 sonda cada {periodo} ms, "
          f"hasta {fin_previsto:%H:%M}" + (f", por {medir.ATAR}" if medir.ATAR else ""), flush=True)
    crudo = carpeta / "monitoreo" / f"{bloque}.csv"
    with open(crudo, "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(["hora", "destino", "tipo_destino", "rtt_ms"])
    muestreo = None
    if medir.ATAR:  # Wi-Fi: indicadores de iw cada segundo durante todo el bloque
        muestreo = MuestreoIW(medir.ATAR, carpeta / "iw" / f"{bloque}.csv")
        muestreo.start()

    while not DETENER:
        restante = (fin_previsto - ahora()).total_seconds()
        if restante < 2 * periodo / 1000:
            break
        n = int(min(tanda_s, restante) * 1000 / periodo)
        for x in lista:  # reintenta los nombres que no se pudieron resolver
            if x["ip"] is None:
                x["ip"] = resolver(x["destino"], cfg)
        ips = sorted({x["ip"] for x in lista if x["ip"]})
        t0 = ahora()
        PROCESO = subprocess.Popen(["fping", "-q", "-C", str(n), "-p", str(periodo)] + atar("fping") + ips,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        out, err = PROCESO.communicate()
        res = analizar_fping(out + err)

        resumen = []
        with open(crudo, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            for x in lista:
                fila = {"bloque_id": bloque, "inicio_intervalo": t0.isoformat(timespec="seconds"),
                        "destino": x["destino"], "ip": x["ip"], "tipo_destino": x["tipo"]}
                rtts = res.get(x["ip"]) if x["ip"] else None
                if not rtts:
                    fila["error"] = "no se pudo resolver el nombre" if not x["ip"] else "fping no dio resultado"
                    resumen.append(fila)
                    continue
                x["rtts"].extend(rtts)
                for i, rtt in enumerate(rtts):
                    momento = t0 + timedelta(milliseconds=i * periodo)
                    w.writerow([momento.isoformat(timespec="milliseconds"), x["destino"], x["tipo"],
                                "" if rtt is None else rtt])
                fila.update(estadisticas(rtts))
                resumen.append(fila)
            f.flush()
            os.fsync(f.fileno())  # a disco cada 5 min: un corte de luz pierde como mucho la tanda en curso
        d.agregar("monitoreo_resumen", resumen)
        if muestreo:
            d.agregar("monitoreo_wifi", [resumen_iw(bloque, t0, muestreo.recoger())])

    if muestreo:
        muestreo.alto.set()
        muestreo.join(timeout=10)
    fin = ahora()
    minutos = (fin - inicio).total_seconds() / 60
    if minutos < duracion - 1:
        avisos.append(f"bloque incompleto: {minutos:.0f} de {duracion:.0f} min")
    filas = resumen_bloque(bloque, franja, inicio, fin, lista, periodo, avisos)
    d.agregar("monitoreo_bloques", filas)
    print(f"Datos: {crudo}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
