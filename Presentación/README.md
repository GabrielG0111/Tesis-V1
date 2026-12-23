# Presentación

Presentación del Trabajo de Integración Curricular: 20 diapositivas en formato 16:9. Sigue el orden del documento: contexto, propuesta, método, resultados y cierre.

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
| `web/index.html` | Las 20 diapositivas y sus notas (`<aside class="notas">`). |
| `web/css/estilos.css` | Colores, tipografía y diseño. |
| `web/js/cifras.js` | Las cifras de los resultados. **Generado** por `Práctica/analisis/cifras_presentacion.py`: no lo edites a mano. |
| `web/js/presentacion.js` | Navegación, animaciones, notas, cronómetro e impresión. |
| `web/vendor/gsap.min.js` | Biblioteca de animación GSAP 3.12.5 (licencia estándar de GreenSock, gratuita). |
| `web/fuentes/` | Inter, Space Grotesk y JetBrains Mono (Google Fonts, licencia OFL). |
| `web/recursos/` | Logos de la universidad. |
| `presentacion.pdf` | Las 20 diapositivas sin animación, para imprimir, enviar o tener de respaldo. Se genera desde `web/index.html?imprimir`. |
| `notas_del_presentador.md` | Las notas de cada diapositiva, tomadas de `web/index.html`, con las cifras puestas. También generado. |

El diseño y el código son propios: la referencia solo se usó como modelo de formato. No se copió su código ni su contenido.

## Versión en línea (Vercel): pausada

Del 02/12 al 17/12/2026 la carpeta `web/` estuvo publicada en Vercel (proyecto `tfg-red-ies-g7k2`, plan gratuito). El tutor pidió retirarla o restringirla (quinta revisión, P1), y como el plan gratuito no permite poner contraseña, el proyecto está **pausado** desde el 17/12/2026: los enlaces responden con un error 503. **No la vuelvas a publicar** sin el visto bueno del tutor. Para mostrarla, usa la carpeta `web/` en una memoria USB o envía `presentacion.pdf`.

## Versión anterior: deck de Claude (`fuente/`)

`fuente/` guarda el deck de 16 diapositivas publicado en Claude (https://claude.ai/artifact/JpGVV6t4nLD46QHMApSXqa), con el mismo contenido al 02/12/2026 pero sin el formato web. Ya no es la versión principal y no se actualizará.

## Datos

- Las diapositivas de resultados (11 a 14 y 16 a 19) toman sus cifras de `web/js/cifras.js`, que sale del mismo análisis que las tablas de la tesis. En `index.html`, una cifra se pide con `data-c="Nombre"`; una barra, con `data-ancho`, `data-rango` o `data-pos`. Si la página pide una cifra que el análisis no produce, el programa se detiene y la nombra.
- Para rehacer todo (análisis, tesis, cifras, notas y `presentacion.pdf`): `Práctica/analisis/recalcular.sh`.
- Orden de los resultados: 11 campaña, 12 retardo y pérdida (OE2 y OE5), 13 capacidad y ruta (OE2), 14 capturas (OE3), 15 piloto del componente B, 16 Wi-Fi y prueba de control, 17 correlación (OE4, exploratoria), 18 conclusiones, 19 recomendaciones y siguientes pasos.
- La diapositiva 15 usa el piloto del 30/11/2026 y no cambia: la RSSI mediana en reposo de seis espacios, los puntos P1 a P3 por terciles y la verificación del adaptador USB.
- Los destinos aparecen con los códigos de la tesis (GW, DNS-B, SGA-I, LMS), sin direcciones internas.

## Pendiente

- Confirmar con la coordinación el tiempo de exposición. Con 20 diapositivas, el guion pasa de los 14 minutos de la versión anterior. Si hay que acortar, las que mejor se pueden saltar son la 7, la 10 y la 15.
- Al cerrar las visitas de enero: correr `recalcular.sh`, releer lo que **interpreta** las cifras (diapositivas 16, 17 y 18: «ningún par es significativo», «faltan visitas de la tarde», «falta separar el adaptador») y quitar el calendario de la 19.
