# Medición automática en el equipo de la institución

Scripts que miden el desempeño extremo a extremo de la red desde el equipo fijo de la Universidad Indoamérica (acceso por cable). Funcionan solos desde el 24/11/2026: una sesión de medición cada hora y un monitoreo continuo en cada bloque de la jornada.

Son una implementación distinta del kit de [`../campana/`](../campana/) (`sesion.sh` y `procesar.py`), que es el que nombra el Capítulo II.

| Archivo | Qué hace |
|---|---|
| `medir.py` | Una sesión de medición: unos 3 min, o unos 5 min con iperf3. Registra el contexto de la red y mide ping/fping, mtr, MTU de la ruta, DNS, tiempo web por fases (curl) y la captura del tráfico propio (tshark). A las 07, 10, 14 y 17 h añade iperf3: TCP según la RFC 6349 y UDP según la ITU-T Y.1540. |
| `monitor.py` | Ping continuo, 1 sonda por segundo a 8 destinos, durante cada bloque de 5 h. Calcula percentil 99,9, IPDV y pérdidas (ITU-T Y.1541). `--reanudar` continúa el bloque tras un corte de luz y `--resumir-crudo` cierra un bloque cortado. |
| `configuracion.ejemplo.toml` | Plantilla de la configuración. La real (`configuracion.toml`) no se versiona. |
| `LEEME.txt` | Manual completo y notas de la campaña, con las IP internas seudonimizadas. |
| `wifi_fijo.sh` | Componente B (Wi-Fi) en el mismo equipo fijo, con un adaptador USB: revisa el adaptador, configura la red para que no afecte al cable, completa la Tabla 7, hace una prueba e instala los temporizadores Wi-Fi. Paso a paso en [`GUIA_WIFI_FIJO.md`](GUIA_WIFI_FIJO.md). |
| `LEEME_WIFI.txt` | Manual del modo Wi-Fi: programación, cómo sale cada prueba por el adaptador, diferencias con la sesión por cable y archivos de `datos_wifi/`. |
| `visita_wifi.sh` | Alternativa para un portátil: visitas de 30 min a otros puntos ([`GUIA_WIFI.md`](GUIA_WIFI.md)). No se usa en el equipo fijo y se niega a funcionar allí. |
| `systemd/` | Temporizadores de usuario (ver abajo). |

## Dos componentes (Capítulo II)

- **Componente A, acceso cableado:** este equipo fijo mide solo, con la programación de abajo.
- **Componente B, acceso inalámbrico (desde la v1.6):** el mismo equipo mide también por Wi-Fi con un adaptador USB. Usa `medir.py --interfaz wifi` y `monitor.py --interfaz wifi`, que atan cada herramienta a la interfaz inalámbrica y guardan en `datos_wifi/`. Sin `--interfaz`, los dos scripts hacen lo mismo que en la v1.5.

## Programación (lunes a viernes)

| Temporizador | Cuándo | Qué ejecuta |
|---|---|---|
| `tfg-medicion` | Cada hora de 07 a 12 y de 14 a 19 | `medir.py --nota automatica` |
| `tfg-monitoreo` | 07:00 y 14:00, durante 300 min | `monitor.py` |
| `tfg-monitoreo-reanudar` | 2 min después de encender el equipo | `monitor.py --reanudar` |
| `tfg-respaldo` | 12:30 y 19:30, nunca dentro de un bloque | copia de `~/TFG` a Google Drive con rclone |
| `tfg-medicion-wifi` | A la media hora, de 07:30 a 11:30 y de 14:30 a 18:30 | `medir.py --interfaz wifi --nota automatica` (iperf3 a las 07:30, 10:30, 14:30 y 17:30) |
| `tfg-monitoreo-wifi` | 07:00 y 14:00, durante 300 min | `monitor.py --interfaz wifi`, con `iw` cada segundo |
| `tfg-monitoreo-wifi-reanudar` | 2 min después de encender el equipo | `monitor.py --interfaz wifi --reanudar` |

Los temporizadores Wi-Fi los instala `wifi_fijo.sh instalar`. Los iperf3 del cable (en punto) y del Wi-Fi (a la media hora) nunca coinciden.

## Datos

Los datos no se versionan, por su tamaño y porque contienen direcciones internas de la institución. Quedan en `~/TFG/datos/` del equipo de medición y en una copia en Google Drive:

- Tablas CSV (UTF-8): `sesiones`, `ping`, `ping_crudo`, `mtr_saltos`, `mtu`, `dns`, `web`, `iperf3`, `wifi`, `monitoreo_resumen`, `monitoreo_bloques`.
- Archivos crudos: `monitoreo/<bloque>.csv`, `capturas/*.pcapng` y `crudo/<sesión>/`, con los JSON de iperf3 y las salidas de cada herramienta.
- Wi-Fi (desde la v1.6): las mismas tablas en `~/TFG/datos_wifi/`, más `monitoreo_wifi.csv` (indicadores de `iw` cada 5 min) e `iw/<bloque>.csv` (una lectura por segundo). Detalle en `LEEME_WIFI.txt`.

## Instalación en un equipo nuevo (Ubuntu)

```
sudo apt install iperf3 fping mtr-tiny iputils-tracepath iputils-ping bind9-dnsutils curl tshark iw rclone
sudo usermod -aG wireshark $USER        # captura sin root (cerrar sesión y volver a entrar)
mkdir -p ~/TFG && cp medir.py monitor.py LEEME.txt ~/TFG/
cp configuracion.ejemplo.toml ~/TFG/configuracion.toml   # y completar con los destinos reales
mkdir -p ~/.config/systemd/user && cp systemd/* ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now tfg-medicion.timer tfg-monitoreo.timer tfg-monitoreo-reanudar.timer
loginctl enable-linger $USER             # que los temporizadores funcionen sin sesión abierta
```

Para la copia en Google Drive, vincular primero la cuenta (`rclone config create gdrive drive scope=drive.file`) y luego activar el temporizador con `systemctl --user enable --now tfg-respaldo.timer`.

## Versiones

- **1.3** (24/11/2026): iperf3 según la RFC 6349 y monitoreo continuo.
- **1.4** (25/11/2026): el monitoreo se reanuda tras un reinicio; IP fija para el SGA por el DNS dividido; iperf3 reintenta cuando el servidor corta sin enviar datos.
- **1.5** (26/11/2026): se reparan los archivos que deja dañados un corte de luz y cada escritura se fuerza a disco; iperf3 también reintenta los fallos al arrancar; se corrige el aviso falso de "tráfico ajeno" en las sesiones con iperf3.
- **1.6** (27/11/2026): modo Wi-Fi (`--interfaz`) para el componente B en el mismo equipo, con `iw` cada segundo en el monitoreo (`iw/<bloque>.csv` y `monitoreo_wifi.csv`) y `wifi_fijo.sh`. Por cable no cambia nada: los mismos comandos y los mismos datos que la v1.5, comprobado con herramientas simuladas.
