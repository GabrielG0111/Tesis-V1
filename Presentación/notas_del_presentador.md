# Notas del presentador

Texto de apoyo para cada diapositiva (sale de las notas de la presentación).

## 1. Caracterización del desempeño extremo a extremo de la red de datos de una Institución de Educación Superior

Saludo al tribunal y al tutor. Presento el trabajo: caracterizar el desempeño que la red de una institución de educación superior entrega en el equipo del usuario, sin acceso a la gestión de la red. Combina medición activa (iperf3, mtr, fping) con disección pasiva de las tramas propias (Wireshark, tcpdump). Ajustar la duración al tiempo que fije el tribunal.

## 2. Recorrido de la presentación

La presentación sigue el orden del documento: el problema y su contexto, la propuesta con sus objetivos, el método de medición, los primeros resultados de la campaña piloto y el cierre con los pasos que faltan.

## 3. Dos planos para observar una red

Una red se puede observar desde dos lugares. El plano de gestión, reservado al administrador, describe cómo se usan los enlaces. El plano del extremo, al alcance de cualquier usuario, mide el servicio que realmente llega al equipo. Ninguno sustituye al otro. Este trabajo se sitúa en el extremo: no usa credenciales ni toca los equipos de red.

## 4. Un síntoma con varias causas posibles

«La red está lenta» describe un síntoma. Detrás puede haber seis causas distintas, y cada una tiene un remedio distinto. Sin medir desde el extremo, todo se atribuye a la capacidad y se compra más ancho de banda, que no corrige un DNS lento ni un Wi-Fi con muchos reintentos. De ahí la pregunta de investigación.

## 5. Estado del arte: puntos de observación aislados

Los trabajos previos observan desde lugares que no se comunican. Unos relacionan el desempeño con la radio, pero desde la infraestructura o con instrumental de estudio de sitio. Otros atribuyen la degradación, pero desde los enlaces o desde la pasarela del hogar, lejos de un campus. Ninguno junta las dos técnicas desde el equipo del usuario ni contrasta con una norma. Ese es el espacio de este trabajo.

## 6. Objetivos y alcance

El objetivo general es caracterizar el desempeño desde el extremo, sin plano de gestión. Se descompone en cinco objetivos con un solo verbo, en el orden en que se ejecutan: diseñar el protocolo, medir la ruta, diseccionar lo capturado, correlacionarlo con el Wi-Fi y evaluar frente a la norma. El alcance excluye todo lo que exige credenciales administrativas y cualquier actividad de escaneo o intrusión.

## 7. Parámetros y objetivos de referencia

Los parámetros vienen de tres fuentes. La Y.1540 define retardo, variación del retardo y pérdida; la Y.1541 fija sus objetivos por clase de servicio. Un solo extremo mide el RTT, que acota por exceso el retardo en un sentido, por eso el veredicto es conservador. La RFC 6349 da el método del goodput TCP; la relación de tiempos de transferencia (TTR) necesita el ancho de banda contratado, que todavía no se conoce. Herramientas: fping y el monitoreo para el retardo y la pérdida; iperf3 para el goodput y el UDP; tracepath y ping con no fragmentación para la MTU; dig, curl y la captura para las fases; iw para el Wi-Fi.

## 8. Diseño mixto: equipo fijo por cable y portátil Wi-Fi

El diseño tiene dos componentes con los mismos instrumentos. El A mide por cable, de forma automática, todas las horas de los días hábiles, y da la línea base de la ruta. El B mide por Wi-Fi con un portátil, en visitas de treinta minutos a tres espacios de uso común, elegidos por su señal: alta, media y baja. Cada visita tiene una observación por cable a la misma hora y hacia los mismos destinos, que sirve de control, y así la diferencia estima el aporte del acceso inalámbrico. Las visitas evitan los quince minutos en que el equipo fijo hace iperf3, para que las pruebas de saturación nunca coincidan. Se evaluó poner el Wi-Fi en el propio equipo fijo, pero se descartó: perdía la comparación entre lugares. Las unidades de análisis son la sesión y el intervalo de monitoreo: la franja en A y la visita en B.

## 9. Secuencia fija de una sesión de medición

Cada sesión ejecuta las pruebas en un orden fijo, igual en los dos componentes, que sigue los tres pasos de la RFC 6349: primero la MTU, luego el RTT sin carga y al final el flujo TCP. Las pruebas que saturan el enlace van al final para no alterar las demás. La captura con dumpcap se limita a la dirección propia y a las pruebas de servicios. En el equipo fijo, el paso 7 solo corre en cuatro sesiones por día; en el portátil, una vez por visita. En paralelo, el monitoreo envía una sonda por segundo: es el volumen que necesita el contraste con Y.1541. En el portátil, la misma secuencia se acompaña de la lectura de iw cada segundo, con el ahorro de energía desactivado, para relacionar el desempeño con la señal, los reintentos y la ocupación del canal.

## 10. Criterios de validez y análisis

Una sesión vale solo si se midió en las condiciones que supone el diseño. Los ocho criterios cubren el Wi-Fi (ahorro de energía, señal, cambio de punto de acceso), la integridad de la sesión y la operación desatendida (tráfico ajeno y las ventanas de iperf3). Lo descartado se conserva con su motivo, y una visita descartada se repite otro día. El análisis tiene cinco pasos: línea base con medidas robustas; contraste con Y.1541, con un veredicto de tres valores porque se mide el RTT y no el retardo en un sentido (la pérdida se juzga con el límite de Clopper-Pearson); aporte del Wi-Fi, como diferencia entre cada visita y el cable a la misma hora y hacia el mismo destino; correlación de Spearman entre los indicadores del Wi-Fi y el desempeño sobre las unas 30 visitas, con corrección de Holm, de modo que solo se detectan asociaciones moderadas o fuertes; y matriz de hallazgos.

## 11. Piloto: funcionamiento del instrumento

El piloto por cable va del 24 al 27 de noviembre. Corrieron las 46 sesiones automáticas previstas, todas completas, y unas 34 horas de monitoreo, aun con varios cortes de luz: el equipo se reanudó solo. Además de validar el instrumento, el piloto dejó tres observaciones medidas desde el extremo, que el protocolo ya incorpora. La del certificado se describe como lo que se mide: la verificación falla siempre; su causa no se puede determinar desde el extremo y se comunicará al área de TI por intermedio del tutor. Estos datos no entran en la línea base.

## 12. Retardo y pérdida por tipo de destino

El monitoreo continuo separa la red interna de la ruta externa. La puerta de enlace y dos de los resolutores responden en décimas de milisegundo y casi sin pérdida. El segmento del sistema académico (fila resaltada) tiene más retardo y cortes simultáneos: 41 segundos el 25, 33 el 26 y casi tres minutos el 27, cuando también cayeron los destinos externos pero no la puerta de enlace. La tabla usa la media del RTT, que es la medida que define el objetivo IPTD; la IPDV es el percentil 99,9 menos el mínimo. Todo es preliminar: el piloto no forma parte de la línea base. Con el criterio de tres valores, la IPDV del servidor iperf3 (59 ms) queda entre 50 y 100 ms, es decir, no concluyente, y la pérdida hacia los externos está cerca del objetivo de 1 por mil; se juzgarán con la campaña.

## 13. Capacidad TCP y tiempos de los servicios

Por cable, el enlace negocia 1 Gbit/s, pero el goodput hacia el servidor público ronda 129 Mbit/s de bajada (de 92 a 155, en 12 pruebas) y 85 de subida (de 54 a 125, en 15 pruebas), con una eficiencia TCP casi perfecta: el límite está más allá del acceso. La subida baja de unos 120 Mbit/s a las 07:00 a unos 66 a las 17:00. En el primer segundo de cada prueba la mediana es de 385 Mbit/s en bajada y 288 en subida, frente a unos 124 y 81 sostenidos, lo que sugiere un limitador con ráfaga; falta confirmar el ancho de banda contratado. En los servicios, la fase que domina cambia: en la plataforma de aprendizaje es la espera del servidor (205 ms) y en el sitio institucional, la negociación TLS (222 ms). La resolución DNS tarda 0 a 2 ms en los resolutores internos, 8 ms en 1.1.1.1 y 74 ms en 8.8.8.8. Once pruebas iperf3 fallaron porque el servidor público estaba ocupado o no respondía; se registran como no realizadas.

## 14. Hallazgos preliminares y siguientes pasos

Cuatro hallazgos preliminares, todos del piloto por cable y todavía sin valor de línea base. Primero, la red interna es rápida, salvo el segmento del sistema académico. Segundo, el retardo cumple la norma; la pérdida y la variación hacia afuera están cerca del límite. Tercero, la capacidad la limita algo más allá del acceso. Cuarto, la fase lenta cambia según el servicio, que es justo lo que el método permite ver. Lo que falta: el piloto del portátil y la elección de los tres puntos al inicio de la semana 5, la campaña de diciembre con unas 30 visitas, el análisis y el informe hasta el 9 de enero.

## 15. Preguntas

Agradezco la atención y quedo a disposición del tribunal para las preguntas.
