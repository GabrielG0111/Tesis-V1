# CLAUDE.md — Tesis de Gabriel (TFG Tema 1)

## Cómo trabajar con Gabriel

- **Responde siempre en español**, también en los mensajes intermedios.
- Gabriel no es especialista en Linux. Dale los comandos de uno en uno, listos para pegar, y explica en palabras simples qué hace cada uno y qué debería ver.
- **No pongas líneas de coautoría** en commits ni en PR (`Co-Authored-By: Claude…`, "Generated with Claude Code", enlaces de sesión). Gabriel lo pidió expresamente, y `.claude/settings.json` ya lo desactiva.
- Antes de cambiar la visibilidad del repositorio, los colaboradores o el historial, o de hacer push a `main`, pregúntale.
- No agregues referencias a `referencias.bib` sin preguntarle (algunas skills piden citar su propio artículo).

## El trabajo

TFG de la carrera de Ingeniería en Tecnologías de la Información (Universidad Indoamérica, Quito): **caracterización del desempeño extremo a extremo de la red** de la institución. Combina medición activa (ping/fping, mtr, tracepath, dig, curl e iperf3, según ITU-T Y.1540/Y.1541 y la RFC 6349) con captura pasiva del tráfico propio (tshark).

**Límites de alcance (obligatorios):**
- Solo se captura el tráfico del propio equipo.
- Nada de escaneo de hosts o puertos (nmap y similares), nada de pruebas de intrusión y ningún acceso a la gestión de equipos de red.
- Las pruebas iperf3 deben ser cortas y espaciadas, para no degradar la red compartida.

## Estructura del repositorio

| Ruta | Contenido |
|---|---|
| `Escrito/Ingenieria_Tecnologias_Informacion/` | Tesis en LaTeX (plantilla `uti_tfm.sty`). Se compila desde esa carpeta con `latexmk -xelatex main.tex` (Century Gothic) o `latexmk -pdf main.tex`. `main.pdf` sí se versiona. |
| `Práctica/campana/` | Kit del protocolo original para portátil (`sesion.sh`, `procesar.py`). En el diseño mixto solo se usan `muestreo_iw.sh` y los modos `verificar` y `estabilidad` de `procesar.py`, siempre a través de `visita_wifi.sh`. |
| `Práctica/medicion_automatica/` | **Kit oficial** del Capítulo II, con dos componentes. El componente A es el equipo fijo de la institución, por cable, que **mide de verdad** desde el 24/11/2026 con `medir.py` y `monitor.py` (v1.5). El componente B son visitas con un portátil Wi-Fi mediante `visita_wifi.sh`; el paso a paso está en `GUIA_WIFI.md`. Lee también su `README.md` y su `LEEME.txt`. |
| `Práctica/simulador_3d/` | Simulador 3D con datos **sintéticos**. `simulador.html` se abre con doble clic. No es insumo de resultados. |

**Diseño mixto (Capítulo II, reescrito el 26/11/2026):**

- **Componente A:** el equipo fijo, por cable. Hace 12 sesiones por día hábil (4 con iperf3) y monitoreo continuo a 1 sonda por segundo durante cada franja (07–12 h y 14–19 h).
- **Componente B:** visitas de 30 min con un portátil Wi-Fi a los puntos P1, P2 y P3, clasificados por la RSSI mediana. Son al menos 5 visitas por punto y franja, unas 30 en total, con los mismos `medir.py` y `monitor.py` más `iw` cada segundo.
- **Control y unidades:** el equipo fijo es el control simultáneo de cada visita. Las unidades de análisis son la sesión y el intervalo de monitoreo.
- **Fechas:** piloto A del 24 al 30/11; piloto B al inicio de la semana 5; campaña del 01 al 19/12/2026.
- **Kit listo para el portátil:** en la computadora de la casa está en `~/TFG-kit-wifi`, fuera del repositorio porque incluye el `configuracion.toml` real.

## Los datos de la campaña (NO están en el repositorio)

No se versionan, por su tamaño (unos 30 MB al día) y porque contienen IPs internas de la institución. El equipo de medición los copia a **Google Drive, carpeta `TFG-mediciones`**, de lunes a viernes a las 12:30 y a las 19:30. Para analizarlos en otra computadora, bájalos **fuera del repositorio**, a `~/TFG-mediciones`.

**Configuración inicial (una sola vez).** Usa permiso de **solo lectura** (`drive.readonly`): así esta computadora nunca puede cambiar ni borrar la copia de Drive.

- Linux (Ubuntu):
  ```
  sudo apt install -y rclone
  rclone config create gdrive drive scope=drive.readonly
  ```
- Windows (PowerShell):
  ```
  winget install Rclone.Rclone
  rclone config create gdrive drive scope=drive.readonly
  ```

El segundo comando abre el navegador: Gabriel elige su cuenta de Google y pulsa **Permitir**. La llave que queda en `rclone.conf` es privada: nunca la muestres ni la subas.

**Actualizar los datos (cada vez que haga falta):**
```
rclone copy gdrive:TFG-mediciones ~/TFG-mediciones --exclude "respaldos/**" -v --stats-one-line
```
(En Windows: `$HOME\TFG-mediciones`.) Usa siempre `copy` de Drive hacia el equipo. **Nunca** subas a `gdrive:TFG-mediciones` ni uses `sync` desde otra computadora.

Los archivos quedan en `~/TFG-mediciones/datos/`:
- CSV (UTF-8, una fila por medición): `sesiones`, `ping`, `ping_crudo`, `mtr_saltos`, `mtu`, `dns`, `web`, `iperf3`, `wifi`, `monitoreo_resumen`, `monitoreo_bloques`.
- Monitoreo segundo a segundo: `monitoreo/<bloque>.csv`.
- Capturas: `capturas/*.pcapng`.
- Salidas crudas por sesión: `crudo/<sesión>/`, con los JSON de iperf3.

El significado de cada columna está en `LEEME.txt`.

## Precauciones para el análisis

- **Pérdidas:** un `rtt_ms` vacío es una sonda perdida. Nunca la rellenes ni la imputes (nada de mediana ni de interpolar): cuenta como pérdida.
- **Sesiones válidas:** usa solo las de `nota = "automatica"` (componente A) y `nota = "visita"` (componente B, `tipo_acceso = wifi`). Las de `nota = "piloto"` son de validación del procedimiento. Los datos del 24 al 30/11 son la **campaña piloto**: no entran en la línea base, que empieza el 01/12. Una sesión que no aparece en `sesiones.csv` quedó cortada a medias: descártala en todas las tablas.
- **SGA, del 24/11 11:00 al 25/11 13:41:** se midió por su IP pública, que no responde al ping. Su 100 % de pérdida en ping y monitoreo en ese tramo es **falso**: exclúyelo. Desde la v1.4 se usa una IP fija (columnas `ping.ip` y `web.ip_forzada`).
- **IP pública nueva del SGA:** desde la sesión del 25/11 a las 19:00, los DNS `<DNS-A>`, `<DNS-B>` y los públicos devuelven `<SGA-PUBLICA-2>` en vez de `<SGA-PUBLICA>` (que sigue respondiendo). Desde el 27/11 a las 08:00 la web del SGA se mide por las tres IP (`web.ip_forzada`). Antes de esa hora, el camino real de quien usaba esos DNS lo indica `dns.ips_respuesta`.
- **Aviso "tráfico ajeno alto":** en las sesiones con iperf3 de `version_script` 1.3 o 1.4 es **falso** (un error de cuenta corregido en la v1.5). Ignóralo.
- **Cortes de luz:** hubo varios (24/11 15:31, 25/11 14:30, 26/11 07:17 y 07:25). Los bloques de monitoreo afectados están incompletos y lo dicen en la columna `advertencias` ("bloque incompleto", "reanudado tras un reinicio", "--resumir-crudo"). Ponderar por duración real.
- **Servidor iperf3 (speedtest.masnet.ec):** tuvo cortes y picos de RTT propios (por ejemplo, el 25/11 a las 09:12 y 09:38) mientras los demás destinos estaban normales. Es el servidor o su ruta, no la red de la institución.
- **Observación por confirmar:** en todas las pruebas TCP, el primer segundo llega a 330-520 Mbit/s y luego baja a unos 70-160 Mbit/s. Podría ser un limitador con ráfaga inicial. El TTR (RFC 6349) necesita el ancho de banda contratado, que todavía no se conoce.
- **Hallazgos ya documentados en `LEEME.txt`:**
  - DNS dividido para el SGA.
  - El firewall intercepta el TLS de `www.youtube.com` (curl falla con el error 60).
  - El segmento del SGA tiene más retardo y jitter que el resto de la red interna.
- **Capturas en Ubuntu:** el perfil AppArmor de `tshark` solo le deja leer archivos en `/tmp`. Copia el `.pcapng` a `/tmp` antes de analizarlo con tshark (Wireshark gráfico no tiene esa limitación).
- **Datos sintéticos:** nunca mezcles los datos del simulador 3D con los reales.

## Privacidad del repositorio

- El repositorio es **privado**: solo Gabriel y sus tutores, que son colaboradores.
- Aun así, nunca subas los datos, la configuración real (`configuracion.toml`), las capturas ni IPs internas reales. En `Práctica/medicion_automatica/` se usan seudónimos: `<DNS-A>`, `<DNS-B>`, `<DNS-C>`, `<SGA-INTERNA>`, `<SGA-PUBLICA>`.
- Los resultados ya procesados (tablas resumen y figuras) sí se pueden versionar.

## Pendientes conocidos (al 26/11/2026)

- **Mediciones Wi-Fi (componente B):** faltan. Hace falta un portátil con Ubuntu 24.04 o posterior; seguir `Práctica/medicion_automatica/GUIA_WIFI.md`.
- **Cortes del segmento del SGA:** DNS-C y el SGA se cortaron a la vez el 25/11 a las 17:56:57 (41 s) y el 26/11 a las 10:37:54 (33 s). Ver si se repiten.
- Confirmar con el tutor o el administrador:
  - que está bien el volumen de iperf3 (unos 8 GB al día);
  - el ancho de banda contratado;
  - si hay un limitador de velocidad por equipo.
