# Notas del presentador

Texto de apoyo para cada diapositiva (sale de las notas de la presentación).

## 1. Caracterización del desempeño extremo a extremo de la red de datos de una Institución de Educación Superior

Saludo al tribunal y al tutor. Presento el trabajo: caracterizar el desempeño que la red de una institución de educación superior entrega en el equipo del usuario, sin acceso a la gestión de la red. El dibujo de arriba resume la idea: se mide la ruta completa, desde el equipo del usuario, por cable o por Wi-Fi, a través de la red del campus, hasta internet. Combina medición activa (iperf3, mtr, fping) con disección pasiva de las tramas propias. El título nombra Wireshark y tcpdump; en la práctica capturo con dumpcap y analizo con tshark, las herramientas de línea de comandos de Wireshark. Ajustar la duración al tiempo que fije el tribunal.

## 2. Recorrido de la presentación

La presentación sigue el orden del documento: el problema y su contexto, la propuesta con sus objetivos, el método de medición, los primeros resultados de los dos pilotos (por cable y por Wi-Fi) y el cierre con los pasos que faltan.

## 3. Dos planos para observar una red

Una red se puede observar desde dos lugares. El plano de gestión, reservado al administrador, usa credenciales y describe cómo se usan los enlaces: utilización, contadores, registros de controladores y flujos exportados; no ve el servicio que recibe el usuario. El plano del extremo, al alcance de cualquier usuario autorizado, mide el servicio que realmente llega al equipo: retardo, pérdida, goodput y tiempo por fase; no ve el estado interno de los equipos. Ninguno sustituye al otro. Este trabajo se sitúa en el extremo: no usa credenciales ni toca los equipos de red.

## 4. Un síntoma con varias causas posibles

«La red está lenta» describe un síntoma. Detrás puede haber seis causas distintas: la capacidad de la ruta, la resolución DNS, la negociación TLS, el control de congestión TCP, el enlace Wi-Fi o la MTU de la ruta. Cada una tiene un remedio distinto. Sin medir desde el extremo, todo se atribuye a la capacidad y se compra más ancho de banda, que no corrige un DNS lento ni un Wi-Fi con muchos reintentos. De ahí la pregunta de investigación.

## 5. Ningún trabajo previo cubre los seis criterios

La matriz resume el estado del arte del Capítulo I. Cada fila es un trabajo y cada columna, un criterio del alcance de este proyecto. Los trabajos previos observan desde lugares que no se comunican: Kotz y Essien, y Sui, desde la infraestructura de un campus; Zhang y Sundaresan atribuyen la degradación, pero desde los enlaces o desde la pasarela del hogar; Moreno-Arteaga, en Ecuador, mide con iperf3 pero sin disección ni norma. Ninguno junta la medición activa y la disección pasiva desde el equipo del usuario, ni contrasta con una recomendación como Y.1541. Esa fila completa, la de abajo, es el espacio de este trabajo.

## 6. Objetivos y alcance

El objetivo general es caracterizar el desempeño desde el extremo, sin plano de gestión. Se descompone en cinco objetivos con un solo verbo, en el orden en que se ejecutan: diseñar el protocolo, medir la ruta, diseccionar lo capturado, correlacionarlo con el Wi-Fi y evaluar frente a la norma. El cuarto se ajustó tras el piloto del portátil: el adaptador USB no informa el ruido del canal ni su ocupación, así que la SNR no se puede medir desde el extremo con este equipo; la correlación usa la RSSI, el MCS y la tasa de reintentos, y el MCS ya refleja la SNR porque el propio enlace lo elige según ella. El alcance excluye todo lo que exige credenciales administrativas, los puertos espejo y los flujos exportados, cualquier escaneo de hosts o puertos y la aplicación de las recomendaciones.

## 7. Parámetros y objetivos de referencia

Los parámetros vienen de tres fuentes. La Y.1540 define el retardo (IPTD), su variación (IPDV) y la pérdida (IPLR); la Y.1541 fija sus objetivos para la clase 0: 100 ms, 50 ms y una pérdida de 1 por mil. Un solo extremo mide el RTT, que acota por exceso el retardo en un sentido, por eso el veredicto es conservador. La RFC 6349 da el método del goodput TCP, con su eficiencia y el retardo por búfer; la relación de tiempos de transferencia necesita el ancho de banda contratado, que todavía no se conoce. La MTU se verifica sin fragmentar, y cada servicio se descompone en fases. Del Wi-Fi se registran la RSSI, el MCS con la tasa nominal y los reintentos; el adaptador no informa el ruido ni la ocupación del canal, así que la SNR no se mide. Herramientas: fping y el monitoreo para retardo y pérdida; iperf3 para el goodput; tracepath y ping sin fragmentación para la MTU; dig, curl y la captura para las fases; iw para el Wi-Fi.

## 8. Diseño mixto: equipo fijo por cable y portátil Wi-Fi

El diseño tiene dos componentes con los mismos instrumentos y los mismos destinos, internos y externos. El A mide por cable, de forma automática, todas las horas de los días hábiles: doce sesiones diarias, dos de ellas con iperf3, a las 10 y a las 17 h, y monitoreo continuo; en la campaña suma unas 170 sesiones y 140 horas. El B mide por Wi-Fi con un portátil, en visitas de treinta minutos a tres espacios de uso común, P1, P2 y P3, en la mañana y en la tarde: seis estratos con al menos cinco visitas cada uno, unas treinta visitas. Cada visita tiene una observación por cable a la misma hora y hacia los mismos destinos, que sirve de control, y así la diferencia estima el aporte del acceso inalámbrico. Las visitas evitan los quince minutos en que el equipo fijo hace iperf3. Las unidades de análisis son la sesión y el intervalo de monitoreo: la franja en A y la visita en B.

## 9. Secuencia fija de una sesión de medición

Cada sesión ejecuta las pruebas en un orden fijo, igual en los dos componentes, que sigue los tres pasos de la RFC 6349: primero la MTU, luego el RTT sin carga y al final el flujo TCP, para que las pruebas que saturan el enlace no alteren las demás. En el equipo fijo, el paso 7 corre a las 10 y a las 17 h; en el portátil, una vez por visita. En paralelo, el monitoreo envía una sonda por segundo a ocho destinos, y en el portátil se lee iw cada segundo. Sobre el UDP: el servidor de Miami dejó de atender el 27 de noviembre; desde el 2 de diciembre la prueba va a uno en Chile, con el mismo RTT, y los dos se analizan por separado.

## 10. Criterios de validez y análisis

Una sesión vale solo si se midió en las condiciones del diseño. Los ocho criterios se agrupan en tres familias: Wi-Fi, sesión y operación desatendida. Lo descartado se conserva con su motivo, y una visita descartada se repite otro día. El análisis tiene cinco pasos: la línea base, con mediana y percentiles; el contraste con Y.1541, en tres valores, porque se mide el RTT; el aporte del Wi-Fi, como diferencia entre cada visita y el cable a la misma hora; la correlación de Spearman entre RSSI, MCS y reintentos y el desempeño, con corrección de Holm; y la matriz de hallazgos, con probabilidad por impacto según NIST SP 800-30.

## 11. Piloto A: el instrumento funcionó sin intervención

El piloto por cable va del 24 al 27 de noviembre. Corrieron las 46 sesiones automáticas previstas, todas completas, y unas 34 horas de monitoreo en diez bloques, aun con cuatro cortes de luz: el equipo se reanudó solo. Quedaron unas 121 000 sondas válidas por destino, sin las ventanas de iperf3, y la MTU efectiva fue de 1500 bytes en las 46 sesiones. Además de validar el instrumento, el piloto dejó tres observaciones medidas desde el extremo, que el protocolo ya incorpora: un DNS dividido para el sistema académico, que lleva a una dirección interna o pública según el resolutor, y por eso el protocolo fija la dirección; y la verificación del certificado de una plataforma de video, que falla siempre. Esta última se describe como lo que se mide: su causa no se puede determinar desde el extremo y se comunicará al área de TI por intermedio del tutor. Estos datos no entran en la línea base.

## 12. Retardo: todos los destinos, bajo el objetivo de 100 ms

Cada barra es el RTT medio hacia un destino, en una escala que termina en 100 ms, el objetivo IPTD de la clase 0: todas quedan lejos del final. La red interna responde en décimas de milisegundo, salvo el segmento del sistema académico (en naranja). La pérdida hacia los externos, de 0,17 a 0,30 %, supera el objetivo de 1 por mil; como es de ida y vuelta, el veredicto es no concluyente hacia 1.1.1.1 y el LMS, y no cumple hacia el servidor iperf3. Más del 90 % de esa pérdida llega en cortes de 3 segundos o más, como los de 41, 33 y 165 segundos; en el servidor iperf3, algo más de la mitad, porque ese servidor tiene cortes propios. La puerta de enlace no perdió ninguna sonda. Si preguntan por su IPDV de 18 ms: en los mismos segundos en que su ping tarda más de 5 ms, DNS-A responde en 0,35 ms, así que el tráfico que la atraviesa no se retrasa; lo más probable es que el enrutador conteste el ping con baja prioridad. Todo es preliminar.

## 13. Capacidad: el límite está más allá del acceso

El enlace negocia 1 Gbit/s, pero el goodput mediano es de 129 Mbit/s de bajada y 85 de subida: se usa un octavo del enlace. Con una eficiencia TCP del 99,9 %, el límite está más allá del acceso. El primer segundo de cada prueba es unas tres veces más rápido: es el comportamiento de un limitador con ráfaga inicial, cuya ubicación no puede determinarse desde el extremo. En los servicios, la fase lenta cambia: la espera del servidor en la plataforma de aprendizaje y la negociación TLS en el sitio institucional. Ampliar el ancho de banda no acortaría esos tiempos.

## 14. Piloto B: tres puntos Wi-Fi por terciles de señal

El 30 de noviembre medí la señal en reposo en seis espacios de uso común, todos en 5 GHz, con un adaptador USB de doble banda. Ningún espacio bajó de −70 dBm: hay muchos puntos de acceso y el portátil se pasa a uno más cercano. Por eso apliqué la regla que el Capítulo II prevé para ese caso: terciles, con límites en −48 y −56 dBm. P1 es la biblioteca (−42), P2 la cafetería (−50) y P3 el pasillo del bloque D (−64); la comparación queda entre −42 y −64 dBm, y lo declaro como limitación. El adaptador no informa el ruido ni la ocupación: la SNR no se mide y el cuarto objetivo usa RSSI, MCS y reintentos.

## 15. Hallazgos preliminares y siguientes pasos

Cuatro hallazgos preliminares, todos del piloto por cable y todavía sin valor de línea base. Primero, la red interna es rápida, salvo el segmento del sistema académico. Segundo, el retardo cumple la norma, pero la pérdida hacia afuera supera el 0,1 %, casi toda por cortes simultáneos, que se repitieron el 30 de noviembre y el 1 de diciembre. Tercero, la capacidad la limita algo más allá del acceso. Cuarto, la fase lenta cambia según el servicio, que es justo lo que el método permite ver. En el calendario: el piloto del portátil ya se hizo el 30 de noviembre y definió los tres puntos; la campaña empezó el 1 de diciembre, día en que el equipo fijo completó sus doce sesiones, y sigue hasta el 19, con unas 30 visitas del portátil; del 22 al 26, la línea base, la correlación y la entrega de los datos al trabajo complementario; y hasta el 9 de enero, el contraste con Y.1541, la matriz de hallazgos y el informe final.

## 16. Preguntas

Agradezco la atención y quedo a disposición del tribunal para las preguntas.
