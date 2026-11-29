# Guía: medir por Wi-Fi en el equipo fijo (componente B)

> **Alternativa descartada el 29/11/2026:** el componente B se hace con un portátil, siguiendo [`GUIA_WIFI.md`](GUIA_WIFI.md). Esta guía y `wifi_fijo.sh` quedan solo como referencia. No los apliques en el equipo fijo salvo que el tutor lo pida.

Esta guía es para el equipo fijo de la institución, el que ya mide por cable. Explica cómo conectarle un adaptador Wi-Fi USB para que mida también por Wi-Fi, de forma automática y a la vez que el cable.

Cuando termines, el equipo hará dos mediciones a la par:

- **Por cable:** sigue igual que ahora (componente A).
- **Por Wi-Fi:**
  - una sesión a la media hora: 07:30, 08:30… 11:30 y 14:30… 18:30;
  - iperf3 a las 07:30, 10:30, 14:30 y 17:30;
  - monitoreo continuo en las mismas franjas que el cable;
  - además anota cada segundo la señal, los reintentos y la ocupación del canal.

Como el cable y el Wi-Fi salen del mismo equipo, hacia los mismos destinos y al mismo tiempo, la diferencia entre los dos es lo que añade el Wi-Fi.

## Antes de empezar

- **Permiso:** el equipo quedará conectado a la vez al cable y a la red Wi-Fi. Confírmalo con TI o con tu tutor.
- **Horario:** haz los pasos 3 a 7 **entre las 12:05 y las 13:55** (o después de las 19:05), cuando el equipo no está midiendo.
- **Datos de la red Wi-Fi:** usa la red que usaría cualquier estudiante, con tu usuario y contraseña.
- **El cable no se toca:** debe seguir conectado todo el tiempo.

## 1. Actualizar el repositorio en el equipo fijo

Si usas Claude Code en el equipo fijo, pídele: «actualiza el repositorio». Si no, abre una terminal en la carpeta del repositorio y escribe:

```
git pull
```

## 2. Abrir una terminal en la carpeta del kit

En el gestor de archivos (Dolphin), entra en la carpeta del repositorio y luego en `Práctica` → `medicion_automatica`. Pulsa **Mayúsculas + F4**: se abre una terminal (Konsole) en esa carpeta.

Todos los comandos de esta guía se escriben en esa terminal.

## 3. Conectar el adaptador y revisar

Conecta el adaptador en un puerto USB. Ponlo en un sitio donde nadie lo mueva, porque su posición cambia la señal. Sácale una foto: sirve para describir el punto en la tesis.

Comprueba que Ubuntu lo ve:

```
lsusb
```

Debe aparecer en la lista, con un nombre como «MediaTek», «Realtek» o «TP-Link». Después:

```
bash wifi_fijo.sh revisar
```

Solo mira, no cambia nada. Verás una lista con ✔ (bien), ! (aviso) y ✘ (problema). Si en el punto 1 dice que **no encuentra una interfaz Wi-Fi**, Ubuntu no tiene el controlador del adaptador: copia la salida y pásasela a Claude.

## 4. Conectar a la red Wi-Fi y configurar enseguida

Haz clic en el icono de red de la barra de tareas (abajo a la derecha), elige la red Wi-Fi de estudiantes y conéctate. Si te lo ofrece, marca que recuerde la contraseña.

**Justo después**, escribe:

```
bash wifi_fijo.sh configurar
```

Te pedirá la contraseña del equipo. Mientras la escribes no aparecen letras: es normal. El script ajusta la conexión Wi-Fi para que el cable siga siendo el camino normal y que las pruebas Wi-Fi salgan solo por el adaptador.

Al final debe decir **«Listo»** y mostrar estas líneas con ✔:

- el tráfico normal (componente A) sale por el cable;
- las pruebas atadas al Wi-Fi salen por el adaptador;
- las consultas DNS con la IP del Wi-Fi salen por el adaptador;
- el equipo no reenvía paquetes entre el cable y el Wi-Fi;
- ahorro de energía del Wi-Fi desactivado.

Si sale un ✘, no sigas: copia la salida y pásasela a Claude.

## 5. Verificar el adaptador (Tabla 7)

```
bash wifi_fijo.sh verificar
```

Tarda 2 minutos. Muestra una tabla con cada indicador (señal, ruido, canal, MCS, reintentos, ocupación del canal, ahorro de energía), si está disponible y si cambia. **Copia esa tabla y pásasela a Claude:** completa la Tabla 7 del Capítulo II. También queda guardada en `~/TFG/datos_wifi/verificacion/`.

## 6. Probar

```
bash wifi_fijo.sh probar
```

Tarda unos 5 minutos:

1. monitoreo de 1 minuto por Wi-Fi;
2. una sesión completa sin iperf3;
3. un iperf3 de 3 segundos;
4. comprobación de si la red pide iniciar sesión en una página.

Compara cuánto tráfico pasó por el Wi-Fi y cuánto por el cable: por el cable debe pasar casi nada.

Al final debe decir **«Prueba superada»**. Los datos de la prueba quedan aparte, en `~/TFG/datos_wifi/pruebas/`, y no se mezclan con los reales.

Si dice que la red **pide iniciar sesión en una página**, avísale a Claude: las mediciones automáticas fallarían cuando caduque esa sesión.

## 7. Instalar

```
bash wifi_fijo.sh instalar
```

Hace tres cosas:

1. Copia la versión 1.6 de `medir.py` y `monitor.py` a `~/TFG`. La versión anterior queda guardada en `~/TFG/respaldos/`.
2. Copia `wifi_fijo.sh` y `LEEME_WIFI.txt` a `~/TFG`.
3. Activa los temporizadores del Wi-Fi.

Por cable todo sigue igual: la versión 1.6 hace las mismas pruebas que la 1.5.

Desde aquí el equipo mide solo. Los datos Wi-Fi quedan en `~/TFG/datos_wifi/` y se copian a Google Drive junto con los del cable, a las 12:30 y a las 19:30.

## 8. Comprobar que mide

A partir del día siguiente, o una hora después de instalar si estás dentro de una franja:

```
bash ~/TFG/wifi_fijo.sh estado
```

Muestra las próximas ejecuciones, las últimas sesiones por Wi-Fi y la señal del último intervalo. Si una sesión dice «sin ruta por la interfaz Wi-Fi», el adaptador se desconectó de la red.

## Si algo sale mal

- **Volver a dejar solo el cable:** desconecta el Wi-Fi desde el icono de red o quita el adaptador. El cable sigue midiendo normal. Para que no se lancen las mediciones Wi-Fi:
  ```
  systemctl --user disable --now tfg-medicion-wifi.timer tfg-monitoreo-wifi.timer tfg-monitoreo-wifi-reanudar.timer
  ```
- **Volver a la versión 1.5 del kit:** las copias están en `~/TFG/respaldos/kit-<fecha>/`.
- **Para cualquier duda:** copia la salida de `bash wifi_fijo.sh revisar` y pásasela a Claude.

## No uses `visita_wifi.sh` en este equipo

Ese script es para un portátil que visita varios puntos (`GUIA_WIFI.md`). En el equipo fijo sobrescribiría `~/TFG` y chocaría con el monitoreo por cable. Por eso se niega a funcionar si detecta los temporizadores del equipo fijo.
