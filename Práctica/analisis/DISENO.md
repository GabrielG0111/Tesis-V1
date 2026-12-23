# Diseño del análisis de datos (Capítulo III y dashboard)

Aprobado por Gabriel el 11/12/2026, con tres ajustes:
- la campaña se extiende hasta el **22/12/2026**, por los días perdidos del 03 al 10/12, y después empiezan las vacaciones;
- el dashboard y la publicación de la presentación quedan para cuando la tesis esté completa;
- por ahora, el foco es el escrito de la tesis, las recomendaciones de la predefensa y las pruebas que faltan.

## Para qué

El Capítulo III tiene escrito el piloto, pero le faltan «Pruebas y Validación» y «Resultados» de la campaña. Hay tres revisiones que piden lo mismo con distintas palabras:

- **Profesor de Integración Curricular (clase del 11/12):** procesar los datos y dar un diagnóstico de la red, con estadística, tendencias, patrones y anomalías por hora, tomando en cuenta el horario de la universidad. Mostrarlo en un dashboard, porque es más visual para el tribunal. Analizar con Python y Claude Code, no subiendo los datos a un chat. También sugirió que la red de Quito podría salir a internet por Ambato a través de una VPN.
- **Christina (predefensa):** la matriz de hallazgos.
- **Juan Pabón (predefensa):** saber si la degradación viene del equipo o de internet, y qué equipos son.

La herramienta se corre hoy con los datos que hay y se vuelve a correr cuando termine la campaña, sin rehacer nada a mano. Así las cifras de la tesis, del dashboard y de la presentación salen siempre de la misma fuente.

## Objetivos

1. Un solo comando que lea los datos de `~/TFG-mediciones` (cable) y `~/TFG-wifi-laptop` (visitas), aplique las exclusiones y los criterios de validez, y produzca:
   - las tablas y figuras de «Pruebas y Validación» y «Resultados» del Capítulo III;
   - la matriz de hallazgos según la NIST SP 800-30, como está definida en el Capítulo II;
   - un dashboard en HTML que funcione sin internet.
2. Implementar exactamente el análisis que el Capítulo II ya define: línea base robusta, perfil por hora, veredicto de tres valores frente a la Y.1541, fases del servicio web, aporte del acceso inalámbrico, contraste con IEEE 802.11, correlación de Spearman con Holm y matriz de hallazgos.
3. Agregar lo que pidió el profesor: tendencias y patrones por hora y día, y anomalías (cortes y minutos atípicos), leídos contra el horario institucional.
4. Revisar con los datos de mtr la hipótesis de que la salida a internet y el SGA pasan por un enlace común, quizá la VPN a Ambato.

## Fuera del alcance

- **La composición del tráfico de otros usuarios** (aplicaciones, videojuegos, minería). Solo se captura el tráfico del propio equipo, y la composición agregada está excluida en el Capítulo I.
- **PyTorch o modelos de aprendizaje profundo.** No aportan a este análisis ni están justificados en el Capítulo II.
- **Imputar o rellenar pérdidas.** Un `rtt_ms` vacío es una sonda perdida.

## No debe pasar (aunque técnicamente funcione)

- Que una IP interna, un BSSID o un nombre de red real aparezca en algo que se versiona o se publica.
- Que la desconexión del cable del 03/12, el tramo falso del SGA o los bloques con corte de luz cuenten como cortes de la red.
- Que la tesis y el dashboard muestren cifras distintas.

## Restricciones

- **Los datos no entran al repositorio.** Solo se versionan el código y los resultados procesados con códigos (GW, DNS-A a DNS-D, SGA-I, SGA-P, SGA-P2 y los nombres públicos). La tabla que relaciona cada IP con su código vive fuera del repositorio, junto a los datos.
- **Exclusiones y precauciones** de la sección «Precauciones para el análisis» del `CLAUDE.md`:
  - el piloto (24 al 30/11) va aparte de la línea base, que empieza el 01/12;
  - el SGA del 24/11 a las 11:00 al 25/11 a las 13:41;
  - los cortes de luz, ponderando por la duración real de cada bloque;
  - el cable desconectado desde el 03/12 a las 15:05:13;
  - DNS-A y DNS-D son series separadas;
  - el UDP de Miami y el de Chile se separan por `iperf3.servidor`, y las filas UDP con error del 27/11 al 01/12 no cuentan;
  - el aviso de tráfico ajeno de las versiones 1.3 y 1.4 es falso;
  - los cortes reales de la red sí se conservan.
- **Reproducible:** el comando regenera todo desde las salidas originales y no las modifica.
- **El dashboard funciona sin internet**, en un solo archivo.

## Enfoques considerados

| Enfoque | Ventaja | Desventaja |
|---|---|---|
| **A. Análisis en Python primero y texto después (elegido)** | Las cifras se regeneran; la tesis, el dashboard y la presentación coinciden; sirve para el cable y para el Wi-Fi a medida que llegan las visitas | Más trabajo al inicio |
| B. Escribir ya el texto con un análisis rápido | Avance visible hoy | Todo se rehace a mano al final, y no deja dashboard |
| C. Esperar al fin de la campaña | No hay trabajo que rehacer | El análisis queda apretado para fin de mes, y no hay nada que mostrar al tutor ahora |

Gabriel eligió la A el 11/12/2026.

## Diseño

### Dónde queda cada cosa

| Ruta | Qué es | ¿Se versiona? |
|---|---|---|
| `Práctica/analisis/` | Código del análisis (`analizar.py` y sus módulos), `requirements.txt` y este documento | Sí |
| `Práctica/analisis/.venv/` | Entorno de Python | No (`.gitignore`) |
| `~/TFG-mediciones/codigos.toml` | IP real → código. Se arma una vez a partir de `configuracion.toml` y del `CLAUDE.md` | No, está fuera del repositorio |
| `Escrito/Capítulos/resultados/` | Tablas en LaTeX (`.tex`) y datos en CSV para las figuras, que dibuja `pgfplots` | Sí: el `main.pdf` compila sin correr el análisis |
| `Presentación/web/dashboard/index.html` | Dashboard en un solo archivo. Va dentro de la carpeta de la presentación para que viaje con ella en la USB, y la presentación lo enlaza | Sí |
| `Práctica/analisis/salidas/` | Resúmenes intermedios en CSV, con códigos | Sí |

### Etapas del análisis

1. **Carga y limpieza:**
   - lee los CSV del cable y de las visitas;
   - convierte las horas a la zona de Quito;
   - aplica las exclusiones de la lista anterior;
   - reemplaza IPs por códigos.

   Una verificación final falla si alguna salida contiene una IPv4 privada, un BSSID o el nombre real de una red.
2. **Validez («Pruebas y Validación»):**
   - sesiones e intervalos programados frente a ejecutados, por componente, franja y día;
   - activación de cada criterio CV-1 a CV-8, con su motivo;
   - cobertura del monitoreo, en horas medidas frente a programadas, separando los cortes de luz y la desconexión del 03/12;
   - verificación de la trazabilidad: reloj sincronizado y versión de los scripts.
3. **Línea base y perfil por hora:** por destino, en el monitoreo y en las sesiones:
   - mediana, rango intercuartílico y percentiles 95 y 99,9 del RTT;
   - IPDV y pérdida;
   - goodput por sentido, con su coeficiente de variación entre días.

   El perfil por hora del día y por día de la semana se lee contra el horario institucional (clases y laboratorios de 7 a 19 h, administrativos de 8 a 17:30).
4. **Contraste con la Y.1541:** por bloque de monitoreo y destino, con el veredicto de tres valores del Capítulo II:
   - **retardo:** RTT medio frente al IPTD y al doble del IPTD;
   - **variación del retardo:** percentil 99,9 menos el mínimo del RTT, frente al IPDV y al doble del IPDV;
   - **pérdida:** cota superior de la Ecuación `eq:iplr`, frente a 1×10⁻³;
   - **clases:** de la 0 a la 4, según el servicio.
5. **Disponibilidad y anomalías:**
   - **cortes:** rachas de 3 o más sondas perdidas, con su duración, los destinos afectados y la hora;
   - **minutos atípicos:** la mediana del RTT por minuto se compara con la de su misma hora en los demás días, con una desviación robusta (z basado en la MAD) mayor que 3,5. Cada anomalía se etiqueta como dentro o fuera del horario de uso.
6. **Fases del servicio web:** DNS, TCP, TLS, espera y transferencia por servicio (SGA por cada IP, Canvas, YouTube, etc.), con la verificación TLS.
7. **Ruta (mtr)** (hecho el 21/12/2026 en `analisis/rutas.py`; ver la Sección «Análisis de la ruta» del Capítulo III):
   - saltos y RTT acumulado hacia cada destino;
   - salto en el que aparece el aumento de retardo que comparten el SGA y los destinos externos;
   - coincidencia de los cortes con ese tramo.

   El resultado se informa como hipótesis («compatible con un enlace común…»), salvo que TI lo confirme.
8. **Acceso inalámbrico (componente B):**
   - por visita: RSSI, MCS, tasa nominal, goodput, RTT y pérdida del monitoreo;
   - el aporte del Wi-Fi, como la mediana de las diferencias frente al cable en el mismo intervalo y hacia el mismo destino;
   - el contraste con IEEE 802.11: goodput como fracción de la tasa nominal del MCS;
   - la correlación de Spearman con Holm. Con los reintentos sin dato, quedan 10 pares en vez de 15; se calcula solo cuando haya visitas suficientes y, mientras tanto, se informa como «pendiente».
9. **Capturas (después):** disección con `tshark`:
   - DHCP, DNS, saludo TCP, TLS y QUIC;
   - retransmisiones, reordenamiento y limitación por ventana.

   **Hecho el 19/12** en `disecar.py` y `analisis/capturas.py`. Usa el tshark del sistema o el extraído sin sudo en `~/.local/opt/tshark`, que lee las capturas donde están.
10. **Matriz de hallazgos:** cada condición desfavorable se valora así:
    - **probabilidad:** proporción de sesiones o intervalos en que aparece, con los cortes del Capítulo II (menos del 5 %, del 5 al 20 %, del 20 al 50 %, del 50 al 80 % y más del 80 %);
    - **impacto:** escala de cinco niveles del Capítulo II;
    - **criticidad:** según la Figura `fig:matriz_riesgo`;
    - cada hallazgo lleva su evidencia y una recomendación para el área de infraestructura.

    Hallazgos candidatos ya vistos:
    - cortes más allá del gateway;
    - pérdida externa mayor al 0,1 %;
    - posible limitador cerca de 128 Mbit/s;
    - segmento del SGA más lento;
    - certificado de YouTube que falla con curl;
    - RTT y goodput del Wi-Fi muy por debajo del cable (pendiente de descartar que lo cause el portátil).

### Dashboard

Un solo HTML con los gráficos interactivos incrustados, sin internet, con la paleta de la presentación (morado `#5B2D8E`, naranja `#B5520F`). Lleva una fecha de corte visible y la etiqueta «preliminar» mientras la campaña siga abierta.

Según Gabriel, el dashboard sirve tanto para la tesis como para la presentación. En la tesis, sus gráficos principales aparecen como figuras fijas, que salen de los mismos CSV. En la presentación, se abre desde un enlace y funciona sin internet desde la USB. Se publica en Vercel, junto con la presentación, solo cuando Gabriel lo pida.

| Sección | Qué muestra |
|---|---|
| Resumen | Días medidos, sesiones válidas, horas de monitoreo, visitas Wi-Fi y veredicto general |
| Perfil por hora | RTT, pérdida y goodput por hora, con selector de destino, y las horas de uso sombreadas |
| Cortes y anomalías | Línea de tiempo de cada día con los cortes y los minutos atípicos |
| Y.1541 | Semáforo por destino y clase: cumple, no concluyente o no cumple |
| Servicios web | Barras apiladas con las fases DNS, TCP, TLS, espera y transferencia |
| Ruta | Saltos y RTT hacia el SGA y hacia los destinos externos, con la hipótesis del enlace común |
| Wi-Fi | Visitas por punto, comparación con el cable y RSSI frente a goodput |
| Matriz de hallazgos | Probabilidad × impacto, con el detalle de cada hallazgo |

### Texto del Capítulo III

- **«Pruebas y Validación»:** se reemplaza el `\porcompletar` con la etapa 2. Se aclara que la validación es de los datos y del instrumento, no de un sistema simulado, y se registran los incidentes: la desconexión del 03/12 y el tramo sin datos del 04 al 10/12.
- **«Resultados de la campaña»:** se escribe con subsecciones por etapa (línea base y perfil horario, Y.1541, disponibilidad y anomalías, servicios web, ruta, acceso inalámbrico y matriz de hallazgos preliminar). Lleva la fecha de corte de los datos y se actualiza al correr de nuevo.
- **Primera visita** (Capítulo III, piloto B) y **Tabla 7** (reintentos), con los datos de la visita del 01/12.
- **Lo que no cambia:** el piloto conserva su sección propia.

### Cómo se corre

```
cd "Práctica/analisis"
.venv/bin/python analizar.py            # todo
.venv/bin/python analizar.py --hasta 2026-12-19
```

**Añadido el 23/12/2026 (octava revisión, A1).** La correlación es exploratoria y se calcula también sin las diferencias entre lugares: cada valor menos la mediana de su lugar, Spearman sobre esas desviaciones y valor *p* por permutación dentro de cada lugar (10 000, semilla 20261223), con Holm sobre los diez pares (`correlacion.centrada_por_lugar`). Se fijó con los resultados de diciembre ya conocidos, pero antes de las visitas de enero, a las que se aplica sin cambios.

**Recálculo de una sola orden (octava revisión, M2).** `recalcular.sh` ejecuta las pruebas, `analizar.py`, `disecar.py`, `cifras_presentacion.py`, la entrega al Tema 2 (solo con `--entrega N`, sin sobrescribir una versión existente), la compilación de la tesis, el PDF de la presentación y la revisión de privacidad. No hace commit ni push.

## Orden de entrega

El tutor revisa el avance la noche del 11/12 y no especificó qué espera, así que la primera fase prioriza el texto del capítulo con datos reales. La campaña termina el 22/12.

| Fase | Cuándo | Qué incluye |
|---|---|---|
| 1 | 11/12, para la revisión de esa noche | Entorno; etapas 1 a 5 con el cable del 01/12 al 11/12, más la primera visita; texto de «Pruebas y Validación» con los incidentes; «Resultados de la campaña» parcial (línea base, perfil por hora, Y.1541, cortes); matriz de hallazgos preliminar; primera visita y Tabla 7; campaña hasta el 22/12 en los Capítulos II y III y en la Figura 11 |
| 2 | Del 12/12 al 22/12 | Recomendaciones de la predefensa en los Capítulos I y II, que es un frente aparte. Etapas 6 y 7 (servicios web y ruta, con la hipótesis de la VPN), y la etapa 8 a medida que lleguen las visitas. Nueva corrida del análisis cada pocos días |
| 3 | Desde el 23/12 | Etapa 9 (capturas), correlación de Spearman, corrida final con corte al 22/12 y Capítulo IV |
| 4 | Con la tesis completa | Dashboard y presentación (actualización y publicación en Vercel, si Gabriel lo pide) |

## Decisiones mías (Gabriel puede corregirlas)

- **Python:** pandas, NumPy y SciPy para el análisis, y Plotly para el dashboard, en un entorno propio con `uv`.
- **Figuras de la tesis:** las dibuja `pgfplots` desde CSV, para que tengan la misma letra y el mismo estilo que las figuras TikZ actuales.
- **Anomalías:** con la desviación robusta y las rachas de pérdida, que se justifican con la estadística del Capítulo II. Gabriel confirmó que la «IA» del profesor es una sugerencia, no un requisito, así que no hay aprendizaje automático.
- **Línea base:** solo con la campaña (desde el 01/12). El piloto queda como referencia en su sección.
- **Capturas:** en una segunda fase, cuando `tshark` esté instalado.

## Lo que queda para la implementación

- La lista exacta de servicios web y sus categorías: sale de `web.csv`.
- Las clases de la Y.1541 que corresponden a cada destino: las define el Capítulo II.
- El detalle visual de cada gráfico, siguiendo la skill de visualización de datos.
- Cómo se redondean las cifras en las tablas: el mismo criterio que las tablas del piloto.
