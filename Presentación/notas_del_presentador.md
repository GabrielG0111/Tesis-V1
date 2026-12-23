# Notas del presentador

Texto de apoyo para cada diapositiva (sale de las notas de la presentación web, `web/index.html`, con las cifras del análisis).

## 1. Caracterización del desempeño extremo a extremo de la red de datos de una Institución de Educación Superior

Saludo al tribunal y al tutor. Presento el trabajo: caracterizar el desempeño que la red de una institución de educación superior entrega en el equipo del usuario, sin acceso a la gestión de la red. El dibujo de arriba resume la idea: se mide la ruta completa, desde el equipo del usuario, por cable o por Wi-Fi, a través de la red del campus, hasta internet. El título nombra Wireshark y tcpdump; en la práctica capturo con dumpcap y analizo con tshark, las herramientas de línea de comandos de Wireshark.

## 2. Recorrido de la presentación

La presentación sigue el orden del documento: el problema y su contexto, la propuesta con sus objetivos, el método de medición, los resultados de la campaña, con datos hasta el 18 de diciembre de 2026, y el cierre con las conclusiones, las recomendaciones y los pasos que faltan.

## 3. Dos planos para observar una red

Una red se puede observar desde dos lugares. El plano de gestión, reservado al administrador, usa credenciales y describe cómo se usan los enlaces: utilización, contadores, registros y flujos; no ve el servicio que recibe el usuario. El plano del extremo, al alcance de cualquier usuario autorizado, mide el servicio que realmente llega al equipo: retardo, pérdida, goodput y tiempo por fase; no ve el estado interno de los equipos. Este trabajo se sitúa en el extremo: no usa credenciales ni toca los equipos de red.

## 4. Un síntoma, seis causas posibles

«La red está lenta» describe un síntoma. Detrás puede haber seis causas distintas: la capacidad de la ruta, la resolución DNS, la negociación TLS, el control de congestión TCP, el enlace Wi-Fi o la MTU de la ruta. Cada una tiene un remedio distinto. Sin medir desde el extremo, todo se atribuye a la capacidad y se compra más ancho de banda, que no corrige un DNS lento ni un Wi-Fi con muchos reintentos. De ahí la pregunta de investigación.

## 5. Ningún trabajo previo cubre los seis criterios

La matriz resume el estado del arte del Capítulo I: cada fila es un trabajo y cada columna, un criterio del alcance. Unos observan desde la infraestructura, como Kotz y Essien o Sui y Pei; otros atribuyen la degradación, como Zhang o Sundaresan, pero lejos de un campus; en Ecuador, Moreno-Arteaga midió un campus con iperf3. Ninguno junta la medición activa y la disección pasiva desde el equipo del usuario, ni contrasta con una recomendación como Y.1541. La fila naranja, la de este trabajo, cubre los seis criterios.

## 6. Objetivos de la investigación

El objetivo general es caracterizar el desempeño desde el extremo, sin plano de gestión. Se descompone en cinco objetivos con un solo verbo, en el orden en que se ejecutan: diseñar el protocolo, medir la ruta, diseccionar lo capturado, correlacionarlo con el Wi-Fi y evaluar frente a la norma. El cuarto se ajustó tras el piloto del portátil: el adaptador no informa el ruido del canal ni su ocupación, así que la SNR no se puede medir desde el extremo; la correlación usa la RSSI y el MCS, que ya refleja la SNR. Los reintentos quedaron fuera porque el contador del adaptador permaneció en cero en todas las visitas, con 2 678 485 paquetes enviados. El alcance excluye credenciales, puertos espejo, escaneo y aplicar las recomendaciones.

## 7. Parámetros y objetivos de referencia

Los parámetros vienen de tres fuentes. La Y.1540 define el retardo (IPTD), su variación (IPDV) y la pérdida (IPLR); la Y.1541 fija sus objetivos para la clase 0: 100 ms, 50 ms y una pérdida de 1 por mil. Un solo extremo mide el RTT, que acota por exceso el retardo en un sentido, por eso el veredicto es conservador. La RFC 6349 da el método del goodput TCP; la relación de tiempos de transferencia necesita el ancho de banda contratado, que todavía no se conoce. Del Wi-Fi se registran la RSSI y el MCS; el adaptador no informa el ruido, la ocupación del canal ni los reintentos.

## 8. Diseño mixto: cable y Wi-Fi, a la misma hora

El diseño tiene dos componentes con los mismos instrumentos y los mismos destinos. El A mide por cable, de forma automática, todas las horas de los días hábiles: doce sesiones diarias, dos de ellas con iperf3, a las 10 y a las 17 h, y monitoreo continuo; suma unas 170 sesiones y 140 horas. El B mide por Wi-Fi con un portátil, en visitas de treinta minutos a tres espacios de uso común, en la mañana y en la tarde: seis estratos con cinco visitas válidas cada uno, en días distintos, y un mínimo aceptado de cuatro: de veinticuatro a treinta visitas válidas. Cada visita tiene una observación por cable a la misma hora y hacia los mismos destinos, que sirve de control. Las visitas evitan los quince minutos en que el equipo fijo hace iperf3.

## 9. Una sesión, siete pasos en orden fijo

Cada sesión ejecuta las pruebas en un orden fijo, igual en los dos componentes, que sigue los tres pasos de la RFC 6349: primero la MTU, luego el RTT sin carga y al final el flujo TCP, para que las pruebas que saturan el enlace no alteren las demás. En el equipo fijo, el paso 7 corre a las 10 y a las 17 h; en el portátil, una vez por visita. En paralelo, el monitoreo envía una sonda por segundo a ocho destinos (el punto naranja late a ese ritmo), y en el portátil se lee iw cada segundo. Sobre el UDP: el servidor de Miami dejó de atender el 27 de noviembre; desde el 2 de diciembre la prueba va a uno en Chile, con el mismo RTT, y los dos se analizan por separado.

## 10. Criterios de validez y análisis

Una sesión vale solo si se midió en las condiciones del diseño. Los ocho criterios se agrupan en tres familias: Wi-Fi, sesión y operación desatendida. Lo descartado se conserva con su motivo, y una visita descartada se repite otro día. El análisis tiene cinco pasos: la línea base, con mediana y percentiles; el contraste con Y.1541, en tres valores, porque se mide el RTT; el aporte del Wi-Fi, como diferencia entre cada visita y el cable a la misma hora; la correlación de Spearman entre la RSSI y el MCS y el desempeño, con corrección de Holm, que es exploratoria y se calcula también dentro de cada lugar; y la matriz de hallazgos, con probabilidad por impacto según NIST SP 800-30.

## 11. Campaña por cable: 65 % de cobertura

La campaña por cable mide los días con clases de diciembre, desde el 1 hasta el 18 de diciembre de 2026. Hay 111 de las 168 sesiones programadas y 91,1 de las 140,0 horas de monitoreo: el 65 %, repartido casi igual entre la mañana y la tarde. Falta cobertura porque el equipo fijo quedó desconectado del 3 al 10 de diciembre; es un incidente del instrumento, no de la red, y las horas sin datos no se rellenan. Hubo 27 cortes que dejaron sin respuesta al sistema académico y a internet a la vez, agrupados en 10 episodios; el más largo duró 127 segundos. El 16 de diciembre en la tarde dejaron de responder dos servidores DNS de la red, mientras lo demás siguió normal. Si preguntan por YouTube: por cable aparece una página de bloqueo, así que lo trato como una política de filtrado y no como un problema de desempeño; por eso no está en la matriz de hallazgos.

## 12. El retardo cumple la norma; la pérdida, no

Cada barra es el RTT medio hacia un destino, en una escala que termina en 100 ms, el objetivo de retardo de las clases 0 y 1. Todos los destinos lo cumplen. La red interna responde en décimas de milisegundo, salvo el segmento del sistema académico, en naranja. El resolutor 1.1.1.1 aparece dos veces porque el 15 de diciembre cambió su ruta externa: su RTT mediano pasó de 7,6 a 71,1 ms, con tres saltos más, mientras los demás destinos siguieron igual. La variación del retardo cumple en todos salvo en dos, donde el veredicto es no concluyente: supera los 50 ms sin llegar al doble. La pérdida es lo que no cumple: entre 0,45 y 0,63 % hacia los externos y 0,30 % hacia el SGA, frente a un objetivo de 0,1 %, y se agrupa en cortes. Si preguntan por la variación de la puerta de enlace: DNS-B, que está detrás de ella, varía apenas 0,5 ms, así que lo más probable es que conteste el ping con baja prioridad.

## 13. Capacidad y ruta: el límite está más allá del acceso

A la izquierda, la capacidad. El enlace negocia 1 Gbit/s, pero el goodput mediano es de 110,1 Mbit/s de bajada y 73,2 de subida, en 18 pruebas de las 10:00 y las 17:00: cerca de una décima parte del enlace. Como casi no hay retransmisiones, el límite está más allá del acceso; es compatible con un limitador, que desde el extremo no puede confirmarse ni ubicarse. A la derecha, la ruta, medida con mtr en 111 sesiones. La red interna aporta 0,16 milisegundos y el primer salto del proveedor está a alrededor de un milisegundo; el resto del retardo se acumula fuera de la institución. Con los cortes pasa lo contrario: el único que coincidió con una corrida de mtr empezó entre la puerta de enlace y el segundo salto, antes del borde. Es un solo episodio, así que orienta la revisión pero no la cierra.

## 14. Capturas: pesan el servidor y la distancia

El tercer objetivo abre las capturas. Cada barra reparte el tiempo de carga de un servicio entre la red, el servidor, la transferencia y el cliente. En el sistema académico y en la plataforma de aprendizaje, la parte más larga es la del servidor. En el sitio institucional, la negociación TLS tarda 221 milisegundos, de los que 158 son del servidor. Hacia los servicios externos pesa la distancia: son idas y vueltas. Las pérdidas no son la causa: solo se retransmite el 0,15 % de los segmentos por cable. Por eso, ampliar el ancho de banda no acortaría la mayor parte de estos tiempos. Hay una observación más: en 6 de los nueve destinos, el primer segmento del saludo TLS recibe su acuse en 0,11 milisegundos, lo mismo que tarda la puerta de enlace, aunque el servidor esté mucho más lejos. Una hipótesis es que lo confirme un elemento intermedio, pero desde el extremo no puedo comprobarlo ni identificarlo; por eso lo consulto al área de tecnologías de la información y no lo incluyo en la matriz.

## 15. Piloto B: tres puntos por terciles de señal

El 30 de noviembre medí la señal en reposo en seis espacios de uso común, todos en 5 GHz, con un adaptador USB de doble banda. Ningún espacio bajó de −70 dBm: hay muchos puntos de acceso y el portátil se pasa a uno más cercano. Por eso apliqué la regla que el Capítulo II prevé para ese caso: terciles, con límites en −48 y −56 dBm. P1 es la biblioteca (−42), P2 la cafetería (−50) y P3 el pasillo del bloque D (−64); la comparación queda entre −42 y −64 dBm, y lo declaro como limitación. El adaptador no informa el ruido ni la ocupación: la SNR no se mide, y como el contador de reintentos se quedó en cero en todas las visitas, el cuarto objetivo usa la RSSI y el MCS. Desde el 15 de diciembre, P2 se mide en el laboratorio, la reserva, porque en la cafetería el adaptador cae a 2,4 GHz.

## 16. Wi-Fi: el retardo varía en todas las visitas

El portátil hizo 20 visitas y 16 son válidas. Comparado con el cable a la misma hora, el Wi-Fi añade 10,2 milisegundos al RTT mediano hacia la puerta de enlace. Lo más importante es la variación: supera los 50 milisegundos en 16 de 16 visitas. A la izquierda, cada barra va del menor al mayor goodput de un lugar: la biblioteca tiene la señal más alta y el goodput más bajo. A la derecha, la prueba de control del 17/12: el mismo portátil, por cable, varía 13,5 milisegundos, casi como el equipo fijo; junto a un punto de acceso, con la mejor señal, varía 236,2. Eso descarta el portátil. Lo que no separa es el adaptador USB de la red inalámbrica, y para eso se propone repetir la medición con otro dispositivo. Faltan visitas de la tarde: por eso no comparo la mañana con la tarde.

## 17. Correlación: parte del efecto es del lugar

El cuarto objetivo relaciona la señal, RSSI, y la modulación, MCS, con el desempeño. Es un análisis exploratorio: son 16 visitas repetidas en tres lugares, así que no son independientes, y 7 son de la biblioteca. El círculo vacío es el coeficiente con todas las visitas; el naranja compara cada visita solo con las de su mismo lugar. La señal parecía relacionarse al revés con el goodput, y dentro de cada lugar esa relación desaparece: era una diferencia entre lugares. El MCS y el goodput eran el único par significativo, con 0,68; dentro de cada lugar baja a 0,56 y deja de serlo. Los signos van en la dirección esperada, pero con esta muestra no puedo afirmar una relación general. El mismo cálculo se repetirá, sin cambios, con las visitas de enero.

## 18. Conclusiones: el núcleo no es el límite

Una conclusión por objetivo. Primero, el protocolo funciona con recursos propios y sin credenciales; sus límites fueron operativos: la desconexión del equipo fijo y las visitas que faltan. Segundo, la red interna es rápida; el sistema académico comparte con la salida a internet 27 cortes, y la capacidad hacia afuera se queda cerca de una décima parte del enlace. Tercero, las capturas muestran que el tiempo de carga lo determinan el servidor y las idas y vueltas, no las retransmisiones. Cuarto, la señal recibida no basta para anticipar el desempeño, y la relación con el MCS queda como hipótesis: es un análisis exploratorio. Quinto, frente a la Y.1541 el retardo cumple, y fallan la pérdida hacia afuera y la variación por Wi-Fi. En conjunto, no limita el núcleo, sino tres condiciones: los cortes, la capacidad hacia el exterior y la variación del retardo inalámbrico.

## 19. Recomendaciones y siguientes pasos

Las recomendaciones salen de la matriz de hallazgos y van dirigidas al área de tecnologías de la información, que tiene los registros que yo no consulto. En naranja, las tres de criticidad alta. Primero, los cortes: contrastar las horas registradas con el equipo que comparten el sistema académico y la salida a internet. Segundo, la pérdida hacia afuera: separar la de los cortes de la que nace en el proveedor. Tercero, el Wi-Fi: revisar los canales y los clientes por punto de acceso; mientras no se mida con otro dispositivo, es una verificación y no una corrección. Y la capacidad: confirmar el ancho de banda contratado. En el calendario, las visitas de enero son una propuesta que espera la confirmación del tutor; completan las tardes, y con ellas se recalculan la correlación y la matriz para el informe final.

## 20. Preguntas

Agradezco la atención y quedo a disposición del tribunal para las preguntas.
