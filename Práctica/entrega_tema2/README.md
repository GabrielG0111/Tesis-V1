# Entrega de datos al Tema 2 · versión 1 (provisional)

**Fecha de la versión:** 28/11/2026.
**Estado:** provisional, del **piloto** del componente A (cable). No es la línea base: esta empieza con la campaña del 01 al 19/12/2026. La entrega definitiva queda sujeta al acuerdo con el tutor y con el estudiante del Tema 2 (fecha y términos por confirmar).

## Ventana de medición

- **Periodo:** del 24/11/2026 a las 09:00 al 27/11/2026 a las 19:00 (hora de Ecuador), en días hábiles. Franjas de 07:00 a 12:00 y de 14:00 a 19:00.
- **Sesiones:** 46 sesiones automáticas, todas completas; 15 de ellas con iperf3.
- **Monitoreo:** unas 34 h, una sonda por segundo y por destino, en 10 bloques. Hubo tres cortes de energía, y los bloques afectados se cuentan con su duración real.
- **Acceso:** solo el cable del equipo fijo (1 Gbit/s, dúplex completo, MTU de 1500 B). Los datos del acceso inalámbrico empiezan el 30/11/2026.

## Archivos

| Archivo | Contenido |
|---|---|
| `piloto_v1_retardo_perdida.csv` | Una fila por destino, a partir del monitoreo continuo: sondas, RTT medio, mediano, p95, p99,9 y mínimo; IPDV (p99,9 menos el mínimo); jitter entre sondas consecutivas; pérdida; y límite superior de la pérdida al 95 % (Clopper-Pearson). |
| `piloto_v1_capacidad.csv` | Goodput de iperf3 por tipo de prueba y sentido (mediana, mínimo y máximo), eficiencia TCP, retardo por búfer y RTT base; jitter y pérdida del flujo UDP. |
| `piloto_v1_aportes.csv` | Aporte aproximado de cada segmento de la ruta al RTT medio. |

Los CSV usan codificación UTF-8, punto decimal y los códigos de la tesis (GW, DNS-A, DNS-B, DNS-C, SGA-I, LMS, SRV-IPERF3). No contienen direcciones internas. El significado de cada variable está en el diccionario de datos del Capítulo II.

## Cómo se calcularon

- **Sondas excluidas:** las emitidas a ±5 s de cualquier prueba iperf3 (criterio CV-8), unas 17 500 por todos los destinos juntos. Del SGA-I se excluye además el tramo del 24/11 a las 11:00 al 25/11 a las 13:41, en que se midió por una dirección pública que no responde al ping.
- **Pérdidas:** una sonda sin respuesta cuenta siempre como perdida. La pérdida se concentra en cortes de red simultáneos: el 25/11 a las 17:56 (41 s) y el 26/11 a las 10:37 (33 s), hacia DNS-C y SGA-I; y el 27/11 entre las 10:53 y las 11:23 (hasta 165 s), hacia DNS-C, SGA-I y los destinos externos. La puerta de enlace, DNS-A y DNS-B no perdieron sondas en esos cortes.
- **Goodput:** las pruebas TCP duran 30 s y descartan los 2 primeros. El servidor UDP está en Miami: sus valores describen una ruta internacional y no se comparan con los de TCP.

## Qué destino representa el campus

Se recomienda usar **DNS-A y DNS-B** (RTT medio de 0,32 ms, IPDV de 0,6 ms) como retardo del campus:

- **Puerta de enlace (GW):** su RTT medio (0,46 ms) y su IPDV (18 ms) son mayores que los de DNS-A y DNS-B, aunque está más cerca. Probablemente se debe a que el equipo responde al ping con prioridad baja. Representa el acceso, no el campus.
- **Segmento del SGA (DNS-C y SGA-I):** tiene más retardo (unos 5 ms de media) y cortes propios. No representa al resto de la red interna; se informa aparte.

## Diferencia con los datos del 26/11/2026

El 26/11 se pasaron al Tema 2 valores de una ventana más corta del piloto: goodput de 131 Mbit/s de bajada (6 pruebas) y 91 Mbit/s de subida (9 pruebas), RTT₅₀ de 3,1 ms y J de 2,8 ms. Esta versión 1 los **sustituye**:

- **Goodput:** con todo el piloto, 128,6 Mbit/s de bajada (12 pruebas) y 85,3 Mbit/s de subida (15 pruebas). Son las mismas cifras de la presentación y del Capítulo III.
- **RTT de 3,1 ms:** corresponde al segmento del SGA, que no representa el campus (ver arriba).

## Próximas versiones

- **Versión 2:** añadirá el acceso inalámbrico (componente B) y el aporte del tramo inalámbrico, cuando haya datos de la campaña.
- **Versión definitiva:** se entregará con la línea base de la campaña, en la fecha que se acuerde. Tiene que ser compatible con el cronograma del Tema 2.
