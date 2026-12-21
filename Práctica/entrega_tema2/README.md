# Entrega de datos al Tema 2 · versión 3 (entrega parcial)

**Fecha de la versión:** 21/12/2026, con datos hasta el 18/12/2026 a las 19:30. Se entrega el **26/12/2026**.
**Estado:** primera parte de la entrega (Capítulo II, Sección «Gestión de los datos y entrega al trabajo complementario»). El **componente A (cable) queda cerrado**: su línea base son los días con clases del 01 al 22/12, y el 21 y el 22/12 no hubo clases, así que termina en la práctica el 18/12. El **componente B (Wi-Fi)** llega hasta el 18/12 e incluye la prueba de control del portátil; la segunda parte lo completa con las visitas del 04 al 07/01/2027.

Esta versión **sustituye** a la versión 2 (`campana_v2_*.csv`, datos hasta el 16/12). Las versiones 1 (piloto) y 2 se conservan solo como referencia.

## Qué usar del Wi-Fi

El Tema 2 usa del componente B **solo el aporte agregado del acceso inalámbrico** (`campana_v3_aportes.csv`, última fila). Las tablas por visita (`campana_v3_wifi_por_visita.csv`) son información de contexto y no forman parte de los insumos; la segunda parte de la entrega no cambia, por tanto, lo que el Tema 2 ya puede parametrizar.

## Ventana de medición

- **Cable (componente A):** 10 días con datos, 111 sesiones (20 con iperf3, a las 10:00 y a las 17:00) y 91,1 h de monitoreo válido, a una sonda por segundo y por destino. Franjas de 07:00 a 12:00 y de 14:00 a 19:00. No hay datos del 03/12 a las 15:05 al 10/12 a las 12:00, porque el equipo estuvo desconectado y apagado.
- **Wi-Fi (componente B):** 20 visitas de 30 min a tres puntos, 16 de ellas válidas, y la prueba de control del 17/12.

## Archivos

| Archivo | Contenido |
|---|---|
| `campana_v3_retardo_perdida.csv` | Una fila por destino, por cable: sondas, RTT medio, mediano, p95, p99,9 y mínimo; IPDV (p99,9 menos el mínimo); jitter entre sondas consecutivas; pérdida; y límite superior de la pérdida al 95 % (Clopper-Pearson). |
| `campana_v3_capacidad.csv` | Goodput por prueba y sentido (mediana, mínimo y máximo), eficiencia TCP, retardo por búfer y RTT base; jitter y pérdida del flujo UDP. |
| `campana_v3_aportes.csv` | Aporte aproximado de cada segmento de la ruta al RTT, incluido el acceso inalámbrico. |
| `campana_v3_wifi_por_visita.csv` | Contexto. Una fila por visita: fecha, punto, franja, validez y motivo, banda, RSSI, MCS, tasa nominal, goodput y RTT, IPDV y pérdida hacia la puerta de enlace. Usa solo las filas con `valida = si`. |
| `campana_v3_wifi_vs_cable.csv` | **Cambia:** solo la puerta de enlace. RTT mediano por Wi-Fi y por cable a la misma hora y aporte del Wi-Fi (mediana, mínimo y máximo entre visitas válidas). |
| `campana_v3_control.csv` | **Nuevo.** Prueba de control del 17/12: el portátil frente al equipo fijo en la misma ventana, por destino; parte `cable` (portátil por cable) y parte `wifi` (portátil junto a un punto de acceso). |

Los CSV usan codificación UTF-8, punto decimal y los códigos de la tesis. No contienen direcciones internas. Se generan con `Práctica/analisis/entrega_tema2.py` (después de `analizar.py`).

## Qué valores usar

- **Retardo del campus:** DNS-B y DNS-D, con un RTT medio de 0,32 y 0,35 ms. La puerta de enlace (0,36 ms de media, IPDV de 17,8 ms) representa el acceso, no el campus: probablemente responde al ping con prioridad baja.
- **Segmento del SGA (DNS-C y SGA-I):** unos 4,5 ms de media y cortes propios. No representa al resto de la red interna.
- **Capacidad hacia el exterior:** 110,1 Mbit/s en bajada y 73,2 en subida (mediana de 18 pruebas por sentido), frente a un acceso de 1 Gbit/s.
- **Acceso inalámbrico:** 10,2 ms de aporte mediano hacia la puerta de enlace (de 4,6 a 25,8 ms según la visita). La prueba de control descarta que lo cause el portátil: por cable mide +0,07 ms frente al equipo fijo. No separa, en cambio, el adaptador USB de la red inalámbrica; en enero se repite con un teléfono.

## Cuidados

- **Aporte del Wi-Fi por destino:** usa solo el de la puerta de enlace. Por Wi-Fi, las respuestas de varios destinos llegan agrupadas, y su aporte depende del orden en que el monitoreo envía las sondas, no del segmento. Por eso esta versión ya no los incluye.
- **Pérdida de DNS-B (0,72 %) y DNS-C (2,68 %):** incluye la caída de esos dos servidores el 16/12 en la tarde. Para la pérdida del campus, usa DNS-D o la puerta de enlace.
- **1.1.1.1 aparece en dos filas:** el 15/12 cambió su ruta externa y el RTT medio pasó de 9 a 74 ms. Son rutas distintas: no las promedies.
- **Pérdida hacia el SGA y los externos:** se concentra en cortes (27 cortes simultáneos, 874 s en total). No es una pérdida aleatoria uniforme; conviene modelarla como indisponibilidad y no como una tasa constante.
- **Sondas excluidas:** las emitidas a ±5 s de cualquier prueba iperf3. Una sonda sin respuesta cuenta siempre como perdida.
- **UDP:** el servidor está en Chile y dejó de iniciar pruebas el 17/12. Sus valores describen una ruta internacional, no se comparan con los de TCP y no hay UDP en las visitas de enero.

## Segunda parte

Al terminar las visitas del 04 al 07/01/2027 se entrega la versión definitiva del componente B: todas las visitas y, si se hace, el control con el teléfono. El componente A no cambia.
