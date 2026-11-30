# Guía de las mediciones con Wi-Fi (componente B)

> **Esta es la guía del componente B** (decisión del 29/11/2026). La alternativa de medir el Wi-Fi en el propio equipo fijo ([`GUIA_WIFI_FIJO.md`](GUIA_WIFI_FIJO.md)) se descartó. **Nunca ejecutes `visita_wifi.sh` en el equipo fijo.**

Esta guía explica, paso a paso, cómo hacer las visitas con el portátil que pide el Capítulo II. Cada visita dura 30 minutos y la hace sola el script `visita_wifi.sh`. Tú solo tienes que llevar el portátil al lugar, escribir un comando y no moverlo.

Durante la visita, el script hace tres cosas:

- **Monitoreo:** mide el retardo y la pérdida cada segundo hacia los mismos destinos que el equipo fijo.
- **Sesión completa:** a los 5 minutos lanza una sesión igual a las del equipo fijo, con iperf3, que dura unos 10 minutos.
- **Señal Wi-Fi:** anota cada segundo la señal, la tasa, los reintentos y la ocupación del canal.

Mientras tanto, el equipo fijo sigue midiendo por cable. Al comparar los dos a la misma hora, se ve cuánto añade el Wi-Fi.

## 1. Qué necesitas

- Un portátil con Wi-Fi y **Ubuntu 24.04 o posterior**. Puede estar instalado o arrancado desde una memoria USB, con la opción «Probar Ubuntu».
- **El cargador del portátil.** Hay que medir siempre enchufado.
- **Una memoria USB** para llevar el kit y traer los datos.
- **Si la tarjeta Wi-Fi del portátil solo funciona en 2,4 GHz:** un adaptador USB Wi-Fi de doble banda que Ubuntu reconozca sin instalar nada, por ejemplo un TP-Link Archer T2U Plus (con Ubuntu de núcleo 6.14 o posterior) o un Archer T3U.

> **Si usas «Probar Ubuntu» desde una memoria**, todo lo que hay en el portátil se borra al apagarlo. En ese caso, repite el paso 3 cada vez que lo enciendas y haz siempre el paso 8 antes de apagar.

## 2. Preparar la memoria USB (en la computadora de la casa)

Conecta la memoria y copia en ella la carpeta del kit, que ya incluye la configuración real con los destinos:

```
cp -r ~/TFG-kit-wifi /media/$USER/NOMBRE_DE_LA_MEMORIA/
```

Cambia `NOMBRE_DE_LA_MEMORIA` por el nombre con el que aparece la memoria en el explorador de archivos. Si todo va bien, el comando no muestra nada.

> **Privacidad:** la carpeta contiene las direcciones internas de la institución. No la compartas ni la subas al repositorio.

## 3. Instalar el kit en el portátil

Abre una terminal: tecla Windows, escribe «Terminal» y pulsa Enter. Conecta la memoria y copia el kit:

```
cp -r /media/$USER/NOMBRE_DE_LA_MEMORIA/TFG-kit-wifi ~/
```

Después pídele al script que se instale y revise qué falta:

```
bash ~/TFG-kit-wifi/visita_wifi.sh preparar
```

Verás una lista. Si dice que **faltan herramientas**, copia y pega el comando `sudo apt install ...` que te muestra. Te pedirá la contraseña del portátil; mientras la escribes no aparecen letras, es normal. Si durante la instalación pregunta si los usuarios sin privilegios pueden capturar paquetes, elige **Sí**.

Si dice que tu usuario **no puede capturar todavía**, pega el comando `sudo usermod ...` que te muestra.

Vuelve a ejecutar `preparar` hasta que diga **«Todo listo»**.

Desde aquí, el script queda en `~/TFG/visita_wifi.sh`.

## 4. Conectarte a la red Wi-Fi de estudiantes

Usa el icono de red de la esquina superior derecha, como en cualquier computadora. Usa siempre la misma red, la que usaría cualquier estudiante.

**Si usas un adaptador USB:** conecta a la red solo el adaptador y deja desconectada la tarjeta interna. El script usa la interfaz Wi-Fi conectada, y `preparar` te avisa si hay dos y te muestra el comando para desconectar la otra. **No conectes el cable de red del portátil** durante las visitas: el script se niega a medir si el tráfico no sale por el Wi-Fi.

## 5. Verificar el adaptador (una sola vez)

```
bash ~/TFG/visita_wifi.sh verificar
```

Tarda 2 minutos. No muevas el portátil. Al final muestra una tabla con cada indicador (RSSI, ruido, canal, MCS, reintentos, ocupación, ahorro de energía), si está disponible y si cambia. Ese resultado completa la **Tabla 7 del Capítulo II**: guárdalo o pásaselo a Claude.

## 6. Elegir los tres puntos (una sola vez)

Prueba varios lugares de uso común: biblioteca, cafetería, pasillos, aulas abiertas. Cada punto necesita **un enchufe cerca**, porque las visitas se hacen siempre con el cargador puesto.

Para no gastar 2 minutos en cada intento, busca primero con un medidor en vivo mientras caminas. Cambia `INTERFAZ` por el nombre que muestra `preparar` en «interfaz Wi-Fi»:

```
watch -n1 "iw dev INTERFAZ link | grep -E 'signal|freq'"
```

La pantalla muestra la señal cada segundo. Si `freq` cambia, el portátil se pasó a otro punto de acceso. Sal con **Ctrl + C**. Cuando encuentres un lugar prometedor, deja el portátil quieto y ejecuta:

```
bash ~/TFG/visita_wifi.sh clasificar "Biblioteca, mesa 3"
```

Pon entre comillas una descripción del lugar. Tarda 2 minutos y dice la señal mediana y la clase del lugar:

| Clase | Señal mediana |
|---|---|
| P1, señal alta | −60 dBm o más |
| P2, señal media | entre −60 y −70 dBm |
| P3, señal baja | menos de −70 dBm |

Elige **un lugar para cada clase**. Saca una foto o marca con cinta la posición exacta del portátil, porque en cada visita tiene que estar en el mismo sitio. Anota los tres lugares: completan los puntos P1, P2 y P3 del Capítulo II.

Descarta un lugar si durante `clasificar` el portátil cambió de punto de acceso: en una visita eso la anularía (criterio CV-3). Si no encuentras ningún lugar de uso común para alguna clase, no fuerces uno: anótalo y consúltalo con el tutor. Eso pasó el 30/11 con P3 (ver `CLAUDE.md`).

## 7. Hacer una visita

Ve al punto, coloca el portátil en la posición marcada, conecta el cargador y cierra el navegador, Claude Code, AnyDesk y cualquier programa que use internet. Luego, por ejemplo para el punto P2:

```
LUGAR="Pasillo de D" bash ~/TFG/visita_wifi.sh visita P2
```

`LUGAR="..."` guarda el nombre del lugar en los datos de la visita (`sesion.env`). Escríbelo siempre igual para el mismo punto. Si lo omites, la visita queda sin lugar.

- Te pedirá la contraseña una vez, para desactivar el ahorro de energía del Wi-Fi.
- Te preguntará si hay incidentes. Escribe algo, por ejemplo «clase de examen al lado», o pulsa Enter.
- Después mide solo durante **30 minutos**. No muevas ni cierres el portátil: con la tapa cerrada cambian la señal (la antena interna va en el marco de la pantalla) y la temperatura. Sí puedes bloquear la pantalla (tecla Windows + L): la medición sigue.
- Al final muestra la señal, los reintentos y la ocupación. Si sale en rojo «CV-1» o «CV-3», la visita no vale y hay que repetirla otro día.

**Cuándo hacer las visitas:**

- **Franjas:** solo de 07:00 a 12:00 (mañana) o de 14:00 a 19:00 (tarde).
- **Choque con el equipo fijo:** el script no te deja empezar si su prueba iperf3 chocaría con la del equipo fijo, que la hace de 07:00 a 07:15, de 10:00 a 10:15, de 14:00 a 14:15 y de 17:00 a 17:15. Si te lo dice, espera a la hora que te indica.
- **Días distintos:** se necesitan **5 visitas en días distintos para cada combinación**, unas 30 en total, entre el 1 y el 19 de diciembre. Lo más cómodo son 2 visitas por día, una de mañana y otra de tarde, cambiando de punto de un día a otro.

Puedes llevar el control con esta tabla:

| Punto | Mañana (fechas) | Tarde (fechas) |
|---|---|---|
| P1 | ☐ ☐ ☐ ☐ ☐ | ☐ ☐ ☐ ☐ ☐ |
| P2 | ☐ ☐ ☐ ☐ ☐ | ☐ ☐ ☐ ☐ ☐ |
| P3 | ☐ ☐ ☐ ☐ ☐ | ☐ ☐ ☐ ☐ ☐ |

## 8. Guardar los datos

Al terminar cada día, o cada visita si usas «Probar Ubuntu», conecta la memoria y ejecuta:

```
bash ~/TFG/visita_wifi.sh respaldar /media/$USER/NOMBRE_DE_LA_MEMORIA
```

Copia todo a la carpeta `TFG-wifi` de la memoria. Trae la memoria a la computadora de la casa para analizar los datos junto con los del equipo fijo.

## Qué queda guardado

En `~/TFG/datos/` del portátil, y en la memoria tras respaldar:

- **Tablas:** las mismas que en el equipo fijo (`sesiones.csv`, `ping.csv`, `web.csv`, `iperf3.csv`, `wifi.csv`…). Las sesiones de las visitas llevan `nota = visita` y `tipo_acceso = wifi`.
- **Monitoreo:** `monitoreo/<bloque>.csv`, un archivo por visita.
- **Carpeta de cada visita, en `visitas/<fecha-hora>_<punto>/`:**
  - `iw.log`: lecturas de Wi-Fi cada segundo;
  - `sesion.env`: lugar, red, cargador e incidentes;
  - `resumen_wifi.csv`: RSSI, SNR, MCS, reintentos y ocupación de la visita.
