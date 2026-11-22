# Campaña de medición

Esta carpeta contiene los scripts del protocolo de medición del Capítulo II y, a medida que se ejecuta la campaña, sus datos reales. Está separada del simulador (`Práctica/simulador_3d`), cuyos valores son sintéticos.

| Ruta | Contenido | ¿Se versiona? |
|---|---|---|
| `scripts/sesion.sh` | Ejecuta una sesión (Tabla 10 y Figura 9) y los modos del piloto | Sí |
| `scripts/muestreo_iw.sh` | Registra cada segundo los indicadores inalámbricos | Sí |
| `scripts/procesar.py` | Produce el conjunto de datos y las copias seudonimizadas | Sí |
| `config.ejemplo.sh` | Plantilla de configuración | Sí |
| `config.sh` | Configuración real: destinos y servicios | No |
| `locales/` | Salidas originales y capturas, sin seudonimizar | No |
| `crudos/` | Salidas crudas seudonimizadas, por fecha y sesión | Sí |
| `procesados/` | `sesiones.csv` (diccionario de la Tabla 11), `fases.csv` y `capturas.csv` | Sí |

## 1. Preparación del equipo de medición

El protocolo requiere GNU/Linux para leer todos los indicadores inalámbricos (Sección 2.4.1). Si el portátil tiene Windows, arranque Ubuntu desde una memoria USB en el mismo equipo.

Instale las herramientas:

```
sudo apt install iperf3 fping mtr-tiny iputils-tracepath iputils-ping bind9-dnsutils curl tcpdump tshark iw wavemon
```

Después:

1. Copie la configuración y complétela con las interfaces, los destinos y los servicios reales:
   ```
   cp config.ejemplo.sh config.sh
   ```
   Consulte el nombre de las interfaces con `ip -br link`.
2. En el equipo del laboratorio, con la autorización de su responsable, deje iperf3 escuchando:
   ```
   iperf3 -s -p 5201
   ```
3. Compruebe que el reloj esté sincronizado. `timedatectl` debe mostrar `System clock synchronized: yes`.

Durante una sesión, `sesion.sh` pide `sudo` dos veces: para capturar con tcpdump y, si hace falta, para desactivar el ahorro de energía.

## 2. Campaña piloto (semana 4)

Ejecute los pasos en este orden. Cada uno completa una parte del Capítulo II.

| Paso | Comando | Qué completa en el Capítulo II |
|---|---|---|
| Verificar el adaptador, asociado a la red institucional (2 min) | `scripts/sesion.sh verificar` | Tabla 7 y equipo de medición (Sección 2.4.1) |
| Medir la estabilidad de la señal en cada espacio candidato, sin mover el equipo (2 min) | `scripts/sesion.sh estabilidad P2` | Clase de cada punto (P1, P2 o P3) y umbral del criterio CV-2 |
| Medir la ocupación del canal en P2, en bloques de 10 min a distintas horas | `scripts/sesion.sh ocupacion P2 10` | Franjas baja y alta (Sección 2.6.1) |
| Ejecutar al menos dos sesiones completas por punto | `scripts/sesion.sh sesion P1 piloto interno --piloto` | Duración real de una sesión y prueba de los destinos |
| Procesar | `python3 scripts/procesar.py sesiones` | Prueba del procesamiento de principio a fin |

La tabla de ocupación de todos los bloques se obtiene con:

```
python3 scripts/procesar.py ocupacion locales/piloto/ocupacion_*
```

Las condiciones de acceso de la Tabla 3 se anotan a mano. Consúltelas con:

- `iw dev IF link`
- `resolvectl status`
- `ip route`
- `ip -6 addr`

Los resultados del piloto quedan en `locales/piloto/` y no forman parte de la línea base.

## 3. Sesiones de la campaña

```
scripts/sesion.sh sesion PUNTO FRANJA DESTINO
```

- **PUNTO:** `P1`, `P2`, `P3` o `CABLE`.
- **FRANJA:** `baja` o `alta`.
- **DESTINO:** `interno` o `publico`.

Por ejemplo:

```
scripts/sesion.sh sesion P3 alta publico
```

Antes de medir, el script comprueba:

- el ahorro de energía, y lo desactiva si está activo;
- el reloj;
- el cargador;
- la asociación a la red;
- la respuesta del destino.

Después pide las respuestas de la bitácora y arranca la captura y el muestreo de `iw`. Ejecuta los seis pasos en orden y guarda todas las salidas, con su suma SHA-256, en `locales/AAAA-MM-DD/<id_sesion>/`. Si se interrumpe con Ctrl+C, la sesión queda marcada como incompleta (CV-4).

En cada jornada y franja:

- mida los dos destinos en cada punto de forma consecutiva, alternando cuál va primero;
- rote de un día a otro el orden de los puntos;
- deje unos 10 minutos entre el inicio de una sesión y el de la siguiente (Sección 2.6.1).

## 4. Procesamiento y publicación

```
python3 scripts/procesar.py sesiones      # procesados/sesiones.csv, fases.csv y capturas.csv
python3 scripts/procesar.py publicar      # copias seudonimizadas en crudos/
```

`procesar.py sesiones` evalúa los criterios de validez de la Tabla 12:

| Criterio | Cómo se evalúa |
|---|---|
| CV-1 | Ahorro de energía activo en cualquier muestra o al inicio o al final |
| CV-2 | RSSI apartada más de 6 dB de la mediana del punto; el umbral cambia con `--umbral-rssi` si el piloto lo ajusta |
| CV-3 | Cambio de BSSID o de dirección IP durante la sesión |
| CV-4 | fping o iperf3 incompletos, o sesión interrumpida |
| CV-5 | Reloj sin sincronizar o incidente anotado en la bitácora: se marca «revisar» |
| CV-6 | Valores fuera de los límites de Tukey (3 × RIC) dentro del estrato: se marca «revisar» y no se descarta de forma automática |

Si tshark está instalado, también analiza la captura del flujo iperf3: retransmisiones, segmentos fuera de orden, ACK duplicados y ventana llena. Con esos datos completa la columna `limitacion`. La regla es:

- `rwnd` si hubo ventana llena;
- `cwnd` si hubo retransmisiones;
- `capacidad` en otro caso.

`procesar.py publicar` sustituye por códigos:

- la red (`RED-1`);
- las direcciones MAC (`MAC-n`);
- las direcciones IP (`IP-n`);
- el resolutor;
- el equipo;
- los servicios (`SERV-n`).

La tabla de equivalencias queda en `locales/seudonimos.json`, que no se versiona. Las capturas no se copian: en `crudos/` solo figura su suma SHA-256.

## 5. Notas

- **Resolutor DNS:** `dig` se dirige al resolutor que entrega DHCP en la interfaz de la sesión. No use `127.0.0.53`, que es la caché local del sistema.
- **Resolución en curl:** `curl` resuelve con la caché local del sistema, igual que cualquier aplicación del usuario. Por eso su fase DNS puede ser casi nula a partir de la segunda repetición.
- **Captura:** tcpdump escribe en formato pcap, que Wireshark y tshark leen sin conversión.
- **Ventana de recepción:** `rwnd_max` se toma de la captura si tshark está disponible. Si no, se toma del búfer de recepción que informa iperf3 o del máximo de `tcp_rmem`.
