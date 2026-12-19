# Notas del presentador

Texto de apoyo para cada diapositiva (sale de las notas de la presentación web, `web/index.html`).

## 1. Caracterización del desempeño extremo a extremo de la red de datos de una Institución de Educación Superior

Saludo al tribunal y al tutor. Presento el trabajo: caracterizar el desempeño que la red de una institución de educación superior entrega en el equipo del usuario, sin acceso a la gestión de la red. El dibujo de arriba resume la idea: se mide la ruta completa, desde el equipo del usuario, por cable o por Wi-Fi, a través de la red del campus, hasta internet. El título nombra Wireshark y tcpdump; en la práctica capturo con dumpcap y analizo con tshark, las herramientas de línea de comandos de Wireshark.

## 2. Recorrido de la presentación

La presentación sigue el orden del documento: el problema y su contexto, la propuesta con sus objetivos, el método de medición, los resultados parciales de la campaña, con datos hasta el 16 de diciembre, y el cierre con los pasos que faltan.

## 3. Dos planos para observar una red

Una red se puede observar desde dos lugares. El plano de gestión, reservado al administrador, usa credenciales y describe cómo se usan los enlaces: utilización, contadores, registros y flujos; no ve el servicio que recibe el usuario. El plano del extremo, al alcance de cualquier usuario autorizado, mide el servicio que realmente llega al equipo: retardo, pérdida, goodput y tiempo por fase; no ve el estado interno de los equipos. Este trabajo se sitúa en el extremo: no usa credenciales ni toca los equipos de red.

## 4. Un síntoma, seis causas posibles

«La red está lenta» describe un síntoma. Detrás puede haber seis causas distintas: la capacidad de la ruta, la resolución DNS, la negociación TLS, el control de congestión TCP, el enlace Wi-Fi o la MTU de la ruta. Cada una tiene un remedio distinto. Sin medir desde el extremo, todo se atribuye a la capacidad y se compra más ancho de banda, que no corrige un DNS lento ni un Wi-Fi con muchos reintentos. De ahí la pregunta de investigación.

## 5. Ningún trabajo previo cubre los seis criterios

La matriz resume el estado del arte del Capítulo I: cada fila es un trabajo y cada columna, un criterio del alcance. Unos observan desde la infraestructura, como Kotz y Essien o Sui y Pei; otros atribuyen la degradación, como Zhang o Sundaresan, pero lejos de un campus; en Ecuador, Moreno-Arteaga midió un campus con iperf3. Ninguno junta la medición activa y la disección pasiva desde el equipo del usuario, ni contrasta con una recomendación como Y.1541. La fila naranja, la de este trabajo, cubre los seis criterios.

## 6. Objetivos de la investigación

El objetivo general es caracterizar el desempeño desde el extremo, sin plano de gestión. Se descompone en cinco objetivos con un solo verbo, en el orden en que se ejecutan: diseñar el protocolo, medir la ruta, diseccionar lo capturado, correlacionarlo con el Wi-Fi y evaluar frente a la norma. El cuarto se ajustó tras el piloto del portátil: el adaptador no informa el ruido del canal ni su ocupación, así que la SNR no se puede medir desde el extremo; la correlación usa la RSSI y el MCS, que ya refleja la SNR. Los reintentos quedaron fuera porque el contador del adaptador permaneció en cero en todas las visitas, con más de un millón y medio de paquetes enviados. El alcance excluye credenciales, puertos espejo, escaneo y aplicar las recomendaciones.

## 7. Parámetros y objetivos de referencia

Los parámetros vienen de tres fuentes. La Y.1540 define el retardo (IPTD), su variación (IPDV) y la pérdida (IPLR); la Y.1541 fija sus objetivos para la clase 0: 100 ms, 50 ms y una pérdida de 1 por mil. Un solo extremo mide el RTT, que acota por exceso el retardo en un sentido, por eso el veredicto es conservador. La RFC 6349 da el método del goodput TCP; la relación de tiempos de transferencia necesita el ancho de banda contratado, que todavía no se conoce. Del Wi-Fi se registran la RSSI y el MCS; el adaptador no informa el ruido, la ocupación del canal ni los reintentos.

## 8. Diseño mixto: cable y Wi-Fi, a la misma hora

El diseño tiene dos componentes con los mismos instrumentos y los mismos destinos. El A mide por cable, de forma automática, todas las horas de los días hábiles: doce sesiones diarias, dos de ellas con iperf3, a las 10 y a las 17 h, y monitoreo continuo; suma unas 170 sesiones y 140 horas. El B mide por Wi-Fi con un portátil, en visitas de treinta minutos a tres espacios de uso común, en la mañana y en la tarde: seis estratos con cinco visitas válidas cada uno, en días distintos, y un mínimo aceptado de cuatro: de veinticuatro a treinta visitas válidas. Cada visita tiene una observación por cable a la misma hora y hacia los mismos destinos, que sirve de control. Las visitas evitan los quince minutos en que el equipo fijo hace iperf3.

## 9. Una sesión, siete pasos en orden fijo

Cada sesión ejecuta las pruebas en un orden fijo, igual en los dos componentes, que sigue los tres pasos de la RFC 6349: primero la MTU, luego el RTT sin carga y al final el flujo TCP, para que las pruebas que saturan el enlace no alteren las demás. En el equipo fijo, el paso 7 corre a las 10 y a las 17 h; en el portátil, una vez por visita. En paralelo, el monitoreo envía una sonda por segundo a ocho destinos (el punto naranja late a ese ritmo), y en el portátil se lee iw cada segundo. Sobre el UDP: el servidor de Miami dejó de atender el 27 de noviembre; desde el 2 de diciembre la prueba va a uno en Chile, con el mismo RTT, y los dos se analizan por separado.

## 10. Criterios de validez y análisis

Una sesión vale solo si se midió en las condiciones del diseño. Los ocho criterios se agrupan en tres familias: Wi-Fi, sesión y operación desatendida. Lo descartado se conserva con su motivo, y una visita descartada se repite otro día. El análisis tiene cinco pasos: la línea base, con mediana y percentiles; el contraste con Y.1541, en tres valores, porque se mide el RTT; el aporte del Wi-Fi, como diferencia entre cada visita y el cable a la misma hora; la correlación de Spearman entre RSSI, MCS y reintentos y el desempeño, con corrección de Holm; y la matriz de hallazgos, con probabilidad por impacto según NIST SP 800-30.

## 11. Campaña por cable: 59 % de cobertura al 16/12

La campaña empezó el 1 de diciembre. Con datos hasta el 16 hay 87 de las 144 sesiones programadas y 71 de las 120 horas de monitoreo: el 59 %, repartido casi igual entre la mañana y la tarde. Falta cobertura porque el equipo fijo quedó desconectado y apagado del 3 al 10 de diciembre; es un incidente del instrumento, no de la red, y por eso la campaña se extendió hasta el 22. La MTU fue de 1500 bytes en 86 de las 87 sesiones; en la otra, el destino no respondió a la prueba. Hubo 24 cortes que dejaron sin respuesta al sistema académico y a internet a la vez, agrupados en 8 episodios; el más largo duró 127 segundos. El 16 de diciembre en la tarde dejaron de responder dos servidores DNS de la red, mientras lo demás siguió normal. Si preguntan por YouTube: por cable aparece una página de bloqueo, así que lo trato como una política de filtrado y no como un problema de desempeño; por eso salió de la matriz de hallazgos.

## 12. Retardo: todos los destinos, bajo 100 ms

Cada barra es el RTT medio hacia un destino, en una escala que termina en 100 ms, el objetivo IPTD de las clases 0 y 1. Todos los destinos cumplen el retardo y la variación. La red interna responde en décimas de milisegundo, salvo el segmento del sistema académico, en naranja. El resolutor 1.1.1.1 aparece dos veces porque el 15 de diciembre cambió su ruta externa: pasó de 9 a 72 ms, con tres saltos más, mientras los demás destinos siguieron igual. La pérdida es lo que no cumple: entre 0,28 y 0,56 % hacia los externos y 0,34 % hacia el SGA, frente a un objetivo de 0,1 %. En el SGA, el 99 % de esa pérdida llega en cortes de 3 segundos o más; en 1.1.1.1 y el LMS, unas tres cuartas partes o más; en el servidor iperf3, algo más de la mitad, porque pierde sondas en todas las franjas. La puerta de enlace solo perdió 2 sondas de 250 000. Si preguntan por su variación de 18 ms: DNS-B, que está detrás de ella, varía apenas 0,5 ms, así que lo más probable es que conteste el ping con baja prioridad. Todo es preliminar hasta el cierre de la campaña.

## 13. Capacidad: el límite está más allá del acceso

El enlace negocia 1 Gbit/s, pero el goodput mediano es de 108 Mbit/s de bajada y 75 de subida, en 14 pruebas de las 10:00 y las 17:00: cerca de una décima parte del enlace. Con una eficiencia TCP del 99,9 %, casi sin retransmisiones, el límite está más allá del acceso. El primer segundo de cada prueba es de tres a cinco veces más rápido que el resto; es compatible con un posible limitador con ráfaga inicial, que desde el extremo no puede confirmarse ni ubicarse: hace falta el ancho de banda contratado. En los servicios, la fase lenta cambia: la espera del servidor en la plataforma de aprendizaje y la negociación TLS en el sitio institucional. Ampliar el ancho de banda no acortaría esos tiempos.

## 14. Piloto B: tres puntos por terciles de señal

El 30 de noviembre medí la señal en reposo en seis espacios de uso común, todos en 5 GHz, con un adaptador USB de doble banda. Ningún espacio bajó de −70 dBm: hay muchos puntos de acceso y el portátil se pasa a uno más cercano. Por eso apliqué la regla que el Capítulo II prevé para ese caso: terciles, con límites en −48 y −56 dBm. P1 es la biblioteca (−42), P2 la cafetería (−50) y P3 el pasillo del bloque D (−64); la comparación queda entre −42 y −64 dBm, y lo declaro como limitación. El adaptador no informa el ruido ni la ocupación: la SNR no se mide, y como el contador de reintentos se quedó en cero en todas las visitas, el cuarto objetivo usa la RSSI y el MCS. Desde el 15 de diciembre, P2 se mide en el laboratorio, la reserva, porque en la cafetería el adaptador cae a 2,4 GHz.

## 15. Hallazgos preliminares y siguientes pasos

Cuatro hallazgos, todos preliminares, con datos del cable hasta el 16 de diciembre y del Wi-Fi hasta el 18. Primero, la red interna es rápida, salvo el segmento del sistema académico. Segundo, el retardo cumple la norma, pero la pérdida hacia afuera no, sobre todo por cortes que dejan sin respuesta al sistema académico y a internet a la vez. Tercero, la capacidad la limita algo más allá del acceso por cable. Cuarto, en las 16 visitas válidas del portátil hasta el 18 de diciembre, el Wi-Fi añade unos 10 ms al RTT mediano hacia la puerta de enlace, y la variación del retardo supera los 50 ms en todas. La prueba de control del 17 de diciembre descarta el portátil: por cable midió casi lo mismo que el equipo fijo, y junto a un punto de acceso, con la mejor señal, la variación siguió alta. Lo que la prueba no separa es el adaptador USB de la red inalámbrica. En el calendario: la campaña se extendió del 19 al 22 de diciembre por la interrupción del equipo fijo del 3 al 10; las visitas del portátil se reanudaron el 14 y suman 20 hasta el 18. Del 23 al 26, la línea base, la correlación y la entrega de los datos al trabajo complementario; y hasta el 9 de enero, el contraste con Y.1541, la matriz de hallazgos y el informe final.

## 16. Preguntas

Agradezco la atención y quedo a disposición del tribunal para las preguntas.
