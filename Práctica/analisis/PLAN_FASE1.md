# Fase 1 del análisis: plan de implementación

> **Para agentes:** usa superpowers:executing-plans (o superpowers:subagent-driven-development) para ejecutar este plan tarea por tarea. Los pasos usan casillas (`- [ ]`) para el seguimiento.

**Objetivo:** que un solo comando produzca, desde los datos reales, las cifras, tablas y figuras de «Pruebas y Validación» y de «Resultados de la campaña» (parcial al 11/12/2026) del Capítulo III. Después se escribe ese texto para la revisión del tutor de esta noche.

**Arquitectura:**
- Un paquete de Python pequeño en `Práctica/analisis/analisis/`, con un módulo por etapa del diseño. Las funciones de cálculo son puras y tienen pruebas con datos sintéticos.
- `analizar.py` lee los CSV, aplica exclusiones y códigos, calcula y escribe en `Escrito/Capítulos/resultados/`:
  - tablas LaTeX con el estilo de las del piloto;
  - CSV para pgfplots;
  - `cifras.tex`, con macros `\newcommand` que el texto usa para que las cifras se actualicen solas.
- Una verificación de privacidad recorre todo lo escrito y falla si encuentra una IP, un MAC o un nombre real.

**Tecnología:** Python 3.12 en un entorno de `uv` (`~/.local/opt/uv/uv`), pandas, NumPy, SciPy (`scipy.stats.beta` para Clopper-Pearson), pytest; LaTeX con pgfplots.

**Diseño:** `Práctica/analisis/DISENO.md`

## Restricciones globales

- **Lugar de los datos:** se leen de `~/TFG-mediciones/datos` (cable) y `~/TFG-wifi-laptop/datos` (portátil), y nunca se escriben ni se copian al repositorio.
- **Códigos:** la relación IP o nombre → código está en `~/TFG-mediciones/codigos.toml`, fuera del repositorio. Las salidas usan solo códigos:
  - red: `GW`, `DNS-A`, `DNS-B`, `DNS-C`, `DNS-D` (las IP reales solo están en `codigos.toml`);
  - Wi-Fi: `GW-W` (gateway Wi-Fi) y `DNS-E` (el resolutor que solo aparece en el Wi-Fi);
  - servicios: `SGA-I` (el SGA por su IP fija), `LMS` (la plataforma de aprendizaje), `WEB-I` (el sitio web institucional), `IPERF` (el servidor iperf3 público), `1.1.1.1`, `8.8.8.8`.
- **Línea base:** del **01/12/2026 00:00** en adelante, hasta `--hasta`. Hoy, `2026-12-11T12:30-05:00`. El fin de campaña es el **22/12/2026**.
- **Exclusiones**, cada una registrada con su motivo:
  - `piloto`: antes del 01/12;
  - `sga_ip_publica`: SGA-I del `2026-11-24T11:00` al `2026-11-25T13:41`;
  - `cable_desconectado`: todos los destinos del `2026-12-03T15:05:13` al `2026-12-03T18:59:59`;
  - `cv8_iperf3`: sondas a ±5 s de cualquier prueba iperf3 del cable o del portátil;
  - las filas mal formadas (sin `destino` o sin `tipo_destino`) se descartan.
- **Pérdidas:** un `rtt_ms` vacío es una sonda perdida y nunca se imputa.
- **Series separadas:** DNS-A y DNS-D no se unen.
- **Y.1541, clases 0 y 1:** IPTD de 100 ms, IPDV de 50 ms e IPLR de 1×10⁻³. Las reglas del veredicto son:
  - cumple si el RTT medio, la IPDV (percentil 99,9 − mínimo) o la cota superior de Clopper-Pearson al 95 % no superan el objetivo;
  - no cumple si superan el doble (para la pérdida, con la cota inferior);
  - no concluyente en los demás casos.
- **Matriz NIST** (filas de probabilidad de muy baja a muy alta; columnas de impacto de muy bajo a muy alto):
  - muy baja: `1,1,1,2,2`;
  - baja: `1,2,2,2,3`;
  - moderada: `1,2,3,3,4`;
  - alta: `1,2,3,4,5`;
  - muy alta: `1,2,3,4,5`.

  Los niveles son 1 = Muy bajo, 2 = Bajo, 3 = Moderado, 4 = Alto y 5 = Muy alto. Los cortes de probabilidad son <5 %, 5–20 %, 20–50 %, 50–80 % y >80 %.
- **Formato:** números con coma decimal en todas las salidas para LaTeX.
- **Git:** sin líneas de coautoría en los commits (`CLAUDE.md`). Hacer commit solo cuando Gabriel lo pida, y preguntar antes de hacer push.

## Casos a vigilar en la revisión

1. **Filas mal formadas** en el CSV de monitoreo (una sin destino en `monitoreo_bloques.csv`): se descartan sin romper la carga. Prueba en la Tarea 1.
2. **Una racha de pérdida que cruza el cambio de bloque** (12:00/14:00) o el fin del archivo: se cierra en la última sonda perdida, sin unirla a la franja siguiente. Prueba en la Tarea 4.
3. **Un destino sin sondas en un bloque**, como DNS-A después del 30/11 o DNS-D antes del 01/12: no aparece con pérdida del 100 % ni con división por cero. Prueba en la Tarea 3.
4. **Horas en distintas zonas** (`inicio_utc` frente a `inicio_local`, o horas con milisegundos): todo se lleva a America/Guayaquil antes de comparar con los límites de las exclusiones. Prueba en la Tarea 1.
5. **Fuga de datos en una salida**, como una IP que quedó en el texto de una advertencia: la verificación de privacidad la detecta. Prueba en la Tarea 1.

---

### Tarea 1: entorno, carga, exclusiones y privacidad

**Archivos:**
- Crear: `Práctica/analisis/requirements.txt` (pandas, numpy, scipy, pytest), `Práctica/analisis/.gitignore` (`.venv/`, `__pycache__/`), `Práctica/analisis/analisis/__init__.py`, `Práctica/analisis/analisis/cargar.py` y `Práctica/analisis/analisis/privacidad.py`
- Crear, fuera del repositorio: `~/TFG-mediciones/codigos.toml`, con las relaciones de las restricciones globales
- Prueba: `Práctica/analisis/pruebas/test_cargar.py` y `Práctica/analisis/pruebas/test_privacidad.py`

**Interfaces que produce:**
- `cargar_codigos(ruta: Path) -> dict[str, str]`
- `cargar_monitoreo(datos: Path, codigos: dict) -> pd.DataFrame`, con las columnas `hora` (datetime con zona America/Guayaquil), `bloque_id`, `destino` (código), `tipo_destino` y `rtt_ms` (float; NaN = perdida)
- `cargar_sesiones(datos: Path) -> pd.DataFrame`, con las columnas de `sesiones.csv` y además `inicio` (datetime con zona)
- `cargar_iperf3(datos: Path) -> pd.DataFrame`, con `inicio` y `fin` (datetime con zona)
- `aplicar_exclusiones(mon, iperf3_todos: pd.DataFrame, desde, hasta) -> tuple[pd.DataFrame, pd.DataFrame]`, que devuelve `(monitoreo_valido, excluidas)`; `excluidas` tiene una columna `motivo` con los valores de las restricciones
- `buscar_fugas(texto: str) -> list[str]`, que detecta IPv4 (salvo 1.1.1.1 y 8.8.8.8), MAC y los nombres `uti.edu`, `instructure`, `masnet`, `indoamerica.edu`, `estudiantes-`

- [ ] **Paso 1:** crear el entorno.
  Ejecutar: `cd "Práctica/analisis" && ~/.local/opt/uv/uv venv --python 3.12 .venv && ~/.local/opt/uv/uv pip install --python .venv/bin/python -r requirements.txt`
  Esperado: termina sin errores, y `.venv/bin/python -c "import pandas, scipy"` no imprime nada.
- [ ] **Paso 2:** escribir las pruebas que fallan:
  - `test_fila_mal_formada_se_descarta`: un CSV con una fila sin destino da 2 filas, no 3;
  - `test_hora_con_milisegundos_y_zona`: `2026-12-03T15:05:13.989-05:00` queda dentro de `cable_desconectado`;
  - `test_cable_desconectado_excluye_todos_los_destinos`;
  - `test_cv8_excluye_sondas_a_5_s_de_iperf3`: una sonda 4 s después del fin se excluye y una 6 s después se conserva;
  - `test_piloto_excluido_antes_del_01_12`;
  - `test_rtt_vacio_es_nan_no_cero`;
  - `test_fuga_ip_privada`: `buscar_fugas("dns 192.0.2.20")` no está vacía;
  - `test_ip_publica_permitida`: `buscar_fugas("1.1.1.1")` da `[]`;
  - `test_fuga_mac`.
- [ ] **Paso 3:** ejecutar `.venv/bin/python -m pytest pruebas -q`. Esperado: FALLAN, porque los módulos no existen.
- [ ] **Paso 4:** implementar `cargar.py` y `privacidad.py` con las firmas de arriba. Leer con `csv` o `pd.read_csv(on_bad_lines="skip")` y descartar las filas con `destino` o `tipo_destino` vacíos. CV-8 se aplica con `pd.IntervalIndex` o con un barrido ordenado de los intervalos de iperf3, ampliados ±5 s.
- [ ] **Paso 5:** ejecutar `.venv/bin/python -m pytest pruebas -q`. Esperado: todas pasan.

### Tarea 2: validez de la campaña y primera visita

**Archivos:**
- Crear: `Práctica/analisis/analisis/validez.py` y `Práctica/analisis/analisis/visitas.py`
- Prueba: `Práctica/analisis/pruebas/test_validez.py`

**Interfaces:**
- Consume: los cargadores de la Tarea 1.
- Produce:
  - `resumen_sesiones(sesiones, desde, hasta) -> pd.DataFrame`, por día hábil: `programadas` (12, o las que caben antes de `hasta`), `ejecutadas` (`nota == "automatica"`), `con_iperf3_programadas` (2 desde el 02/12; 4 el 01/12) y `con_iperf3_ejecutadas`;
  - `cobertura_monitoreo(mon_crudo, desde, hasta) -> pd.DataFrame`, por día: `horas_programadas` (10 por día hábil, recortadas a `hasta`), `horas_medidas` (segundos con al menos una sonda de algún destino / 3600), `horas_excluidas_cable` y `horas_sin_datos`;
  - `activaciones_cv(sesiones, iperf3, excluidas) -> pd.DataFrame`, con `criterio`, `casos` y `detalle`: CV-4 (pruebas iperf3 con `error`), CV-5 (`ntp_sincronizado != 1`), CV-7 (avisos de tráfico ajeno con versión ≥ 1.5) y CV-8 (sondas excluidas);
  - `resumen_visitas(wifi: Path) -> pd.DataFrame`, por visita: `punto`, `lugar`, `inicio`, `fin`, `duracion_min`, `rssi`, `canal`, `ancho`, `mcs`, `tasa_nominal`, `tx_paquetes`, `tx_reintentos`, `goodput_bajada`, `goodput_subida`, `rtt_gw_mediano`, `rtt_gw_p99` y `perdida_gw_pct`. Sale de `sesiones.csv` (`nota == "visita"`), `wifi.csv`, `iperf3.csv`, `monitoreo_bloques.csv` y `visitas/*/sesion.env`;
  - `comparar_con_cable(visita: pd.Series, mon_valido) -> pd.DataFrame`: mediana del RTT y pérdida del cable hacia GW, DNS-B y DNS-C en la misma ventana de la visita.

- [ ] **Paso 1:** escribir las pruebas que fallan:
  - `test_dias_habiles_sin_datos_cuentan_como_programados`: del 01/12 al 11/12 a las 12:30 son 9 días hábiles y 102 sesiones programadas (8 × 12 + 6);
  - `test_iperf3_programadas_por_dia`: 4 el 01/12 y 2 desde el 02/12;
  - `test_cobertura_separa_cable_desconectado`.
- [ ] **Paso 2:** ejecutar `.venv/bin/python -m pytest pruebas/test_validez.py -q`. Esperado: FALLAN.
- [ ] **Paso 3:** implementar las funciones de arriba.
- [ ] **Paso 4:** ejecutar las pruebas. Esperado: pasan.

### Tarea 3: línea base, perfil por hora y Y.1541

**Archivos:**
- Crear: `Práctica/analisis/analisis/linea_base.py` y `Práctica/analisis/analisis/y1541.py`
- Prueba: `Práctica/analisis/pruebas/test_y1541.py` y `Práctica/analisis/pruebas/test_linea_base.py`

**Interfaces:**
- Produce:
  - `clopper_pearson(k: int, n: int, conf: float = 0.95) -> tuple[float, float]`;
  - `veredicto_umbral(valor: float, objetivo: float) -> str`, que devuelve `"Cumple"`, `"No concluyente"` o `"No cumple"`;
  - `veredicto_perdida(k: int, n: int, objetivo: float = 1e-3) -> str`;
  - `resumen_destino(mon_valido) -> pd.DataFrame`, por destino: `enviadas`, `recibidas`, `rtt_medio`, `rtt_mediano`, `rtt_p95`, `rtt_p999`, `rtt_min`, `ipdv` (p999 − min), `perdida_pct`, `iplr_inf` e `iplr_sup`;
  - `contraste(resumen) -> pd.DataFrame`, con `destino`, `iptd`, `ipdv` e `iplr`;
  - `contraste_por_bloque(mon_valido) -> pd.DataFrame`, con `bloque_id`, `destino`, `iptd`, `ipdv`, `iplr`, `perdida_pct` y `enviadas`;
  - `perfil_horario(mon_valido) -> pd.DataFrame`, con `destino`, `hora` (7 a 18), `rtt_mediano`, `rtt_p95` y `perdida_pct`;
  - `resumen_goodput(iperf3, desde, hasta) -> pd.DataFrame`, para TCP hacia IPERF, solo en las sesiones de las 10 y las 17 h, por `modo` y `sentido`: `n`, `mediana`, `q1`, `q3` y `cv_entre_dias` (desviación de las medianas diarias / su media).

- [ ] **Paso 1:** escribir las pruebas que fallan:
  - `test_clopper_pearson_sin_perdidas`: `clopper_pearson(0, 120000)[1]` ≈ `1 - 0.05**(1/120000)`, con una tolerancia de 1e-7 (Ecuación iplr para una cola; documentar que se usa la cota unilateral de la ecuación de la tesis cuando k = 0);
  - `test_veredicto_umbral`: 80 → Cumple, 150 → No concluyente y 250 → No cumple, con objetivo 100;
  - `test_veredicto_perdida`: k = 0 y n = 100000 → Cumple; k = 300 y n = 100000 → No cumple; k = 150 y n = 100000 → No concluyente;
  - `test_destino_sin_sondas_no_aparece`: un destino con 0 sondas en el periodo no genera fila;
  - `test_ipdv_es_p999_menos_min`.
- [ ] **Paso 2:** ejecutar las pruebas. Esperado: FALLAN.
- [ ] **Paso 3:** implementar. Clopper-Pearson bilateral con `scipy.stats.beta.ppf`. Si k = 0, la cota superior usa la Ecuación `eq:iplr` (`1 - 0.05**(1/n)`), para coincidir con la tabla del piloto.
- [ ] **Paso 4:** ejecutar las pruebas. Esperado: pasan.

### Tarea 4: cortes y minutos atípicos

**Archivos:**
- Crear: `Práctica/analisis/analisis/cortes.py`
- Prueba: `Práctica/analisis/pruebas/test_cortes.py`

**Interfaces:**
- Produce:
  - `rachas_perdidas(serie: pd.DataFrame, minimo: int = 3) -> pd.DataFrame`, que recibe las filas de un destino ordenadas por `hora` y devuelve `inicio`, `fin`, `duracion_s` y `sondas`;
  - `eventos(mon_valido, minimo: int = 3) -> pd.DataFrame`, que une las rachas de distintos destinos que se solapan o están a ≤ 2 s. Devuelve `inicio`, `fin`, `duracion_s`, `destinos` (códigos ordenados y unidos con «, ») y `alcance`. El `alcance` vale:
    - `"incluye GW"` si el gateway está entre los destinos;
    - `"segmento SGA"` si son solo DNS-C o SGA-I;
    - `"SGA y externos"` si incluye el segmento del SGA y al menos un externo;
    - `"solo externos"` si son solo externos;
    - `"otro"` en los demás casos;
  - `minutos_atipicos(mon_valido, umbral: float = 3.5) -> pd.DataFrame`: para cada destino, la mediana del RTT por minuto se compara con las del mismo minuto del día en los demás días, con z = 0,6745·(x − mediana)/MAD. Devuelve `minuto`, `destino`, `rtt_mediano` y `z`.

- [ ] **Paso 1:** escribir las pruebas que fallan:
  - `test_racha_de_3_cuenta_y_de_2_no`;
  - `test_racha_que_termina_en_fin_de_archivo` (caso a vigilar 2);
  - `test_racha_no_une_bloques`: dos rachas separadas por el hueco de 12:00 a 14:00 son dos;
  - `test_evento_sga_y_externos`: rachas solapadas de SGA-I y 1.1.1.1 dan un evento con alcance «SGA y externos»;
  - `test_evento_con_gw`;
  - `test_minuto_atipico_detectado`: un minuto con 10 veces la mediana da z > 3,5.
- [ ] **Paso 2:** ejecutar las pruebas. Esperado: FALLAN.
- [ ] **Paso 3:** implementar. Una racha se corta cuando hay una respuesta o cuando el hueco entre sondas consecutivas supera 5 s.
- [ ] **Paso 4:** ejecutar las pruebas. Esperado: pasan.

### Tarea 5: matriz de hallazgos preliminar

**Archivos:**
- Crear: `Práctica/analisis/analisis/hallazgos.py`
- Prueba: `Práctica/analisis/pruebas/test_hallazgos.py`

**Interfaces:**
- Consume: `contraste_por_bloque`, `eventos`, `resumen_goodput`, `resumen_visitas` y `web.csv` (columna `verificacion_tls` de YouTube).
- Produce:
  - `clase_probabilidad(p: float) -> str`;
  - `criticidad(probabilidad: str, impacto: str) -> str`;
  - `matriz_hallazgos(...) -> pd.DataFrame`, con `codigo`, `hallazgo`, `evidencia`, `probabilidad_pct`, `probabilidad`, `impacto`, `criticidad` y `recomendacion`.

  Los hallazgos y su impacto se fijan en el código, con la escala del Capítulo II:
  - **H1, cortes más allá del gateway:** proporción de bloques con ≥ 1 evento «SGA y externos»; impacto **Muy alto**, porque impide usar el servicio durante el corte;
  - **H2, pérdida hacia los destinos externos por encima de 1×10⁻³:** proporción de bloques en que IPLR da «No cumple» para algún externo; impacto **Alto**, porque excede el objetivo de las clases 0 y 1;
  - **H3, segmento del SGA con más retardo y variación que el resto de la red interna:** proporción de bloques en que el RTT mediano de SGA-I supera 5 veces el de DNS-B; impacto **Bajo**, porque degrada sin exceder objetivos;
  - **H4, falla de la verificación TLS de YouTube con curl:** proporción de intentos con `verificacion_tls != 0`; impacto **Bajo**;
  - **H5, goodput sostenido muy por debajo del acceso de 1 Gbit/s:** proporción de pruebas TCP con goodput < 20 % de 1000 Mbit/s; impacto **Bajo**.

  El Wi-Fi (una sola visita) no entra en la matriz, pero se informa en el texto como «en observación».

- [ ] **Paso 1:** escribir las pruebas que fallan:
  - `test_clases_probabilidad`: 0,04 → Muy baja, 0,05 → Baja, 0,5 → Moderada (límite superior incluido), 0,81 → Muy alta;
  - `test_criticidad_matriz`: (Muy alta, Muy alto) → Muy alto; (Muy baja, Muy alto) → Bajo; (Moderada, Alto) → Moderado.
- [ ] **Paso 2:** ejecutar las pruebas. Esperado: FALLAN.
- [ ] **Paso 3:** implementar.
- [ ] **Paso 4:** ejecutar las pruebas. Esperado: pasan.

### Tarea 6: salidas para LaTeX, orquestador y corrida real

**Archivos:**
- Crear: `Práctica/analisis/analisis/salidas.py` y `Práctica/analisis/analizar.py`
- Prueba: `Práctica/analisis/pruebas/test_salidas.py`
- Generados: en `Escrito/Capítulos/resultados/`:
  - `cifras.tex`;
  - `tab_validez.tex`, `tab_linea_base.tex`, `tab_y1541.tex`, `tab_goodput.tex`, `tab_cortes.tex`, `tab_hallazgos.tex` y `tab_visita.tex`;
  - `perfil_horario.csv`.

**Interfaces:**
- Produce:
  - `num(x: float, dec: int) -> str`, con coma decimal (`num(0.125, 2) == "0,13"`);
  - `tabla_latex(df, encabezados: list[str], caption: str, label: str, fuente: str, nota: str = "", alineacion: str | None = None) -> str`, con el mismo esqueleto que `tab:piloto_retardo`: `table[htbp]`, `\footnotesize`, `tabularx`, `\hline`, `\elaboradopor{Josué Gabriel Godoy Apolo}` y `\fuente{…}`;
  - `escribir_cifras(cifras: dict[str, str], ruta: Path) -> None`, que escribe una línea `\newcommand{\cifra<Nombre>}{<valor>}` por clave, solo con letras en el nombre;
  - `analizar.py`, con `--datos`, `--wifi`, `--codigos`, `--hasta` y `--salida`. Los valores por defecto son `~/TFG-mediciones/datos`, `~/TFG-wifi-laptop/datos`, `~/TFG-mediciones/codigos.toml`, `2026-12-11T12:30-05:00` y `../../Escrito/Capítulos/resultados`. Al final pasa `buscar_fugas` sobre cada archivo escrito y termina con código 1 si encuentra algo.

- [ ] **Paso 1:** escribir las pruebas que fallan:
  - `test_num_coma_decimal`;
  - `test_tabla_tiene_elaboradopor_y_label`;
  - `test_cifras_nombre_solo_letras`: una clave con dígitos lanza `ValueError`.
- [ ] **Paso 2:** ejecutar las pruebas. Esperado: FALLAN.
- [ ] **Paso 3:** implementar `salidas.py` y `analizar.py`.
- [ ] **Paso 4:** ejecutar todas las pruebas. Esperado: pasan.
- [ ] **Paso 5:** correr con los datos reales: `cd "Práctica/analisis" && .venv/bin/python analizar.py`. Esperado: termina con código 0, escribe los archivos de la lista y no imprime ninguna fuga.
- [ ] **Paso 6:** revisar las cifras contra lo ya documentado en el `CLAUDE.md`:
  - el corte del 01/12 de 15:31:47 a 15:33:53 aparece como evento «SGA y externos» de unos 120 s;
  - no aparece ningún evento el 03/12 después de las 15:05 (está excluido);
  - DNS-A no tiene filas después del 30/11.

  Si algo no coincide, corregir antes de seguir.

### Tarea 7: figura del perfil por hora

**Archivos:**
- Crear: `Escrito/Capítulos/fig/12_perfil_horario.tex`

**Interfaces:**
- Consume: `Escrito/Capítulos/resultados/perfil_horario.csv`, con las columnas `hora`, `destino`, `rtt_mediano`, `rtt_p95` y `perdida_pct`, en formato largo, con punto decimal porque lo lee pgfplots.

- [ ] **Paso 1:** leer la skill `dataviz` antes de dibujar.
- [ ] **Paso 2:** crear la figura con pgfplots, en dos paneles uno sobre otro:
  - **arriba:** RTT mediano por hora de SGA-I, 1.1.1.1, IPERF y LMS;
  - **abajo:** pérdida por hora de los mismos destinos;
  - eje x de 7 a 18 h, con el hueco del almuerzo visible;
  - colores con `FigAcento` y los de las figuras existentes;
  - leyenda única.
- [ ] **Paso 3:** compilar: `cd Escrito && latexmk -xelatex -interaction=nonstopmode main.tex`. Esperado: compila sin errores y la figura se ve en el PDF (comprobarlo con `pdftoppm` de la página).

### Tarea 8: texto del Capítulo III y campaña hasta el 22/12

**Archivos:**
- Modificar `Escrito/Capítulos/03_Implementación.tex`:
  - **sección «Pruebas y Validación»:** reemplazar el `\porcompletar` de la línea 160 con un párrafo de validez de la campaña, con `\input{Capítulos/resultados/tab_validez}`. Debe decir que la validación es de los datos y del instrumento, no de un sistema simulado, e incluir los incidentes: el corte y el cable desconectado del 03/12 a las 15:05, la ausencia de datos del 04 al 10/12 y la extensión de la campaña al 22/12;
  - **subsección «Resultados de la campaña»:** reemplazar el `\porcompletar` de la línea 311 con las subsecciones de línea base y perfil horario (con la Figura 12), Y.1541, disponibilidad y cortes, primera visita del componente B (con la comparación con el cable en la misma ventana) y matriz de hallazgos preliminar. Todas llevan «parcial, con datos hasta el 11/12/2026» y usan `\cifra…`;
  - **piloto B (línea 149 y siguientes):** la primera visita y los reintentos, con el contador en 0 sobre 150 528 paquetes;
  - **párrafo del cronograma (línea 330):** nueva fecha de corte.
- Modificar `Escrito/Capítulos/02_Metodología.tex`:
  - línea 75: campaña del 1 al 22 de diciembre;
  - tabla del cronograma: semana 7 del «15/12 -- 22/12/2026», con el motivo de la extensión, y semana 8 del «23/12 -- 26/12/2026»;
  - Tabla 7: fila de reintentos «No (el contador permanece en 0)».
- Modificar `Escrito/Capítulos/fig/11_cronograma.tex`: la actividad 5 termina en 7,14; la línea de corte pasa a 5,43, con el texto «corte: 11-12-2026»; actualizar los estados.
- Modificar `Escrito/main.tex`, si hace falta, para `\input{Capítulos/resultados/cifras}` en el preámbulo.
- Modificar `CLAUDE.md`: las fechas de la campaña (01 al 22/12) y la extensión.

- [ ] **Paso 1:** escribir el texto con el estilo de `tesis-estilo-redaccion` (prosa argumentativa, sin ganchos ni preguntas retóricas). Las cifras se toman siempre de `\cifra…` o de las tablas generadas, nunca escritas a mano.
- [ ] **Paso 2:** compilar con `latexmk -xelatex`. Esperado: sin errores ni referencias indefinidas (`grep -c "undefined" main.log` da 0, o solo las que ya existían).
- [ ] **Paso 3:** comprobar la privacidad del PDF: `pdftotext main.pdf - | .venv/bin/python -c "import sys; from analisis.privacidad import buscar_fugas; print(buscar_fugas(sys.stdin.read()))"`. Esperado: `[]`.
- [ ] **Paso 4:** mostrarle a Gabriel un resumen de las cifras y las páginas nuevas, y preguntarle si hace el commit y el push.
