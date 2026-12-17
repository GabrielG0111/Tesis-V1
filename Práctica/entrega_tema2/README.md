# Entrega de datos al Tema 2 · versión 2 (provisional)

**Fecha de la versión:** 17/12/2026, con datos hasta el 16/12/2026 a las 19:30.
**Estado:** provisional. Son datos de la **campaña** (01 al 22/12/2026), que sigue en curso. La versión definitiva se propone para el 26/12/2026 y queda sujeta al acuerdo con el tutor y con el estudiante del Tema 2.

Esta versión **sustituye** a la versión 1 (`piloto_v1_*.csv`, del piloto del 24 al 27/11), que se conserva solo como referencia.

## Ventana de medición

- **Cable (componente A):** 8 días con datos, 87 sesiones (14 con iperf3 válido a las 10:00 y a las 17:00) y 71 h de monitoreo válido, a una sonda por segundo y por destino. Franjas de 07:00 a 12:00 y de 14:00 a 19:00. No hay datos del 03/12 a las 15:05 al 10/12 a las 12:00, porque el equipo estuvo desconectado y apagado.
- **Wi-Fi (componente B):** 12 visitas de 30 min a tres puntos, 9 de ellas válidas.

## Archivos

| Archivo | Contenido |
|---|---|
| `campana_v2_retardo_perdida.csv` | Una fila por destino, por cable: sondas, RTT medio, mediano, p95, p99,9 y mínimo; IPDV (p99,9 menos el mínimo); jitter entre sondas consecutivas; pérdida; y límite superior de la pérdida al 95 % (Clopper-Pearson). |
| `campana_v2_capacidad.csv` | Goodput por prueba y sentido (mediana, mínimo y máximo), eficiencia TCP, retardo por búfer y RTT base; jitter y pérdida del flujo UDP. |
| `campana_v2_aportes.csv` | Aporte aproximado de cada segmento de la ruta al RTT. **Nuevo:** el acceso inalámbrico. |
| `campana_v2_wifi_por_visita.csv` | **Nuevo.** Una fila por visita: fecha, punto, franja, validez y motivo, banda, RSSI, MCS, goodput y RTT, IPDV y pérdida hacia la puerta de enlace. Usa solo las filas con `valida = si`. |
| `campana_v2_wifi_vs_cable.csv` | **Nuevo.** Por destino, el RTT mediano por Wi-Fi y por cable a la misma hora, y el aporte del Wi-Fi (mediana, mínimo y máximo entre visitas válidas). |

Los CSV usan codificación UTF-8, punto decimal y los códigos de la tesis. No contienen direcciones internas. Se generan con `Práctica/analisis/entrega_tema2.py`.

## Qué valores usar

- **Retardo del campus:** DNS-B y DNS-D, con un RTT medio de 0,31 y 0,36 ms. La puerta de enlace (0,37 ms de media, IPDV de 17,8 ms) representa el acceso, no el campus: probablemente responde al ping con prioridad baja.
- **Segmento del SGA (DNS-C y SGA-I):** unos 4,5 ms de media y cortes propios. No representa al resto de la red interna.
- **Acceso inalámbrico:** 12,2 ms de mediana hacia la puerta de enlace (de 7,4 a 25,8 ms según la visita). Es **provisional**: una prueba de control, prevista para el 17/12, mide cuánto de ese retardo pone el propio portátil.

## Cuidados

- **Pérdida de DNS-B (0,92 %) y DNS-C (3,37 %):** incluye la caída de esos dos servidores el 16/12 en la tarde. Sin ella, son 0,00 % y 0,40 %. Para la pérdida del campus, usa DNS-D o la puerta de enlace.
- **1.1.1.1 aparece en dos filas:** el 15/12 cambió su ruta externa y el RTT medio pasó de 9 a 72 ms. Son rutas distintas: no las promedies.
- **Pérdida hacia el SGA y los externos:** se concentra en cortes (24 cortes simultáneos, 806 s en total). No es una pérdida aleatoria uniforme; conviene modelarla como indisponibilidad y no como una tasa constante.
- **Sondas excluidas:** las emitidas a ±5 s de cualquier prueba iperf3. Una sonda sin respuesta cuenta siempre como perdida.
- **UDP:** el servidor está en Chile. Sus valores describen una ruta internacional y no se comparan con los de TCP.

## Próxima versión

La versión definitiva llevará la campaña completa (hasta el 22/12), todas las visitas y el resultado de la prueba de control.
