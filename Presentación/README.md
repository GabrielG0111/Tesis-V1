# Presentación

Presentación del Trabajo de Integración Curricular: 15 diapositivas en formato 16:9. Sigue el orden del documento: contexto, propuesta, método, resultados del piloto y cierre.

| Archivo | Qué es |
|---|---|
| `presentacion.pdf` | La presentación lista para proyectar o imprimir, sin las notas del presentador. |
| `notas_del_presentador.md` | Lo que se puede decir en cada diapositiva. |
| `fuente/` | La versión editable: `deck.json` (orden y secciones), `deck.css` (colores y tipografía) y `slides/*.html` (una diapositiva por archivo, con su nota en `<aside>`). |

La versión en línea, para presentar desde el navegador y editarla, es https://claude.ai/artifact/JpGVV6t4nLD46QHMApSXqa. Es privada: para que la abra otra persona hay que compartirla desde el menú **Compartir**. Desde ahí también se descarga como PowerPoint o PDF.

## Datos

- Las diapositivas 11 a 13 usan el piloto por cable del 24/11/2026 a las 09:00 al 27/11/2026 a las 12:00: 40 sesiones automáticas y unas 29 h de monitoreo. Los datos se copiaron de Drive el 27/11/2026.
- Son resultados **preliminares**: el piloto no forma parte de la línea base. Hay que actualizarlos con la campaña del 01 al 19/12/2026.
- Los destinos aparecen con los códigos de la tesis (GW, DNS-A, DNS-B, DNS-C, SGA-I, LMS), sin direcciones internas.

## Pendiente

- Las diapositivas 8 a 10 y 14 describen el componente B como en los Capítulos I a III: Wi-Fi con un adaptador USB en el equipo fijo (punto W), desde el 30/11/2026. Faltan los datos de la instalación (modelo del adaptador, señal del punto W y Tabla 7) y, al cerrar la campaña, los resultados del Wi-Fi.

## Cómo actualizarla

Pídele a Claude que edite la versión en línea. Después, que copie de nuevo los archivos a `fuente/` y que regenere `presentacion.pdf` y `notas_del_presentador.md`. No edites solo los archivos de esta carpeta: la versión en línea no los lee.
