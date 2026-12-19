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
| `Presentación/` | Presentación de la tesis (16 diapositivas). Desde el 02/12/2026 la principal es la **versión web** `web/` (HTML, CSS y GSAP, sin internet; se abre con doble clic en `web/index.html`), con el formato de la presentación de referencia del tutor. `presentacion.pdf` y `notas_del_presentador.md` se generan desde ella (`web/index.html?imprimir`). La copia en línea de Vercel está **pausada** desde el 17/12 por pedido del tutor: no la vuelvas a publicar. `fuente/` es el deck anterior de Claude y ya no se actualiza. Lee su `README.md` antes de cambiarla. |
| `Práctica/campana/` | Kit del protocolo original para portátil (`sesion.sh`, `procesar.py`). En el diseño mixto solo se usan `muestreo_iw.sh` y los modos `verificar` y `estabilidad` de `procesar.py`, siempre a través de `visita_wifi.sh`. |
| `Práctica/medicion_automatica/` | **Kit oficial** del Capítulo II. El componente A, por cable, **mide de verdad** desde el 24/11/2026 en el equipo fijo con `medir.py` y `monitor.py` (v1.5). El componente B, por Wi-Fi, se hace con un **portátil** en visitas a P1–P3 con `visita_wifi.sh` (`GUIA_WIFI.md`): **nunca lo ejecutes en el equipo fijo**, porque sobrescribiría `~/TFG`. `wifi_fijo.sh` y el modo `--interfaz wifi` de la v1.6 (`GUIA_WIFI_FIJO.md`, `LEEME_WIFI.txt`) son una alternativa descartada el 29/11: no se instalaron. Lee también su `README.md` y `LEEME.txt`. |
| `Práctica/analisis/` | **Programa de análisis** de la campaña (Python 3.12, pandas y scipy; diseño en `DISENO.md`, plan en `PLAN_FASE1.md`). `analizar.py` lee los datos fuera del repositorio y escribe en `Escrito/Capítulos/resultados/` las tablas, `cifras.tex` (macros `\cifra…` que usa el Capítulo III) y `perfil_horario.csv` (Figura del perfil por hora). También regenera `Práctica/REGISTRO_VISITAS.md`, el registro con fecha y validez de cada visita: no lo edites a mano. `entrega_tema2.py --version N --hasta …` genera los CSV para el Tema 2 (`Práctica/entrega_tema2/`). Se corre desde esa carpeta con `.venv/bin/python analizar.py --hasta 2026-12-22T19:30-05:00` y las pruebas con `.venv/bin/python -m pytest -q`. El `.venv` no se versiona: se recrea con `~/.local/opt/uv/uv venv --python 3.12 .venv && ~/.local/opt/uv/uv pip install -p .venv -r requirements.txt`. Lee también `~/TFG-mediciones/codigos.toml` (fuera del repositorio, nunca se sube), que traduce las IP y los nombres a códigos; si aparece un destino nuevo, hay que agregarlo ahí. El programa se niega a escribir una salida con IP internas, MAC o nombres de la institución. |
| `Práctica/simulador_3d/` | Simulador 3D con datos **sintéticos**. `simulador.html` se abre con doble clic. No es insumo de resultados. |

**Diseño mixto (Capítulo II, reescrito el 26/11/2026):**

- **Componente A:** el equipo fijo, por cable. Hace 12 sesiones por día hábil y monitoreo continuo a 1 sonda por segundo durante cada franja (07–12 h y 14–19 h). Las sesiones con iperf3 fueron 4 al día (07, 10, 14 y 17 h) hasta el 01/12/2026; desde el 02/12 son **2, a las 10 y a las 17 h** (cuarta revisión, C1). Para comparar períodos, usa solo las de las 10 y las 17 h.
- **Componente B:** un **portátil** con Wi-Fi, en visitas de 30 min a tres puntos de uso común (P1, P2 y P3 por terciles de la RSSI mediana del piloto B, ver «Puntos»), con monitoreo continuo, `iw` cada segundo y una sesión con iperf3 por visita. Diseño: 5 visitas válidas por punto y franja, en días distintos, con un mínimo aceptado de 4 (de 24 a 30 válidas).
  - El portátil de Gabriel tiene Ubuntu y su tarjeta interna solo llega a 2,4 GHz, así que se mide con un **adaptador USB de doble banda** TP-Link (USB `2357:011f`, chip RTL8821AU, controlador `rtw88_8821au` del núcleo). Funciona sin instalar nada con el núcleo 7.0. El modelo es **Archer T2U** (AC600), según la caja (19/12/2026). `visita_wifi.sh` elige la interfaz Wi-Fi conectada (o la de `IF=...`) y se niega a medir si el tráfico sale por otra interfaz.
  - **El portátil (preparado el 28/11/2026):** HP Notebook con AMD E1-6015 (2 núcleos), 3 GB de RAM y disco mecánico; Ubuntu 26.04.1 con núcleo 7.0 (sirve para el Archer T2U). Su tarjeta interna es una Realtek RTL8188EE (controlador `rtl8188ee`): 802.11n, solo 2,4 GHz y un flujo (máximo 72,2 Mbit/s a 20 MHz). Informa RSSI, canal, MCS, tasa, reintentos y ahorro de energía, pero no ruido (sin SNR), ancho de canal ni ocupación. La Tabla 7 de esa tarjeta está en `~/TFG/verificar_laptop.txt` del portátil, solo como referencia. La CPU es justa: durante las visitas no debe quedar nada abierto (ni Claude Code, ni el navegador, ni AnyDesk).
  - **Tabla 7 del adaptador** (`verificar` del 30/11 a las 14:00, red «estudiantes», 802.11ac en 5 GHz, canal 36 de 40 MHz; en `~/TFG/verificar_adaptador.txt` del portátil): RSSI sí; ruido no (sin SNR); canal y ancho de canal sí; MCS y tasa nominal sí; reintentos: el contador existe pero no cuenta: **siguió en 0 en las 12 visitas hasta el 16/12**, con 1 584 009 paquetes enviados, así que el controlador `rtw88_8821au` no los informa; ocupación del canal no; ahorro de energía sí. Al conectarse, el adaptador queda con el ahorro de energía encendido: `clasificar` y `visita` lo apagan con sudo. Como no hay ruido ni ocupación, el 01/12/2026 se ajustó el OE4 (cuarta revisión, A2) y el 17/12 se cerró por pedido del tutor (quinta revisión, A2): correlaciona **RSSI y MCS** con cinco métricas (10 pares con Holm); la SNR, la ocupación y los reintentos quedan fuera del alcance.
  - **Puntos (piloto B del 30/11, todos en 5 GHz):** se midieron seis espacios: Biblioteca −42, Entrada Principal −44, Cafetería −50, Laboratorio Industrial −52, Pasillo de D −64 y Patio Central −64 dBm. Ninguno baja de −70 dBm (la red tiene muchos puntos de acceso y el roaming mantiene la señal alta), así que el 01/12/2026 se aplicó la **regla de terciles** del Capítulo II, con límites en −48 y −56 dBm: **P1 = Biblioteca** (canal 36), **P2 = Cafetería** (canal 64, que es DFS: el punto de acceso puede cambiar de canal si detecta un radar) y **P3 = Pasillo de D** (canal 44). Reservas: Laboratorio Industrial (P2) y Patio Central (P3). La Entrada Principal se descartó porque cambió de punto de acceso. La comparación entre puntos queda dentro de −42 a −64 dBm, y eso se declara como limitación. El resumen está en `~/TFG/clasificacion_resumen.txt` del portátil. Las visitas se lanzan con `LUGAR="Biblioteca" bash ~/TFG/visita_wifi.sh visita P1`, `LUGAR="Laboratorio Industrial" … visita P2` y `LUGAR="Pasillo de D" … visita P3`, siempre con el mismo nombre de lugar. **Desde el 15/12, P2 es el Laboratorio Industrial** (la reserva): en la Cafetería el adaptador cae a 2,4 GHz, y esas 3 visitas no valen por CV-2.
  - **Primera visita (01/12, 11:13-11:43, P1 Biblioteca):** completa y sin cambio de punto de acceso; RSSI −42 dBm, canal 36 de 40 MHz. Goodput TCP de 21,9 Mbit/s en bajada y 31,6 en subida (por cable, unos 128 y 85). Monitoreo al gateway: RTT mediano de 26 ms, p99 de 588 ms y 0,33 % de pérdida (por cable, 0,12 ms y 0 %); antes de atribuirlo al Wi-Fi hay que descartar que lo cause el portátil (CPU E1, adaptador USB, controlador nuevo). El UDP falló porque el portátil todavía tenía el servidor de Miami: antes de las visitas siguientes, `servidor_udp` y `puertos_udp` de `~/TFG/configuracion.toml` del portátil deben ser los de Chile (ver `configuracion.ejemplo.toml`). La sesión marcó «tráfico ajeno alto» (19,4 MB); en la v1.6 ese aviso es real: revisarlo caso a caso (CV-7). Los puntos de acceso son **Fortinet** (por el OUI del BSSID; no se nombra en la tesis ni en la presentación).
  - **Visitas al 18/12:** 20 hechas y 16 válidas (3 de la cafetería fallan por CV-2 y la de P3 del 17/12, por CV-3); faltan 9 para 4 por punto y franja y 14 para 5. Del 16 al 18/12 solo hubo visitas en la mañana: P1 mañana 5, P2 mañana 4, P3 mañana 3, P1 tarde 2, P2 tarde 1, P3 tarde 1 (días válidos). Con el 21 y el 22/12, **P2 y P3 de la tarde llegan como máximo a 3**: hay que acordar con el tutor si se extienden o se declaran incompletos. La señal no ordena el goodput: la biblioteca (P1, la mejor señal) da de 16 a 34 Mbit/s y el laboratorio (P2), de 44 a 62. CV-7 marca todas (11,5 a 20,0 MB), en parte porque por Wi-Fi YouTube sí se descarga: no las invalida.
  - **Visita del 15/12 a las 15:47 (P2 tarde):** Gabriel confirmó que el portátil se movió al comienzo. La señal bajó de −52 a −60 dBm a las 15:49 y la sesión empezó a las 15:52, así que la visita vale, con el monitoreo desde las 15:50 (`cargar.PORTATIL_MOVIDO`).
  - **Preparaciones en P3 que no llegaron a ser visita** (diarios del sistema en `~/TFG-wifi-laptop/intentos_fallidos.zip`, fuera del repositorio): el 16/12 en la tarde, el portátil estuvo en el pasillo de 14:18 a 14:24 en el canal 44 sin cortes y la visita no se inició. Las seis desconexiones de 14:24 a 14:26 son del **traslado al laboratorio** (siete puntos de acceso en menos de dos minutos, entre ellos uno de la cafetería y, al final, el de P2): **no son una falla de la red en P3**, como decía el reporte de la laptop. El 17/12, de 10:01 a 10:12, en el mismo sitio, cambió trece veces entre tres puntos de acceso (canales 36, 44 y 52), al menos una deliberada.
  - **Prueba de control (17/12):** por cable, el portátil mide casi lo mismo que el equipo fijo (+0,07 ms al gateway; IPDV de 13,5 frente a 16,9 ms); junto a un punto de acceso (−36 dBm, a 4 m, a batería), 10,4 ms e IPDV de 236 ms. **El portátil queda descartado como causa (H5); el adaptador USB no**, porque no interviene por cable.
  - **Entrega agrupada por Wi-Fi:** `fping` envía una sonda cada 10 ms, en el orden de las direcciones. Por Wi-Fi, las respuestas de IPERF, DNS-C y SGA-I llegan juntas (a menos de 3 ms) en el 66 % de los segundos; por cable, en el 1 %. Por eso el aporte por destino (10 a 37 ms) depende de la posición de la sonda y **no** compara segmentos: el aporte del Wi-Fi se informa con el de la puerta de enlace (10,2 ms; de 4,6 a 25,8). Lo calcula `visitas.entrega_agrupada`. Aplica lo mismo en la entrega definitiva al Tema 2.
  - **Prueba de control del portátil (quinta revisión, M1), prevista el 17/12 a las 11:15:** `visita_wifi.sh control cable` y `control wifi`, 15 min cada una (`GUIA_WIFI.md`, sección 9). Los datos van a `visitas/<fecha>_CTL-cable` y `_CTL-wifi`, con nota `control-cable` o `control-wifi`. Desde el 18/12, `analizar.py` los procesa (`visitas.resumen_control` y `comparar_control`): escribe `tab_control.tex` (portátil frente al equipo fijo en la misma ventana, por destino) y las cifras `\cifraControl…`, y agrega la parte Wi-Fi a la figura `fig/13_rssi_visitas.tex`. Hasta tenerlos, el aporte del Wi-Fi y el hallazgo H5 son preliminares.
  - **P1–P3 son lugares, no estratos de señal estrictos** (sexta revisión, A1): las regiones de los terciles están separadas por unos 8 dB, menos que la variación entre visitas y que los umbrales de CV-2 (12 y 16 dB); en el laboratorio hubo visitas de −50 y −62 dBm. La correlación del OE4 usa la RSSI y el MCS de cada visita. La cobertura cuenta una sola visita válida por punto, franja y día (`visitas.cobertura`, con «faltan para 4» y «faltan para 5»).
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
  - **Cambio de ruta a 1.1.1.1 (no es un corte):** desde el 15/12 a las 07:00 el RTT pasó de unos 7,6 a 71 ms y la ruta, de 10 a 13 saltos; 8.8.8.8 y los destinos internos siguieron igual. El análisis separa la serie en `1.1.1.1` y `1.1.1.1-R2`: no las unas. Además, desde el 14/12 hay un escalón menor en `<DNS-B>` (0,28 a 0,34 ms) y en masnet (10,9 a 12,8 ms).
  - 15/12 18:41:54 (37 s) y 16/12 17:00:25-17:27:34 (28, 5, 31, 28 y 29 s): los mismos destinos.
  - 16/12 11:32:21 (33 s): solo `<DNS-C>` y el SGA.
  - **17/12 de 09:39 a 10:05 (degradación, no corte):** cerca del 6 % de pérdida hacia los tres destinos externos, **medida a la vez por el equipo fijo (6,2 %) y por el portátil (6,7 %)** de 09:40 a 10:00, sin las ventanas de iperf3, con 0,0 y 0,4 % hacia los internos. Descarta que esa pérdida sea del cable o del Wi-Fi.
  - **17/12, red Wi-Fi:** `<DNS-E>` (el primer DNS que entrega esa red; el equipo fijo no lo mide) no respondió desde las 08:19 o antes hasta un momento entre las 10:01 y las 10:16. El DNS del sistema respondió 54 de 54 consultas.
  - **Caída de dos DNS de la red (no es un corte como los demás), 16/12 en la tarde:** desde el comienzo del bloque `20261216-1400-tarde` (14:00:35), `<DNS-B>` no respondió al ping hasta las 14:38:56 y `<DNS-C>` hasta las 16:05:00 (12,8 % y 42,2 % de pérdida en el bloque); empezó entre las 12:00 y las 14:00, sin monitoreo. Las sesiones de las 14:00, 15:00 y 16:00 tienen consultas SIN_RESPUESTA (en la de las 14:00, también el DNS del sistema y 3 de `<DNS-D>`). El gateway, `<DNS-D>`, el SGA y los externos siguieron normales; desde el extremo no se sabe si fallaron los servidores o el camino hacia ellos.
  - En todos los cortes (salvo la caída de DNS del 16/12), el gateway y los DNS de la red (`<DNS-A>` mientras respondió, `<DNS-B>` y, desde el 01/12, `<DNS-D>`) siguieron sin pérdidas y el enlace del equipo no se cayó. La falla está más allá del gateway, en un punto común al segmento del SGA y a la salida a internet; desde el extremo no se atribuye a un equipo concreto (tercera revisión, M4). Los cortes se encuentran como rachas de 3 o más sondas perdidas (`monitoreo_bloques.cortes_3s_o_mas`).
- **Cambio de DNS de la red:** `<DNS-A>` dejó de responder (ping y DNS) el 30/11 a las 09:46 y no volvió; en `dns.csv` figura como `SIN_RESPUESTA` desde la sesión de las 10:00 del 30/11 hasta la de las 11:00 del 01/12 (esas sesiones duraron unos 4 min en vez de 3). El 01/12 a las 11:32, la renovación DHCP entregó otra lista: `<DNS-B>`, `<DNS-D>` (nuevo) y `<DNS-C>`. Los scripts la toman solos: `<DNS-D>` se consulta desde la sesión de las 12:00 y se monitorea desde el bloque `20261201-1400-tarde`; para el SGA devuelve `<SGA-PUBLICA-2>`, como `<DNS-B>`. Son servidores distintos: no unas sus series.
- **Cambio del servidor UDP:** el de Miami (195.181.162.195) rechaza iperf3 desde el 27/11 a las 14:00, así que de esa sesión a la del 01/12 a las 17:00 **todas las filas UDP son errores**. Desde el 02/12 (la primera prueba, en la sesión de las 10:00) se usa speedtest-mqui.grupogtd.com (Quilicura, Chile; IPv4 152.230.192.3, puertos 5201-5205, RTT de unos 74 ms). Separa los resultados por la columna `iperf3.servidor`: son rutas distintas. Ese servidor a veces no arranca una prueba de bajada en algún puerto; `medir.py` la corta a los 70 s y la repite una vez en otro puerto. Desde el 14/12 a las 17:00 los puertos 5201-5204 se quedan detenidos y el 5205 funciona, así que **las filas UDP del 14/12 17:00, 15/12 10:00 y 15/12 17:00 son errores** («sin salida»); el 16/12 la lista de puertos empezó por el 5205 y desde el 17/12 a las 10:00 es solo `[5205]`, porque los otros siguen detenidos. La bajada UDP del 16/12 a las 10:00 también es error: el 5205 estaba ocupado y `medir.py` pasó a puertos detenidos.
- **Servidor iperf3 (speedtest.masnet.ec):** tuvo cortes y picos de RTT propios (por ejemplo, el 25/11 a las 09:12 y 09:38) mientras los demás destinos estaban normales. Es el servidor o su ruta, no la red de la institución.
- **Observación por confirmar:** en todas las pruebas TCP, el primer segundo tiene una mediana de 385 Mbit/s en bajada y 288 en subida (piloto del 24 al 27/11), y luego baja a unos 124 y 81 Mbit/s. Podría ser un limitador con ráfaga inicial. El TTR (RFC 6349) necesita el ancho de banda contratado, que todavía no se conoce.
- **Hallazgos ya documentados en `LEEME.txt`:**
  - DNS dividido para el SGA.
  - La verificación del certificado TLS de `www.youtube.com` falla en el 100 % de los intentos por cable (curl, error 60); por Wi-Fi funciona. Gabriel confirmó el 17/12 que en los equipos cableados sale una página de bloqueo: es una **política de filtrado de contenidos**. En la tesis es una observación del contexto, fuera de la matriz de hallazgos, y no se nombra al fabricante (M4).
  - Una de las dos IP públicas del SGA tiene el certificado vencido desde el 10/12 (la última prueba buena fue el 03/12): 165 de 165 intentos fallidos hasta el 16/12 en `web.csv` (error 60). Ningún DNS consultado entrega ya esa IP, así que no afecta a los usuarios.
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

## Pendientes conocidos (al 18/12/2026)

**Sexta revisión del tutor (18/12/2026, avance del 68,5 %):** el informe está en `~/Descargas/Informe_Revision_Sr_Godoy_18_12_2026.pdf`. Atendido el 18/12: A1 (P1–P3 como lugares en el Capítulo II, figura de la RSSI por visita y subsección «Limitaciones de los resultados» en el Capítulo III), M1 (acuerdo del 17/12 con el Tema 2 en el Capítulo II, según el resumen del tutor de la especificación del Tema 2), A2 preparado (el análisis ya procesa la prueba de control), la diapositiva 8 (5 válidas por estrato, mínimo 4) y el borrador de la comunicación a TI (C2), fuera del repositorio, en `~/Desktop/Tesis Gabriel/borradores_revision6/`.

**Depende de Gabriel:**
- C1: el 21 y 22/12 no hay clases y no se hacen visitas (reporte de la laptop del 19/12). Propuesta **pendiente de la aprobación del tutor**: completar las 14 que faltan del 04 al 07/01/2027 (calendario en la tesis y en `GUIA_WIFI.md`; con tres días se llega a 4 por estrato y con cuatro, a 5). Hasta que la apruebe, no cambies el periodo de la campaña en el Capítulo II, la figura del cronograma ni las diapositivas. Si la rechaza, declarar incompletos los cuatro estratos con menos de 4;
- C2: la comunicación a TI está en el Anexo A (con códigos) y lista para enviar en `~/Desktop/Tesis Gabriel/borradores_revision6/Comunicacion_TI.pdf` (con direcciones reales: nunca se sube). Cuando el tutor la canalice, escribir en el Capítulo II la fecha, la respuesta, la política de uso aceptable y la conformidad con el volumen; además, la autorización escrita y el responsable del lugar del equipo fijo;
- M1: verificar que el texto del acuerdo con el Tema 2 coincide con su especificación y confirmar con el tutor la fecha de la entrega definitiva;
- M2, los `\porcompletar` que quedan: día exacto, en noviembre, de la autorización del equipo fijo (la dieron el tutor y el responsable del Laboratorio Industrial; en la tesis va el cargo, sin el nombre), servidor iperf3 interno, ancho de banda contratado, política, comunicación y conformidad de TI (el presupuesto se completó el 19/12 con gastos hasta el 18/12: 102 USD; al cierre se suman Claude de enero, 24 USD, los traslados y la impresión); y dar al tutor acceso de lectura a los datos en Drive;
- B1: la fecha de la declaración de uso de IA; mantener el repositorio privado (los datos personales siguen en el historial anterior al 17/12).

- **Anexo B (`Escrito/Anexos/02_NotaTutor.tex`):** nota temporal con las cuatro decisiones que se piden al tutor y el estado de la sexta revisión. Actualizarla con su respuesta y **retirarla de la versión final** (también su cita en el Capítulo III);

**Depende de los datos:**
- hecho el 19/12: visitas hasta el 18/12 y prueba de control (A2) procesadas y escritas en el Capítulo III; las diapositivas 11 a 13 siguen con el corte del 16/12 y se actualizan al cierre;
- UDP: desde el 17/12 tampoco responde el puerto 5205 del servidor de Chile, ni por cable ni por Wi-Fi. Solo hay UDP hasta el 16/12 y se declara como limitación;
- **Días sin clases (21 y 22/12, y el receso si el equipo fijo sigue encendido):** no describen el uso normal. Si el tutor lo aprueba, quedan fuera de la línea base y se analizan aparte. `analizar.py` todavía no sabe excluir días: hay que agregarlo antes de correrlo con un corte posterior al 18/12;
- UDP en enero: se propuso al tutor retirarlo de las visitas. Cuando falla, la sesión pasa de unos 6 a entre 11 y 13 min, lo que aumenta el riesgo de CV-3;
- al cerrar la campaña (22/12, o 07/01 si se aprueba la extensión): correr `analizar.py --hasta 2026-12-22T19:30-05:00`, actualizar los textos con fechas o cifras escritas a mano (Capítulo III y diapositivas 8, 11 a 13 y 15), agregar la diapositiva de resultados del Wi-Fi (P1, con la figura de la RSSI por visita y la prueba de control) y generar la versión definitiva para el Tema 2;
- la correlación del OE4, la disección de las capturas (OE3) y el análisis de rutas.

**Preguntar al área de TI, por intermedio del tutor** (ya en el borrador de C2): los cortes y sus horas, la caída de los DNS del 16/12, el certificado vencido del SGA (sigue vencido el 18/12: 219 de 219 intentos desde el 10/12), la política de filtrado por cable, el ancho de banda contratado, si hay un limitador por equipo y la política de uso aceptable. Falta preguntar por el cambio de `<DNS-A>` por `<DNS-D>` del 01/12.
