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
| `Escrito/` | Tesis en LaTeX (plantilla `uti_tfm.sty`). Se compila desde esa carpeta con `latexmk -xelatex main.tex` (Century Gothic) o `latexmk -pdf main.tex`. `main.pdf` sí se versiona. |
| `Presentación/` | Presentación de la tesis (16 diapositivas). Desde el 02/12/2026 la principal es la **versión web** `web/` (HTML, CSS y GSAP, sin internet; se abre con doble clic en `web/index.html`), con el formato de la presentación de referencia del tutor. `presentacion.pdf` y `notas_del_presentador.md` se generan desde ella (`web/index.html?imprimir`). `fuente/` es el deck anterior de Claude y ya no se actualiza. Lee su `README.md` antes de cambiarla. |
| `Práctica/campana/` | Kit del protocolo original para portátil (`sesion.sh`, `procesar.py`). En el diseño mixto solo se usan `muestreo_iw.sh` y los modos `verificar` y `estabilidad` de `procesar.py`, siempre a través de `visita_wifi.sh`. |
| `Práctica/medicion_automatica/` | **Kit oficial** del Capítulo II. El componente A, por cable, **mide de verdad** desde el 24/11/2026 en el equipo fijo con `medir.py` y `monitor.py` (v1.5). El componente B, por Wi-Fi, se hace con un **portátil** en visitas a P1–P3 con `visita_wifi.sh` (`GUIA_WIFI.md`): **nunca lo ejecutes en el equipo fijo**, porque sobrescribiría `~/TFG`. `wifi_fijo.sh` y el modo `--interfaz wifi` de la v1.6 (`GUIA_WIFI_FIJO.md`, `LEEME_WIFI.txt`) son una alternativa descartada el 29/11: no se instalaron. Lee también su `README.md` y `LEEME.txt`. |
| `Práctica/analisis/` | **Programa de análisis** de la campaña (Python 3.12, pandas y scipy; diseño en `DISENO.md`, plan en `PLAN_FASE1.md`). `analizar.py` lee los datos fuera del repositorio y escribe en `Escrito/Capítulos/resultados/` las tablas, `cifras.tex` (macros `\cifra…` que usa el Capítulo III) y `perfil_horario.csv` (Figura del perfil por hora). Se corre desde esa carpeta con `.venv/bin/python analizar.py --hasta 2026-12-22T19:30-05:00` y las pruebas con `.venv/bin/python -m pytest -q`. El `.venv` no se versiona: se recrea con `~/.local/opt/uv/uv venv --python 3.12 .venv && ~/.local/opt/uv/uv pip install -p .venv -r requirements.txt`. Lee también `~/TFG-mediciones/codigos.toml` (fuera del repositorio, nunca se sube), que traduce las IP y los nombres a códigos; si aparece un destino nuevo, hay que agregarlo ahí. El programa se niega a escribir una salida con IP internas, MAC o nombres de la institución. |
| `Práctica/simulador_3d/` | Simulador 3D con datos **sintéticos**. `simulador.html` se abre con doble clic. No es insumo de resultados. |

**Diseño mixto (Capítulo II, reescrito el 26/11/2026):**

- **Componente A:** el equipo fijo, por cable. Hace 12 sesiones por día hábil y monitoreo continuo a 1 sonda por segundo durante cada franja (07–12 h y 14–19 h). Las sesiones con iperf3 fueron 4 al día (07, 10, 14 y 17 h) hasta el 01/12/2026; desde el 02/12 son **2, a las 10 y a las 17 h** (cuarta revisión, C1). Para comparar períodos, usa solo las de las 10 y las 17 h.
- **Componente B:** un **portátil** con Wi-Fi, en visitas de 30 min a tres puntos de uso común (P1, P2 y P3 por terciles de la RSSI mediana del piloto B, ver «Puntos»), con monitoreo continuo, `iw` cada segundo y una sesión con iperf3 por visita. Al menos 5 visitas por punto y franja: unas 30.
  - El portátil de Gabriel tiene Ubuntu y su tarjeta interna solo llega a 2,4 GHz, así que se mide con un **adaptador USB de doble banda** TP-Link (USB `2357:011f`, chip RTL8821AU, controlador `rtw88_8821au` del núcleo). Funciona sin instalar nada con el núcleo 7.0. El modelo exacto está por confirmar en la etiqueta (candidato: Archer T2U Plus). `visita_wifi.sh` elige la interfaz Wi-Fi conectada (o la de `IF=...`) y se niega a medir si el tráfico sale por otra interfaz.
  - **El portátil (preparado el 28/11/2026):** HP Notebook con AMD E1-6015 (2 núcleos), 3 GB de RAM y disco mecánico; Ubuntu 26.04.1 con núcleo 7.0 (sirve para el Archer T2U Plus). Su tarjeta interna es una Realtek RTL8188EE (controlador `rtl8188ee`): 802.11n, solo 2,4 GHz y un flujo (máximo 72,2 Mbit/s a 20 MHz). Informa RSSI, canal, MCS, tasa, reintentos y ahorro de energía, pero no ruido (sin SNR), ancho de canal ni ocupación. La Tabla 7 de esa tarjeta está en `~/TFG/verificar_laptop.txt` del portátil, solo como referencia. La CPU es justa: durante las visitas no debe quedar nada abierto (ni Claude Code, ni el navegador, ni AnyDesk).
  - **Tabla 7 del adaptador** (`verificar` del 30/11 a las 14:00, red «estudiantes», 802.11ac en 5 GHz, canal 36 de 40 MHz; en `~/TFG/verificar_adaptador.txt` del portátil): RSSI sí; ruido no (sin SNR); canal y ancho de canal sí; MCS y tasa nominal sí; reintentos: el contador existe pero no cuenta: quedó en 0 en la verificación y **siguió en 0 en la primera visita** (P1, 01/12), con 150 528 paquetes enviados durante el iperf3, así que el controlador `rtw88_8821au` no informa los reintentos (falta decidir con el tutor si el OE4 queda con RSSI y MCS, 10 pares en vez de 15); ocupación del canal no; ahorro de energía sí. Al conectarse, el adaptador queda con el ahorro de energía encendido: `clasificar` y `visita` lo apagan con sudo. Como no hay ruido ni ocupación, el 01/12/2026 se ajustó el OE4 (Capítulos I y II, decisión de Gabriel tras la cuarta revisión, A2): correlaciona RSSI, MCS y reintentos (15 pares con Holm), y la SNR y la ocupación quedan fuera del alcance.
  - **Puntos (piloto B del 30/11, todos en 5 GHz):** se midieron seis espacios: Biblioteca −42, Entrada Principal −44, Cafetería −50, Laboratorio Industrial −52, Pasillo de D −64 y Patio Central −64 dBm. Ninguno baja de −70 dBm (la red tiene muchos puntos de acceso y el roaming mantiene la señal alta), así que el 01/12/2026 se aplicó la **regla de terciles** del Capítulo II, con límites en −48 y −56 dBm: **P1 = Biblioteca** (canal 36), **P2 = Cafetería** (canal 64, que es DFS: el punto de acceso puede cambiar de canal si detecta un radar) y **P3 = Pasillo de D** (canal 44). Reservas: Laboratorio Industrial (P2) y Patio Central (P3). La Entrada Principal se descartó porque cambió de punto de acceso. La comparación entre puntos queda dentro de −42 a −64 dBm, y eso se declara como limitación. El resumen está en `~/TFG/clasificacion_resumen.txt` del portátil. Las visitas se lanzan con `LUGAR="Biblioteca" bash ~/TFG/visita_wifi.sh visita P1`, `LUGAR="Cafetería" … visita P2` y `LUGAR="Pasillo de D" … visita P3`, siempre con el mismo nombre de lugar.
  - **Primera visita (01/12, 11:13-11:43, P1 Biblioteca):** completa y sin cambio de punto de acceso; RSSI −42 dBm, canal 36 de 40 MHz. Goodput TCP de 21,9 Mbit/s en bajada y 31,6 en subida (por cable, unos 128 y 85). Monitoreo al gateway: RTT mediano de 26 ms, p99 de 588 ms y 0,33 % de pérdida (por cable, 0,12 ms y 0 %); antes de atribuirlo al Wi-Fi hay que descartar que lo cause el portátil (CPU E1, adaptador USB, controlador nuevo). El UDP falló porque el portátil todavía tenía el servidor de Miami: antes de las visitas siguientes, `servidor_udp` y `puertos_udp` de `~/TFG/configuracion.toml` del portátil deben ser los de Chile (ver `configuracion.ejemplo.toml`). La sesión marcó «tráfico ajeno alto» (19,4 MB); en la v1.6 ese aviso es real: revisarlo caso a caso (CV-7). Los puntos de acceso son **Fortinet** (por el OUI del BSSID). Las demás visitas empiezan el lunes 14/12.
  - **Historia:** el 27/11 se probó llevar el Wi-Fi al equipo fijo con un adaptador USB (kit v1.6, `wifi_fijo.sh`). El 29/11 se descartó, porque el adaptador disponible (LB-LINK BL-WN510BT) era solo Bluetooth y porque un punto único perdía la comparación espacial (tercera revisión, A1). Los Capítulos I a III, las Figuras 8 a 11, la presentación y la guía de predefensa volvieron al diseño con portátil.
- **Control y unidades:** el cable del equipo fijo, a la misma hora y hacia los mismos destinos, es el control de cada visita. Las unidades de análisis son la sesión y el intervalo de monitoreo (la franja en A, la visita en B).
- **Fechas:** piloto A del 24 al 30/11; piloto B (verificar el portátil y medir los espacios) hecho el 30/11, con P1–P3 por terciles desde el 01/12; campaña del 01 al 22/12/2026 (extendida el 11/12 desde el 19/12 por la interrupción del equipo fijo del 03 al 10/12; el 22/12 es el último día hábil antes de las vacaciones). La predefensa fue el jueves 03/12/2026.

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

Los archivos del cable quedan en `~/TFG-mediciones/datos/`. Los del portátil (visitas) no pasan por el respaldo automático: Gabriel los trae en la memoria USB (`visita_wifi.sh respaldar`) y, como copia de seguridad, sube a mano un `.zip` con fecha (`TFG-wifi_AAAA-MM-DD.zip`) a la carpeta de Drive `TFG-datos/TFG-wifi-laptop`. `TFG-datos` tiene además un acceso directo a `TFG-mediciones`, que sigue en la raíz de Drive: no la muevas, porque el equipo fijo sube a esa ruta. Los datos del portátil tienen las mismas tablas más `visitas/<visita>/`:
- CSV (UTF-8, una fila por medición): `sesiones`, `ping`, `ping_crudo`, `mtr_saltos`, `mtu`, `dns`, `web`, `iperf3`, `wifi`, `monitoreo_resumen`, `monitoreo_bloques`.
- Monitoreo segundo a segundo: `monitoreo/<bloque>.csv`.
- Capturas: `capturas/*.pcapng`.
- Salidas crudas por sesión: `crudo/<sesión>/`, con los JSON de iperf3.

- Solo Wi-Fi: `monitoreo_wifi.csv` (indicadores de `iw` cada 5 min) e `iw/<bloque>.csv` (una lectura por segundo).

El significado de cada columna está en `LEEME.txt` y, para el Wi-Fi, en `LEEME_WIFI.txt`.

## Precauciones para el análisis

- **Pérdidas:** un `rtt_ms` vacío es una sonda perdida. Nunca la rellenes ni la imputes (nada de mediana ni de interpolar): cuenta como pérdida.
- **Sesiones válidas:** en el componente A, las de `nota = "automatica"` en `~/TFG-mediciones/datos/`; en el B, las de `nota = "visita"` (`tipo_acceso = wifi`) en `~/TFG-wifi-laptop/datos/`, que se baja con `rclone copy gdrive:TFG-datos/TFG-wifi-laptop ~/TFG-wifi-laptop`. Las carpetas `visitas/verificacion_*` y `visitas/clasificacion_*` son del piloto B, no de la campaña. Las de `nota = "piloto"` son de validación del procedimiento. Los datos del 24 al 30/11 son la **campaña piloto**: no entran en la línea base, que empieza el 01/12. Una sesión que no aparece en `sesiones.csv` quedó cortada a medias: descártala en todas las tablas.
- **SGA, del 24/11 11:00 al 25/11 13:41:** se midió por su IP pública, que no responde al ping. Su 100 % de pérdida en ping y monitoreo en ese tramo es **falso**: exclúyelo. Desde la v1.4 se usa una IP fija (columnas `ping.ip` y `web.ip_forzada`).
- **IP pública nueva del SGA:** desde la sesión del 25/11 a las 19:00, los DNS `<DNS-A>`, `<DNS-B>` y los públicos devuelven `<SGA-PUBLICA-2>` en vez de `<SGA-PUBLICA>` (que sigue respondiendo). Desde el 27/11 a las 08:00 la web del SGA se mide por las tres IP (`web.ip_forzada`). Antes de esa hora, el camino real de quien usaba esos DNS lo indica `dns.ips_respuesta`.
- **Aviso "tráfico ajeno alto":** en las sesiones con iperf3 de `version_script` 1.3 o 1.4 es **falso** (un error de cuenta corregido en la v1.5). Ignóralo.
- **Cortes de luz:** hubo varios (24/11 15:31, 25/11 14:30, 26/11 07:17 y 07:25). Los bloques de monitoreo afectados están incompletos y lo dicen en la columna `advertencias` ("bloque incompleto", "reanudado tras un reinicio", "--resumir-crudo"). Ponderar por duración real.
- **Cable desconectado y equipo apagado (03/12 al 10/12):** el 03/12 hubo un corte y además desconectaron el cable LAN del equipo fijo. Desde las 15:05:13 no responde ningún destino, ni siquiera el gateway, y el bloque `20261203-1400-tarde` marca un 78 % de pérdida: es un **incidente del instrumento, no un corte de la red**, así que excluye ese tramo de la pérdida y de la disponibilidad. No hay sesiones del 03/12 de las 16:00 a las 19:00, ni datos del 04/12 al 10/12 hasta la sesión de las 12:00 (equipo apagado). Desde entonces mide con normalidad.
- **Cortes de red reales (no excluirlos: son indisponibilidad que también sufrieron los usuarios):**
  - 25/11 17:56:57 (41 s) y 26/11 10:37:54 (33 s): solo `<DNS-C>` y el SGA.
  - 27/11 10:53:51-10:56:35 (unos 165 s), más cortes breves a las 11:08:58, 11:09:43, 11:10:12, 11:11:22 y 11:23:23 (3 a 15 s): a la vez `<DNS-C>`, el SGA, Canvas, 1.1.1.1 y masnet (cerca del 1,1 % de pérdida en el bloque `20261127-0700-mañana`).
  - 30/11 09:23:06-09:25:21 (130 a 136 s) y 09:42:34-09:45:43 (26 s, 4 s y unos 120 s): los mismos destinos que el 27/11 (cerca del 1,6 % de pérdida en `20261130-0700-mañana`).
  - 30/11 15:02-15:03: el ping siguió normal, pero `<DNS-B>`, `<DNS-C>` y el DNS del sistema no resolvieron nombres externos (sesión de las 15:00).
  - 01/12 15:31:47-15:33:53 (117 a 127 s) y una racha de 16:10:22 a 16:20:35 (83, 16, 6, 4, 8, 35 y 5 s): los mismos destinos (cerca del 1,6 % de pérdida en `20261201-1400-tarde`).
  - 10/12 14:15:31 (74 s) y 16:01:41-16:02:18 (28 y 3 s): los mismos destinos (SGA y externos).
  - 11/12 10:08:47 (132 s): solo `<DNS-C>`.
  - **Episodio de degradación (no es un corte), 11/12 de 08:15 a 09:00:** el RTT mediano a 1.1.1.1 pasó de unos 7,5 a 15-18 ms y la pérdida hacia 1.1.1.1, masnet y Canvas subió a cerca del 3 %, mientras que el gateway, los DNS de la red y el SGA siguieron normales: apunta a la salida a internet. Reúne 93 de los 164 minutos atípicos de la campaña hasta el 11/12.
  - 14/12 de 09:34:33 a 10:48: siete cortes (27, 83, 12, 3, 14, 19 y 98 s): los mismos destinos (1,4 a 1,7 % de pérdida en `20261214-0700-mañana`).
  - 15/12 18:41:54 (37 s) y 16/12 17:00:25-17:27:34 (28, 5, 31, 28 y 29 s): los mismos destinos.
  - 16/12 11:32:21 (33 s): solo `<DNS-C>` y el SGA.
  - **Caída de dos DNS de la red (no es un corte como los demás), 16/12 en la tarde:** desde el comienzo del bloque `20261216-1400-tarde` (14:00:35), `<DNS-B>` no respondió al ping hasta las 14:38:56 y `<DNS-C>` hasta las 16:05:00 (12,8 % y 42,2 % de pérdida en el bloque); empezó entre las 12:00 y las 14:00, sin monitoreo. Las sesiones de las 14:00, 15:00 y 16:00 tienen consultas SIN_RESPUESTA (en la de las 14:00, también el DNS del sistema y 3 de `<DNS-D>`). El gateway, `<DNS-D>`, el SGA y los externos siguieron normales; desde el extremo no se sabe si fallaron los servidores o el camino hacia ellos.
  - En todos los cortes (salvo la caída de DNS del 16/12), el gateway y los DNS de la red (`<DNS-A>` mientras respondió, `<DNS-B>` y, desde el 01/12, `<DNS-D>`) siguieron sin pérdidas y el enlace del equipo no se cayó. La falla está más allá del gateway, en un punto común al segmento del SGA y a la salida a internet; desde el extremo no se atribuye a un equipo concreto (tercera revisión, M4). Los cortes se encuentran como rachas de 3 o más sondas perdidas (`monitoreo_bloques.cortes_3s_o_mas`).
- **Cambio de DNS de la red:** `<DNS-A>` dejó de responder (ping y DNS) el 30/11 a las 09:46 y no volvió; en `dns.csv` figura como `SIN_RESPUESTA` desde la sesión de las 10:00 del 30/11 hasta la de las 11:00 del 01/12 (esas sesiones duraron unos 4 min en vez de 3). El 01/12 a las 11:32, la renovación DHCP entregó otra lista: `<DNS-B>`, `<DNS-D>` (nuevo) y `<DNS-C>`. Los scripts la toman solos: `<DNS-D>` se consulta desde la sesión de las 12:00 y se monitorea desde el bloque `20261201-1400-tarde`; para el SGA devuelve `<SGA-PUBLICA-2>`, como `<DNS-B>`. Son servidores distintos: no unas sus series.
- **Cambio del servidor UDP:** el de Miami (195.181.162.195) rechaza iperf3 desde el 27/11 a las 14:00, así que de esa sesión a la del 01/12 a las 17:00 **todas las filas UDP son errores**. Desde el 02/12 (la primera prueba, en la sesión de las 10:00) se usa speedtest-mqui.grupogtd.com (Quilicura, Chile; IPv4 152.230.192.3, puertos 5201-5205, RTT de unos 74 ms). Separa los resultados por la columna `iperf3.servidor`: son rutas distintas. Ese servidor a veces no arranca una prueba de bajada en algún puerto; `medir.py` la corta a los 70 s y la repite una vez en otro puerto. Desde el 14/12 a las 17:00 los puertos 5201-5204 se quedan detenidos y el 5205 funciona, así que **las filas UDP del 14/12 17:00, 15/12 10:00 y 15/12 17:00 son errores** («sin salida»); el 16/12 la lista de puertos empezó por el 5205 y desde el 17/12 a las 10:00 es solo `[5205]`, porque los otros siguen detenidos. La bajada UDP del 16/12 a las 10:00 también es error: el 5205 estaba ocupado y `medir.py` pasó a puertos detenidos.
- **Servidor iperf3 (speedtest.masnet.ec):** tuvo cortes y picos de RTT propios (por ejemplo, el 25/11 a las 09:12 y 09:38) mientras los demás destinos estaban normales. Es el servidor o su ruta, no la red de la institución.
- **Observación por confirmar:** en todas las pruebas TCP, el primer segundo tiene una mediana de 385 Mbit/s en bajada y 288 en subida (piloto del 24 al 27/11), y luego baja a unos 124 y 81 Mbit/s. Podría ser un limitador con ráfaga inicial. El TTR (RFC 6349) necesita el ancho de banda contratado, que todavía no se conoce.
- **Hallazgos ya documentados en `LEEME.txt`:**
  - DNS dividido para el SGA.
  - La verificación del certificado TLS de `www.youtube.com` falla en el 100 % de los intentos (curl, error 60). En la tesis y la presentación se describe así, sin atribuirlo a un equipo (tercera revisión, M4).
  - El segmento del SGA tiene más retardo y jitter que el resto de la red interna.
- **Diferencias de la sesión Wi-Fi** (detalle en `LEEME_WIFI.txt`):
  - `pmtu_tracepath` queda vacío: `tracepath` no se puede atar a una interfaz.
  - `dns.csv` no tiene el servidor «sistema»; mide los DNS de la red Wi-Fi.
  - En `web.csv`, `t_dns_ms` ≈ 0: el nombre se resuelve antes, igual que en el cable. Compara t_tcp, t_tls, t_espera y t_total − t_dns.
  - Un destino interno con 100 % de pérdida en todo un bloque Wi-Fi seguramente no es alcanzable desde esa red (segmentación).
  - El criterio CV-8 (±5 s de cualquier iperf3) se aplica cruzado: los iperf3 del Wi-Fi afectan al monitoreo del cable y al revés.
- **Capturas en Ubuntu:** el perfil AppArmor de `tshark` solo le deja leer archivos en `/tmp`. Copia el `.pcapng` a `/tmp` antes de analizarlo con tshark (Wireshark gráfico no tiene esa limitación).
- **Datos sintéticos:** nunca mezcles los datos del simulador 3D con los reales.

## Privacidad del repositorio

- El repositorio es **privado**: solo Gabriel y sus tutores, que son colaboradores.
- Aun así, nunca subas los datos, la configuración real (`configuracion.toml`), las capturas ni IPs internas reales. En `Práctica/medicion_automatica/` se usan seudónimos: `<DNS-A>`, `<DNS-B>`, `<DNS-C>`, `<DNS-D>`, `<SGA-INTERNA>`, `<SGA-PUBLICA>`, `<SGA-PUBLICA-2>`.
- Los resultados ya procesados (tablas resumen y figuras) sí se pueden versionar.

## Pendientes conocidos (al 01/12/2026)

- **Mediciones Wi-Fi (componente B):** el portátil y el adaptador están listos, y el piloto B se hizo el 30/11 (Tabla 7 y P1 a P3). Falta:
  - que el tutor apruebe la regla de terciles para P3 y el ajuste del OE4 (se le pide en el envío del 02/12);
  - hacer las visitas que faltan desde el 14/12: solo se hizo la primera (P1, 01/12), y para llegar a unas 30 antes del 22/12 (campaña ya extendida) harían falta unas 4 por día. Antes de la siguiente, cambiar el servidor UDP del portátil al de Chile;
  - decidir con el tutor qué pasa con el OE4, porque el adaptador no informa los reintentos (contador en 0 en la primera visita);
  - confirmar en las etiquetas el modelo exacto del portátil y del adaptador;
  - confirmar que «Pasillo de D» es el pasillo del **bloque D**, porque así se escribió en los Capítulos II y III.
- **`\porcompletar` del componente B:** se llenaron el 01/12/2026 con los datos del piloto B (commit `d294c5e`). En el Capítulo II, el equipo, la red, la Tabla 7 y P1 y P2. En el Capítulo III, el piloto B, el cronograma y el presupuesto. La fecha de corte pasó al 30/11 (texto y Figura 11). Como el adaptador no informa la ocupación del canal, el Capítulo II tiene ahora una regla para ese caso: la ocupación no se calcula, y en su lugar se usan la tasa de reintentos y la ocupación aparente de la bitácora. Siguen en rojo:
  - en el Capítulo II:
    - el número de redes de estudiantes y su autenticación (Tabla `tab:condiciones_acceso`);
    - los modelos según las etiquetas;
    - los reintentos de la Tabla 7;
  - en el Capítulo III:
    - la primera visita por punto (duración real, reintentos y procesamiento);
    - el modelo y los valores del presupuesto.

  El portátil no tiene LaTeX: estas marcas se completan en la computadora de escritorio.
- **Cuarta revisión del tutor (01/12/2026, avance del 56 %):** el informe está en `~/Descargas/Informe_Revision4_TFG_Godoy_01_12_2026.pdf`, con una nota de voz que pide diapositivas más visuales. Atendido el 01/12: P3 por terciles y OE4 sin SNR (A2), piloto B en los Capítulos II y III (M1), declaración de uso de IA en `Escrito/Preliminares/03b_DeclaraciónUsoIA.tex` (M2; falta contrastarla con la normativa) y rediseño de la presentación (P1). Falta, y depende de Gabriel:
  - C1 (crítica): la autorización del equipo fijo y la conformidad de TI con el calendario y el volumen de iperf3; mientras no exista, el tutor pide reducir las sesiones con iperf3. **Hecho en el equipo fijo el 01/12:** desde el 02/12 son 2 al día (10 y 17 h) en vez de 4. El 01/12 también se actualizaron el Capítulo II (componente A, la nota de la tabla de parámetros, la RFC 6349 y la carga sobre el medio: unos 3 min y 4 GB diarios), la Figura 8, el Capítulo III (UDP de Chile desde las 10:00 del 02/12 y el ajuste a 2 sesiones) y las notas de las diapositivas 8 y 9;
  - A1: acordar con el tutor dónde se guardan los datos y darle acceso de lectura;
  - C2: enviar la versión 1 al Tema 2 con copia al tutor y registrar el acuerdo en el Capítulo II, con una fecha anterior al 26/12;
  - B1: datos personales y correo institucional en `main.tex`.
- **Cortes de red:** preguntar al área de TI, por intermedio del tutor, si hubo reinicios o cambios en la red el 25/11 a las 17:56, el 26/11 a las 10:37, el 27/11 entre las 10:53 y las 11:23, el 30/11 entre las 09:23 y las 09:46 (incluida la caída de `<DNS-A>`) y el 01/12 a las 15:31 y entre las 16:10 y las 16:20; y si el cambio de `<DNS-A>` por `<DNS-D>` del 01/12 es definitivo (ver las precauciones de análisis).
- **Tesis, por los cambios del 01/12:** hecho el 01/12. El Capítulo II (condiciones de acceso y destinos) dice que el servidor UDP de Miami dejó de atender el 27/11, que desde el 02/12 se usa el de Chile y que no hay UDP entre esas fechas. También dice que DNS-D reemplaza a DNS-A desde el 01/12 y que sus series no se unen. El Capítulo III (Proceso de Implementación) registra los dos cambios de configuración, sin cambio de versión. Falta que el tutor lo revise.
- Confirmar con el tutor o el administrador:
  - que está bien el volumen de iperf3 (unos 8 GB al día);
  - el ancho de banda contratado;
  - si hay un limitador de velocidad por equipo.
