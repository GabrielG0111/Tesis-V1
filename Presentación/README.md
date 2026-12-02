# Presentación

Presentación del Trabajo de Integración Curricular: 16 diapositivas en formato 16:9. Sigue el orden del documento: contexto, propuesta, método, resultados de los pilotos y cierre.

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

## Versión en línea (Vercel)

Desde el 02/12/2026 la misma carpeta `web/` está publicada en **https://tfg-red-ies-g7k2.vercel.app**. Es el proyecto `tfg-red-ies-g7k2` de la cuenta de Vercel de Gabriel, en el plan gratuito. Solo la tienen Gabriel y el tutor: no se comparte en otros lugares.

- Con el plan gratuito no se puede poner contraseña: cualquiera que tenga el enlace puede abrirla. Para que los buscadores no la indexen, lleva `<meta name="robots">`, `robots.txt` y la cabecera `X-Robots-Tag` en `vercel.json`.
- Para actualizarla después de cambiar `web/`, ejecuta desde `Presentación/web/`:
  `PATH=~/.local/opt/node/bin:$PATH npx --yes vercel@latest deploy --prod --yes`.
  La primera vez en otra computadora hace falta `vercel login` y `vercel link --project tfg-red-ies-g7k2`.
- `.vercelignore` y `.gitignore` dejan fuera `.vercel/` y los archivos `.env*`, que la herramienta de Vercel puede crear con credenciales.
- Para la defensa, la copia más segura sigue siendo la de la memoria USB, que no depende de internet.

## Versión anterior: deck de Claude (`fuente/`)

`fuente/` guarda el deck de 16 diapositivas publicado en Claude (https://claude.ai/artifact/JpGVV6t4nLD46QHMApSXqa), con el mismo contenido al 02/12/2026 pero sin el formato web. Ya no es la versión principal y no se actualizará.

## Datos

- Las diapositivas 11 a 13 usan el piloto por cable completo, del 24/11/2026 a las 09:00 al 27/11/2026 a las 19:00: 46 sesiones automáticas, 15 de ellas con iperf3, y unas 34 h de monitoreo. Son las mismas cifras del Capítulo III y de la entrega al Tema 2 (`Práctica/entrega_tema2/`).
- La diapositiva 14 usa el piloto del componente B del 30/11/2026: la RSSI mediana en reposo de seis espacios, los puntos P1 a P3 por terciles (límites en −48 y −56 dBm, como el Capítulo II) y la verificación del adaptador USB.
- La pérdida hacia los destinos externos (0,17 a 0,30 %) **supera** el objetivo de 0,1 %; hacia 1.1.1.1 y el LMS, más del 90 % llega en cortes de 3 s o más (revisado con el monitoreo del piloto).
- Son resultados **preliminares**: los pilotos no forman parte de la línea base. Hay que actualizarlos con la campaña del 01 al 19/12/2026.
- Los destinos aparecen con los códigos de la tesis (GW, DNS-A a DNS-D, SGA-I, LMS), sin direcciones internas.

## Pendiente

- Confirmar con la coordinación el tiempo de exposición. El guion de la guía de predefensa dura unos 13 a 14 minutos.
- Al cerrar la campaña, añadir los resultados del Wi-Fi.
