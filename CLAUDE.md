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
| `Práctica/campana/` | Kit de medición del protocolo del Capítulo II (`sesion.sh` y `procesar.py`, pensado para un portátil con WiFi). Lee su README. |
| `Práctica/medicion_automatica/` | Kit que **está midiendo de verdad** desde el 24/11/2026 (`medir.py` y `monitor.py`, v1.5) en el equipo fijo de la institución, con acceso por cable. Lee su `README.md` y su `LEEME.txt`. |
| `Práctica/simulador_3d/` | Simulador 3D con datos **sintéticos**. `simulador.html` se abre con doble clic. No es insumo de resultados. |

**Decisión pendiente con el tutor:** el Capítulo II (sección de gestión de datos) nombra `campana/sesion.sh` y `procesar.py`, y su diccionario de datos es la Tabla 11. Pero los datos reales los produce `medicion_automatica/`, que guarda tablas con otras columnas. Hay que decidir cuál kit es el oficial y que el Capítulo II lo describa.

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
- **Sesiones válidas:** usa solo las de `nota = "automatica"`. Las de `nota = "piloto"` (24/11/2026) son de validación del procedimiento. Una sesión que no aparece en `sesiones.csv` quedó cortada a medias: descártala en todas las tablas.
- **SGA, del 24/11 11:00 al 25/11 13:41:** se midió por su IP pública, que no responde al ping. Su 100 % de pérdida en ping y monitoreo en ese tramo es **falso**: exclúyelo. Desde la v1.4 se usa una IP fija (columnas `ping.ip` y `web.ip_forzada`).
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

- Decidir con el tutor cuál kit es el oficial y ajustar el Capítulo II.
- No hay adaptador WiFi. El equipo de medición solo tiene cable, así que el objetivo de indicadores inalámbricos y el muestreo por punto de acceso necesitan un adaptador USB o un portátil.
- Confirmar con el tutor o el administrador:
  - que está bien el volumen de iperf3 (unos 8 GB al día);
  - el ancho de banda contratado;
  - si hay un limitador de velocidad por equipo.
