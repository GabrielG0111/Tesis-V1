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

Vuelve a ejecutar `preparar` hasta que diga **«Todo listo»**. `preparar` también deja el UDP igual que en el equipo fijo: servidor de Chile y solo el puerto 5205 (desde el 14/12 los puertos 5201 a 5204 de ese servidor no inician las pruebas). Si cambia algo, guarda una copia en `~/TFG/configuracion.toml.antes-5205` y lo dice en pantalla.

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

Ve al punto, coloca el portátil en la posición marcada, conecta el cargador y cierra el navegador, Claude Code, AnyDesk y cualquier programa que use internet. Luego usa el comando de ese punto:

```
LUGAR="Biblioteca" bash ~/TFG/visita_wifi.sh visita P1
LUGAR="Laboratorio Industrial" bash ~/TFG/visita_wifi.sh visita P2
LUGAR="Pasillo de D" bash ~/TFG/visita_wifi.sh visita P3
```

**Desde el 15/12, P2 se mide en el Laboratorio Industrial** (la reserva de P2), porque en la Cafetería el adaptador no se mantiene en 5 GHz y cae a 2,4 GHz.

`LUGAR="..."` guarda el nombre del lugar en los datos de la visita (`sesion.env`). Escríbelo **exactamente** como arriba: el script lo usa para comparar la señal con la del piloto de ese mismo lugar (criterio CV-2). Si lo omites o lo escribes distinto, no puede hacer esa comprobación.

- Te pedirá la contraseña una vez, para desactivar el ahorro de energía del Wi-Fi.
- Te preguntará si hay incidentes. Escribe algo, por ejemplo «clase de examen al lado», o pulsa Enter.
- Después mide solo durante **30 minutos**. No muevas ni cierres el portátil: con la tapa cerrada cambian la señal (la antena interna va en el marco de la pantalla) y la temperatura. Sí puedes bloquear la pantalla (tecla Windows + L): la medición sigue.
- Al final muestra la señal, la banda, el canal y el MCS, y revisa solo los criterios de validez:
  - **en verde «Visita válida según CV-1, CV-2 y CV-3»:** listo;
  - **en rojo «CV-1», «CV-2» o «CV-3»:** la visita no vale. Repítela en el horario de reserva de esa franja (11:15 en la mañana o 17:30 en la tarde) o el día siguiente. «CV-2» sale si la señal está lejos de la del piloto o si el portátil quedó en 2,4 GHz; «CV-3», si cambió de punto de acceso **durante** la sesión;
  - si dice que el punto de acceso cambió **después** de la sesión, la visita vale: el análisis usa el monitoreo hasta ese cambio.

**Cuándo hacer las visitas:**

- **Franjas:** solo de 07:00 a 12:00 (mañana) o de 14:00 a 19:00 (tarde).
- **Choque con el equipo fijo:** el script no te deja empezar si su prueba iperf3 chocaría con la del equipo fijo, que desde el 02/12 la hace solo de 10:00 a 10:15 y de 17:00 a 17:15. Si te lo dice, espera a la hora que te indica.
- **Días distintos:** se necesitan **5 visitas válidas en días distintos para cada punto y franja**. Cada punto y franja cuenta una sola visita válida por día. Si al cierre alguno queda en 4, se aplica el mínimo de 4 que propone el Capítulo II.

**Calendario propuesto para enero (falta que el tutor lo apruebe).** El 21 y el 22/12 no hay clases: no se hacen visitas.

| Día | Mañana: 07:30, 08:30 y 10:30 | Tarde: 14:30, 15:30 y 16:30 |
|---|---|---|
| Lunes 04/01 | P3, P2 | P1, P2, P3 |
| Martes 05/01 | — | P2, P3, P1 |
| Miércoles 06/01 | P3 | P3, P1, P2 |
| Jueves 07/01 | — | P3, P2 |

Con los tres primeros días, todos los puntos llegan al mínimo de 4 visitas válidas por franja; con el cuarto, a las 5 del diseño. El equipo fijo tiene que estar encendido esos días: cada visita se compara con el cable en los mismos minutos.

**En el Pasillo de D:** si el portátil llega conectado a otro punto de acceso, conéctalo al del canal 44 **antes** de empezar y anótalo en los incidentes, como el 16 y el 17/12. Durante la visita no fijes el punto de acceso: los cambios también son parte de lo que vive un usuario.

**Si una visita se corta o no puedes empezarla** (por ejemplo, porque el Wi-Fi se desconecta), no borres nada y anota la hora y lo que pasó. Una falla de la red también es un resultado: si no se registra, parece que ese lugar funciona mejor de lo que funciona.

Reserva para repetir una visita que no valió: 11:15 en la mañana (desde el 18/12) y 17:30 en la tarde. El estado de las visitas está en `Práctica/REGISTRO_VISITAS.md`, que se regenera cada vez que se corre el análisis.

## 8. Guardar los datos

Al terminar cada día, o cada visita si usas «Probar Ubuntu», conecta la memoria y ejecuta:

```
bash ~/TFG/visita_wifi.sh respaldar /media/$USER/NOMBRE_DE_LA_MEMORIA
```

Copia todo a la carpeta `TFG-wifi` de la memoria. Trae la memoria a la computadora de la casa para analizar los datos junto con los del equipo fijo.

## 9. Prueba de control del portátil (una sola vez, el 17/12)

> **Ya está hecha** (17/12, 07:52 por cable y 08:18 junto a un punto de acceso) y procesada en el Capítulo III. No hace falta repetirla.

El tutor pidió comprobar cuánto retardo añade el propio portátil (quinta revisión, M1). La prueba tiene dos partes de 15 minutos, con la misma sesión y el mismo monitoreo de una visita. **Hazla dentro de una franja** (el equipo fijo solo monitorea de 07:00 a 12:00 y de 14:00 a 19:00) y fuera de 10:00-10:15 y 17:00-17:15. Lo previsto: el jueves 17/12, a las 11:15 la parte por cable y a las 11:35 la parte por Wi-Fi.

**Parte 1, por cable (11:15).** Necesitas un punto de red libre **en la misma oficina que el equipo fijo** y el permiso de la persona responsable. **Nunca desconectes el cable del equipo fijo.**

1. Conecta el cable de red al portátil y al punto de red libre. Espera a que el icono de red diga «Conectado» (cableado).
2. Apaga el Wi-Fi, para que todo salga por el cable:
   ```
   nmcli radio wifi off
   ```
3. Cierra todo (navegador, AnyDesk, Claude Code) y lanza la prueba:
   ```
   bash ~/TFG/visita_wifi.sh control cable
   ```
   Si el portátil negocia menos de 1000 Mbit/s por cable, el script lo avisa: no pasa nada, la prueba sirve igual para el retardo, que es lo que importa.
4. Espera 15 minutos sin tocar el portátil. Al final te dice el siguiente paso.

**Parte 2, por Wi-Fi junto a un punto de acceso (11:35).**

1. Desconecta el cable de red y vuelve a encender el Wi-Fi:
   ```
   nmcli radio wifi on
   ```
2. Conéctate a la red de estudiantes **con el adaptador USB** (como en las visitas) y siéntate a pocos metros de un punto de acceso, a la vista y sin obstáculos.
3. Lanza la segunda parte:
   ```
   bash ~/TFG/visita_wifi.sh control wifi
   ```
4. Espera 15 minutos sin mover el portátil. Al final muestra la señal (debería ser muy alta, cerca de −30 dBm).

Los datos quedan en `~/TFG/datos/visitas/<fecha-hora>_CTL-cable` y `_CTL-wifi`, aparte de las visitas, y salen con el respaldo normal (sección 8).

## 10. Visitas de enero (del 4 al 7/01/2027)

Las visitas que faltan se hacen al volver a clases. Antes del lunes 4, actualiza el repositorio en el portátil (`git pull`) y vuelve a correr `visita_wifi.sh preparar`.

- **Qué visitas, y en qué orden:** primero las **8 de la tarde** que faltan para el mínimo de 4 (2 en P1, 3 en P2 y 3 en P3) y la **de la mañana en P3**. Después, si queda tiempo, las que completan las 5 del diseño. El calendario está en la Tabla «Calendario propuesto para las visitas de enero» del Capítulo III.
- **Sin UDP:** desde el 01/01/2027 el script hace la sesión **sin la prueba UDP** (anota `udp=no` en `sesion.env`). No tienes que cambiar nada: así la sesión dura unos 6 minutos y no 12.
- **El equipo fijo** tiene que seguir midiendo esos días. Compruébalo antes de salir a la primera visita.
- **No hay visitas válidas en días sin clases.** Del 21/12 al 03/01 no se hacen visitas.

### Control con el teléfono (una sola vez, en enero)

Sirve para saber si el retardo del Wi-Fi lo pone el adaptador USB o el propio Wi-Fi. Se hace **durante una visita normal**, de preferencia en P1, con el teléfono junto al portátil.

El teléfono **ya está preparado** (21/12/2026): tiene la app **Termux** y, en su carpeta Descargas, el script `ping_gw.sh`, que ya trae la dirección de la puerta de enlace de la red de estudiantes (`GW-W`). No hay que instalar ni escribir nada más.

1. Lleva el teléfono **cargado**.
2. Conéctalo a la misma red de estudiantes, junto al portátil, y comprueba que esté en **5 GHz** (Ajustes → Wi-Fi → toca la red conectada).
3. Empieza la visita como siempre. **Espera a que el script diga «Sesión terminada»**: así el iperf3 del portátil no carga el canal mientras el teléfono mide.
4. Abre **Termux**, escribe `sh ping_gw.sh` y pulsa Enter. Mide 10 minutos (600 pings, uno por segundo). Mientras tanto, deja la pantalla encendida y Termux abierto, sin cambiar de aplicación ni mover el teléfono.
5. Al terminar dice dónde guardó el resultado: `Descargas/ping_telefono_<fecha-hora>.txt`, con la hora de cada ping. En la casa, conecta el teléfono a la computadora y pide a Claude que lo copie junto a los datos de esa visita. **No lo subas al repositorio**: contiene la dirección de la puerta de enlace.

## Qué queda guardado

En `~/TFG/datos/` del portátil, y en la memoria tras respaldar:

- **Tablas:** las mismas que en el equipo fijo (`sesiones.csv`, `ping.csv`, `web.csv`, `iperf3.csv`, `wifi.csv`…). Las sesiones de las visitas llevan `nota = visita` y `tipo_acceso = wifi`.
- **Monitoreo:** `monitoreo/<bloque>.csv`, un archivo por visita.
- **Carpeta de cada visita, en `visitas/<fecha-hora>_<punto>/`:**
  - `iw.log`: lecturas de Wi-Fi cada segundo;
  - `sesion.env`: lugar, red, cargador e incidentes;
  - `resumen_wifi.csv`: RSSI, SNR, MCS, reintentos y ocupación de la visita.
