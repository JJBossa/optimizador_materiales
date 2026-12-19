# CL-02B · Ajuste responsivo de dimensiones de retazos

La rama parte de `0484b87b0e83a6fea8c35ecfb6af7d797fdca655`, el `main` original que integra CL-02A.

Los rótulos web se ajustan a partir de la escala real del SVG y el ancho de los glifos en la fuente del plano. Se comparan las orientaciones horizontal y vertical, con una altura mínima de 9 píxeles CSS para la línea de medidas. El tamaño máximo sigue el tamaño de las cotas y las descripciones de las piezas del tablero. Cuando el rectángulo solo admite la referencia, las dimensiones completas siguen disponibles en el título del SVG y en la tabla.

Un observador mide de nuevo el plano al redimensionar la ventana, cambiar de tablero o aplicar zoom. Las miniaturas y los visores se ajustan por separado. El HTML inicial muestra las referencias y la tabla. El PDF vectorial, el PNG y la impresión aplican el ajuste de CL-02A según sus dimensiones de salida.

## Verificación

- En Chromium, el tablero de CD-01 con R01, R02, R03 y R04 mostró las cuatro medidas en escritorio a 1280 y 1440 píxeles. R01 se dibujó en vertical. El recorrido comprueba que las dos líneas quedan separadas dentro de su rectángulo y que el ajuste se actualiza al pasar a 390 píxeles, volver a escritorio, abrir los visores y ampliar o reducir el zoom.
- El recorrido usa centímetros en escritorio y milímetros en móvil. También cubre la miniatura del historial, el PDF, el PNG, la impresión y la descarga individual y múltiple de etiquetas. [Prueba de navegador](../cut/cutless/tests/browser/retazos.cjs)
- SQLite local ejecutó 604 pruebas de Django, con 592 aprobadas y 12 omisiones previstas para ese motor. Pasaron 75 pruebas de JavaScript.
- Las seis variantes guardadas de CD-01 coincidieron byte a byte con CL-02A al comparar geometría, métricas y costos. La huella SHA-256 de `packing.py` en la base y en la rama fue `042490d3ffec1a4edb23b90147f16afb74bf5a1cb898fb03c3566ae965145cea`.

Para repetir el recorrido, usa el servidor local y las cuentas sintéticas descritas en [CL-01B](CL_01B_VALIDACION_ESPESORES.md#validación), con `node cut/cutless/tests/browser/retazos.cjs`. Define `CUTLESS_TEST_EVIDENCE` para guardar las capturas y exportaciones.
