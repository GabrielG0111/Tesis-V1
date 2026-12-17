# Presentación

Presentación del Trabajo de Integración Curricular: 16 diapositivas en formato 16:9. Sigue el orden del documento: contexto, propuesta, método, resultados parciales de la campaña y cierre.

## Versión principal: la presentación web (`web/`)

Desde el 02/12/2026, la presentación que se proyecta es la versión web. Tiene el formato que pidió el tutor, como la presentación de referencia que envió: barra superior con el logo, fondo con franjas diagonales y la silueta de una red, títulos con la palabra clave en morado, animaciones en cascada, cifras que cuentan, barras que crecen, pantallas de transición entre capítulos y un panel de notas con cronómetro.

**Cómo abrirla:** doble clic en `web/index.html`. Funciona **sin internet**, porque las fuentes, la biblioteca de animación (GSAP 3.12.5) y los logos están dentro de la carpeta. Se recomienda Chrome o Edge. Para la defensa, lleva la carpeta `web/` completa en una memoria USB.

| Tecla | Qué hace |
|---|---|
| → , Espacio, Av Pág | Siguiente diapositiva (sirve también con un control de presentaciones) |
| ← , Re Pág | Diapositiva anterior |
| Inicio / Fin | Primera / última |
| F | Pantalla completa |
| P | Notas del presentador y cronómetro (aparecen en la misma pantalla: úsalo solo si el proyector no muestra tu pantalla) |
| M | Pausar el movimiento |
| H | Ocultar la barra superior |
| ? | Atajos de teclado |

Para abrir una diapositiva concreta, añade `?d=8` al final de la dirección. Con `?imprimir`, la página muestra todas las diapositivas sin animación, una por página: así se genera `presentacion.pdf`.

| Archivo | Qué es |
|---|---|
| `web/index.html` | Las 16 diapositivas y sus notas (`<aside class="notas">`). |
| `web/css/estilos.css` | Colores, tipografía y diseño. |
| `web/js/presentacion.js` | Navegación, animaciones, notas, cronómetro e impresión. |
| `web/vendor/gsap.min.js` | Biblioteca de animación GSAP 3.12.5 (licencia estándar de GreenSock, gratuita). |
| `web/fuentes/` | Inter, Space Grotesk y JetBrains Mono (Google Fonts, licencia OFL). |
| `web/recursos/` | Logos de la universidad. |
| `presentacion.pdf` | Las 16 diapositivas sin animación, para imprimir, enviar o tener de respaldo. Se genera desde `web/index.html?imprimir`. |
| `notas_del_presentador.md` | Las notas de cada diapositiva, tomadas de `web/index.html`. |

El diseño y el código son propios: la referencia solo se usó como modelo de formato. No se copió su código ni su contenido.

## Versión en línea (Vercel): pausada

Del 02/12 al 17/12/2026 la carpeta `web/` estuvo publicada en Vercel (proyecto `tfg-red-ies-g7k2`, plan gratuito). El tutor pidió retirarla o restringirla (quinta revisión, P1), y como el plan gratuito no permite poner contraseña, el proyecto está **pausado** desde el 17/12/2026: los enlaces responden con un error 503. **No la vuelvas a publicar** sin el visto bueno del tutor. Para mostrarla, usa la carpeta `web/` en una memoria USB o envía `presentacion.pdf`.

## Versión anterior: deck de Claude (`fuente/`)

`fuente/` guarda el deck de 16 diapositivas publicado en Claude (https://claude.ai/artifact/JpGVV6t4nLD46QHMApSXqa), con el mismo contenido al 02/12/2026 pero sin el formato web. Ya no es la versión principal y no se actualizará.

## Datos

- Las diapositivas 11 a 13 y la 15 usan la **campaña** del 01 al 16/12/2026: 87 sesiones de 144, 71 h de monitoreo válido y 14 sesiones con iperf3 (10 y 17 h). Son las cifras del Capítulo III, que salen de `Práctica/analisis/` (`Escrito/Capítulos/resultados/`), salvo tres que se calcularon aparte con los mismos datos: los tiempos por servicio, la eficiencia TCP con el retardo por búfer, y la parte de la pérdida que cae en cortes de 3 s o más (99 % en SGA-I, del 76 al 81 % en 1.1.1.1 y el LMS, 58 % en el servidor iperf3).
- La diapositiva 14 usa el piloto del componente B del 30/11/2026: la RSSI mediana en reposo de seis espacios, los puntos P1 a P3 por terciles (límites en −48 y −56 dBm, como el Capítulo II) y la verificación del adaptador USB. Desde el 15/12, P2 se mide en el laboratorio.
- Son resultados **preliminares**: hay que actualizarlos al cerrar la campaña, el 22/12/2026.
- Los destinos aparecen con los códigos de la tesis (GW, DNS-A a DNS-D, SGA-I, LMS), sin direcciones internas.

## Pendiente

- Confirmar con la coordinación el tiempo de exposición. El guion de la guía de predefensa dura unos 13 a 14 minutos.
- Al cerrar la campaña, actualizar las diapositivas 11 a 13 y la 15, y añadir los resultados del Wi-Fi y de la prueba de control.
