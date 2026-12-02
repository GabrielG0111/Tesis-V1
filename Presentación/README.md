# Presentación

Presentación del Trabajo de Integración Curricular: 16 diapositivas en formato 16:9. Sigue el orden del documento: contexto, propuesta, método, resultados del piloto y cierre.

| Archivo | Qué es |
|---|---|
| `presentacion.pdf` | La presentación lista para proyectar o imprimir, sin las notas del presentador. |
| `notas_del_presentador.md` | Lo que se puede decir en cada diapositiva. |
| `fuente/` | La versión editable: `deck.json` (orden y secciones), `deck.css` (colores y tipografía), `slides/*.html` (una diapositiva por archivo, con su nota en `<aside>`) y `recursos/` (los logos de la universidad; `imagenes.json` dice a qué imagen de la versión en línea corresponde cada uno). |

La versión en línea, para presentar desde el navegador y editarla, es https://claude.ai/artifact/JpGVV6t4nLD46QHMApSXqa. Quién puede abrirla se cambia desde el menú **Compartir**, donde también se descarga como PowerPoint o PDF.

## Datos

- Las diapositivas 11 a 13 usan el piloto por cable completo, del 24/11/2026 a las 09:00 al 27/11/2026 a las 19:00: 46 sesiones automáticas, 15 de ellas con iperf3, y unas 34 h de monitoreo. Los datos se copiaron de Drive el 28/11/2026. Son las mismas cifras del Capítulo III y de la entrega al Tema 2 (`Práctica/entrega_tema2/`).
- Son resultados **preliminares**: el piloto no forma parte de la línea base. El contraste con Y.1541 usa la media del RTT, como define el objetivo IPTD. Hay que actualizarlos con la campaña del 01 al 19/12/2026.
- La diapositiva 14 usa el piloto del componente B del 30/11/2026: la RSSI mediana en reposo de seis espacios, los puntos P1 a P3 por terciles (límites en −48 y −56 dBm, como el Capítulo II) y la verificación del adaptador USB.
- Los destinos aparecen con los códigos de la tesis (GW, DNS-A, DNS-B, DNS-C, SGA-I, LMS), sin direcciones internas.

## Pendiente

- Los colores y el logo son los de la universidad (tercera revisión, P1). Falta confirmar con la coordinación el formato exigido para la defensa y el tiempo de exposición.
- El 01/12/2026 se rediseñó siguiendo la cuarta revisión y la nota de voz del tutor: menos texto, palabras clave, diagramas, íconos y cifras grandes; los detalles pasaron a las notas del presentador. Ya recoge el piloto B, los tres puntos por terciles y el ajuste del OE4 (sin SNR).
- Al cerrar la campaña faltan los resultados del Wi-Fi.

## Cómo actualizarla

Pídele a Claude que edite la versión en línea. Después, que copie de nuevo los archivos a `fuente/` y que regenere `presentacion.pdf` y `notas_del_presentador.md`. No edites solo los archivos de esta carpeta: la versión en línea no los lee.

El PDF se imprime con Chrome sin interfaz a partir de `fuente/`, con los logos de `recursos/` y la fuente de íconos del formato de diapositivas, para que se vea igual que la versión en línea.
