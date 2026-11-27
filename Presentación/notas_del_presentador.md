# Notas del presentador

Texto de apoyo para cada diapositiva (sale de las notas de la presentación).

## 1. Caracterización del desempeño extremo a extremo de la red de datos de una Institución de Educación Superior

Saludo al tribunal y al tutor. Presento el trabajo: caracterizar el desempeño que la red de una institución de educación superior entrega en el equipo del usuario, sin acceso a la gestión de la red. Combina medición activa (iperf3, mtr, fping) con disección pasiva de las tramas propias (Wireshark, tcpdump). Duración prevista: unos 15 minutos.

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

Los parámetros vienen de tres fuentes. La Y.1540 define retardo, variación del retardo y pérdida; la Y.1541 fija sus objetivos por clase de servicio. Un solo extremo mide el RTT, que acota por exceso el retardo en un sentido, por eso el veredicto es conservador. La RFC 6349 da el método del goodput TCP. Para el Wi-Fi se registran los indicadores que expone el propio controlador del equipo.

## 8. Diseño mixto: cable y Wi-Fi desde el mismo equipo

El diseño tiene dos componentes con los mismos instrumentos. El A mide por cable, de forma automática, todas las horas de los días hábiles. El B mide por Wi-Fi con un adaptador USB en el mismo equipo, a la media hora, para que las pruebas de iperf3 nunca coincidan. El B estaba previsto con un portátil en tres puntos; al no disponer de uno, se trasladó al equipo fijo. Se pierde la comparación entre lugares de señal distinta, pero se gana operación desatendida, muchas más observaciones y un control exacto: mismo equipo, mismos destinos, mismo segundo. Por eso los resultados del Wi-Fi describen ese punto y no toda la institución. Las unidades de análisis son la sesión, el intervalo de monitoreo y, para emparejar los dos accesos, la tanda de cinco minutos.

## 9. Secuencia fija de una sesión de medición

Cada sesión ejecuta las pruebas en un orden fijo, igual en los dos componentes, que sigue los tres pasos de la RFC 6349: primero la MTU, luego el RTT sin carga y al final el flujo TCP. Las pruebas que saturan el enlace van al final para no alterar las demás. La captura con dumpcap se limita a la dirección propia y a las pruebas de servicios. El paso 7 solo corre en cuatro sesiones por día en cada componente. En paralelo, el monitoreo envía una sonda por segundo por cada acceso: es el volumen que necesita el contraste con Y.1541. En el Wi-Fi la secuencia es la misma, pero cada herramienta se ata a la interfaz inalámbrica. Hay tres adaptaciones: tracepath no permite elegir la interfaz, así que la MTU se mide solo con ping; el resolutor del sistema consulta por el cable, así que se miden los resolutores de la red Wi-Fi; y en la web el nombre se resuelve antes, para que ambos accesos lleguen al mismo servidor.

## 10. Criterios de validez y análisis

Una sesión vale solo si se midió en las condiciones que supone el diseño. Los ocho criterios cubren el Wi-Fi (ahorro de energía, señal, cambio de punto de acceso), la integridad de la sesión y la operación desatendida (tráfico ajeno y las ventanas de iperf3). Lo descartado se conserva con su motivo; como todo es automático, una sesión descartada no se repite. El análisis tiene cinco pasos: línea base con medidas robustas; contraste con Y.1541, con un veredicto conservador porque se mide el RTT; aporte del Wi-Fi, como diferencia con el cable en cada tanda de cinco minutos; correlación de Spearman sobre medianas horarias, porque las tandas seguidas no son independientes; y matriz de hallazgos. Un punto fijo casi no cambia de señal, así que la correlación con la RSSI se interpreta con cuidado.

## 11. Piloto: funcionamiento del instrumento

El piloto por cable empezó el 24 de noviembre. Hasta hoy corrieron 40 sesiones automáticas, todas completas, y unas 29 horas de monitoreo, aun con varios cortes de luz: el equipo se reanudó solo. Además de validar el instrumento, el piloto reveló tres condiciones que el protocolo ya incorpora: los cortes de energía, el DNS dividido del sistema académico y la inspección TLS del cortafuegos. Estos datos no entran en la línea base.

## 12. Retardo y pérdida por tipo de destino

El monitoreo continuo separa la red interna de la ruta externa. La puerta de enlace y dos de los resolutores responden en décimas de milisegundo y casi sin pérdida. El segmento del sistema académico tiene más retardo y cortes simultáneos: 41 segundos el 25, 33 el 26 y casi tres minutos hoy, cuando también cayeron los destinos externos, pero no la puerta de enlace. El retardo cumple holgadamente el objetivo de Y.1541; la pérdida y la variación hacia los externos están cerca del límite y se evaluarán con la campaña.

## 13. Capacidad TCP y tiempos de los servicios

Por cable, el enlace negocia 1 Gbit/s, pero el goodput hacia el servidor público ronda 130 Mbit/s de bajada y 90 de subida, con una eficiencia TCP casi perfecta: el límite está más allá del acceso. Baja por la tarde. El primer segundo de cada prueba es mucho más rápido, lo que sugiere un limitador con ráfaga; falta confirmar el ancho de banda contratado. En los servicios, la fase que domina cambia: en la plataforma de aprendizaje es la espera del servidor y en el sitio institucional, la negociación TLS. Medir por fases es lo que permite atribuir la lentitud.

## 14. Hallazgos preliminares y siguientes pasos

Cuatro hallazgos preliminares, todos del piloto por cable y todavía sin valor de línea base. Primero, la red interna es rápida, salvo el segmento del sistema académico. Segundo, el retardo cumple la norma; la pérdida y la variación hacia afuera están cerca del límite. Tercero, la capacidad la limita algo más allá del acceso. Cuarto, la fase lenta cambia según el servicio, que es justo lo que el método permite ver. Lo que falta: instalar el Wi-Fi el 30 de noviembre, la campaña de diciembre, el análisis y el informe hasta el 9 de enero.

## 15. Preguntas

Agradezco la atención y quedo a disposición del tribunal para las preguntas.
