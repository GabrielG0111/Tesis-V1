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
| `Presentación/` | Presentación de la tesis (15 diapositivas): `presentacion.pdf`, `notas_del_presentador.md` y `fuente/` (la versión editable, publicada en Claude). Lee su `README.md` antes de cambiarla. |
| `Práctica/campana/` | Kit del protocolo original para portátil (`sesion.sh`, `procesar.py`). En el diseño mixto solo se usan `muestreo_iw.sh` y los modos `verificar` y `estabilidad` de `procesar.py`, siempre a través de `visita_wifi.sh`. |
| `Práctica/medicion_automatica/` | **Kit oficial** del Capítulo II, con dos componentes en el mismo equipo fijo de la institución. El componente A, por cable, **mide de verdad** desde el 24/11/2026 con `medir.py` y `monitor.py`. El componente B, por Wi-Fi con un adaptador USB, usa los mismos scripts con `--interfaz wifi` (v1.6); se instala con `wifi_fijo.sh` siguiendo `GUIA_WIFI_FIJO.md`. Lee también su `README.md`, `LEEME.txt` y `LEEME_WIFI.txt`. `visita_wifi.sh` (`GUIA_WIFI.md`) queda solo para un portátil: **nunca lo ejecutes en el equipo fijo**, porque sobrescribiría `~/TFG`. |
| `Práctica/simulador_3d/` | Simulador 3D con datos **sintéticos**. `simulador.html` se abre con doble clic. No es insumo de resultados. |

**Diseño mixto (Capítulo II, reescrito el 26/11/2026):**

- **Componente A:** el equipo fijo, por cable. Hace 12 sesiones por día hábil (4 con iperf3) y monitoreo continuo a 1 sonda por segundo durante cada franja (07–12 h y 14–19 h).
- **Componente B (cambio del 27/11/2026):** Gabriel no tiene portátil. El Wi-Fi se mide con un **adaptador USB en el mismo equipo fijo**, de forma automática:
  - una sesión a la media hora (07:30–11:30 y 14:30–18:30), con iperf3 a las 07:30, 10:30, 14:30 y 17:30;
  - monitoreo continuo en las mismas franjas que el cable, con `iw` cada segundo.
  Es un solo punto (la oficina) en lugar de P1–P3, pero emparejado con el cable al segundo: mismo equipo, mismos destinos, mismo momento. **Los Capítulos I, II y III ya describen esta versión** (27/11/2026): punto W, tandas de 5 min, Spearman sobre medianas horarias, RNF-11 y Figuras 8 a 11. Quedan como `\porcompletar` los datos del adaptador, del punto W, de la red Wi-Fi, de la Tabla 7 y la respuesta de TI.
- **Control y unidades:** el cable es el control simultáneo del Wi-Fi. Las unidades de análisis son la sesión y el intervalo de monitoreo de 5 min.
- **Fechas:** piloto A del 24 al 30/11; piloto B en cuanto se instale el adaptador; campaña del 01 al 19/12/2026.
- **Cómo sale el Wi-Fi sin tocar el cable:** `wifi_fijo.sh configurar` pone las rutas del Wi-Fi en la tabla 200, con reglas por IP de origen y por interfaz. También le quita los DNS automáticos y el IPv6. Cada herramienta se ata a la interfaz. Por cable, la v1.6 ejecuta los mismos comandos que la v1.5 (comprobado con herramientas simuladas).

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

Los archivos quedan en `~/TFG-mediciones/datos/` (cable) y, desde que se instale el adaptador, en `~/TFG-mediciones/datos_wifi/` (Wi-Fi, mismas tablas):
- CSV (UTF-8, una fila por medición): `sesiones`, `ping`, `ping_crudo`, `mtr_saltos`, `mtu`, `dns`, `web`, `iperf3`, `wifi`, `monitoreo_resumen`, `monitoreo_bloques`.
- Monitoreo segundo a segundo: `monitoreo/<bloque>.csv`.
- Capturas: `capturas/*.pcapng`.
- Salidas crudas por sesión: `crudo/<sesión>/`, con los JSON de iperf3.

- Solo Wi-Fi: `monitoreo_wifi.csv` (indicadores de `iw` cada 5 min) e `iw/<bloque>.csv` (una lectura por segundo).

El significado de cada columna está en `LEEME.txt` y, para el Wi-Fi, en `LEEME_WIFI.txt`.

## Precauciones para el análisis

- **Pérdidas:** un `rtt_ms` vacío es una sonda perdida. Nunca la rellenes ni la imputes (nada de mediana ni de interpolar): cuenta como pérdida.
- **Sesiones válidas:** usa solo las de `nota = "automatica"`, en `datos/` para el componente A y en `datos_wifi/` para el B (`tipo_acceso = wifi`). Las carpetas `datos_wifi/pruebas/` y `datos_wifi/verificacion/` no son datos de la campaña. Las de `nota = "piloto"` son de validación del procedimiento. Los datos del 24 al 30/11 son la **campaña piloto**: no entran en la línea base, que empieza el 01/12. Una sesión que no aparece en `sesiones.csv` quedó cortada a medias: descártala en todas las tablas.
- **SGA, del 24/11 11:00 al 25/11 13:41:** se midió por su IP pública, que no responde al ping. Su 100 % de pérdida en ping y monitoreo en ese tramo es **falso**: exclúyelo. Desde la v1.4 se usa una IP fija (columnas `ping.ip` y `web.ip_forzada`).
- **IP pública nueva del SGA:** desde la sesión del 25/11 a las 19:00, los DNS `<DNS-A>`, `<DNS-B>` y los públicos devuelven `<SGA-PUBLICA-2>` en vez de `<SGA-PUBLICA>` (que sigue respondiendo). Desde el 27/11 a las 08:00 la web del SGA se mide por las tres IP (`web.ip_forzada`). Antes de esa hora, el camino real de quien usaba esos DNS lo indica `dns.ips_respuesta`.
- **Aviso "tráfico ajeno alto":** en las sesiones con iperf3 de `version_script` 1.3 o 1.4 es **falso** (un error de cuenta corregido en la v1.5). Ignóralo.
- **Cortes de luz:** hubo varios (24/11 15:31, 25/11 14:30, 26/11 07:17 y 07:25). Los bloques de monitoreo afectados están incompletos y lo dicen en la columna `advertencias` ("bloque incompleto", "reanudado tras un reinicio", "--resumir-crudo"). Ponderar por duración real.
- **Cortes de red reales (no excluirlos: son indisponibilidad que también sufrieron los usuarios):**
  - 25/11 17:56:57 (41 s) y 26/11 10:37:54 (33 s): solo `<DNS-C>` y el SGA.
  - 27/11 10:53:51-10:56:35 (unos 165 s), más cortes breves a las 11:08:58, 11:09:43, 11:10:12, 11:11:22 y 11:23:23 (3 a 15 s): a la vez `<DNS-C>`, el SGA, Canvas, 1.1.1.1 y masnet (cerca del 1,1 % de pérdida en el bloque `20261127-0700-mañana`).
  - En los tres casos, el gateway, `<DNS-A>` y `<DNS-B>` siguieron sin pérdidas y el enlace del equipo no se cayó. La falla está más allá del gateway, en un punto común al segmento del SGA y a la salida a internet; desde el extremo no se atribuye a un equipo concreto (tercera revisión, M4). Los cortes se encuentran como rachas de 3 o más sondas perdidas (`monitoreo_bloques.cortes_3s_o_mas`).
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
- Aun así, nunca subas los datos, la configuración real (`configuracion.toml`), las capturas ni IPs internas reales. En `Práctica/medicion_automatica/` se usan seudónimos: `<DNS-A>`, `<DNS-B>`, `<DNS-C>`, `<SGA-INTERNA>`, `<SGA-PUBLICA>`, `<SGA-PUBLICA-2>`.
- Los resultados ya procesados (tablas resumen y figuras) sí se pueden versionar.

## Pendientes conocidos (al 27/11/2026)

- **Mediciones Wi-Fi (componente B):** faltan. Hay que instalar el adaptador en el equipo fijo siguiendo `Práctica/medicion_automatica/GUIA_WIFI_FIJO.md` (entre las 12:05 y las 13:55). Falta además:
  - el permiso de TI para conectar el equipo al cable y al Wi-Fi a la vez;
  - la Tabla 7 (con `wifi_fijo.sh verificar`);
  - completar en los Capítulos II y III los `\porcompletar` del componente B con los datos de la instalación (modelo del adaptador, posición, punto W, red, Tabla 7, destinos internos alcanzables y respuesta de TI).
- **Cortes de red:** preguntar al área de TI, por intermedio del tutor, si hubo reinicios o cambios en la red el 25/11 a las 17:56, el 26/11 a las 10:37 y el 27/11 entre las 10:53 y las 11:23 (ver la precaución de análisis).
- Confirmar con el tutor o el administrador:
  - que está bien el volumen de iperf3 (unos 8 GB al día);
  - el ancho de banda contratado;
  - si hay un limitador de velocidad por equipo.
