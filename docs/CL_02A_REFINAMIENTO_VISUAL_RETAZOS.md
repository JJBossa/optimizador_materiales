# CL-02A · Refinamiento visual de retazos

La rama `feat/cl-02a-refinamiento-visual-retazos` parte de `f68850fbb7a93430f2f9dfc8e31090d9783826fa`, el `main` del repositorio original que integra CL-02.

## Planos y filtros

El plano dibuja la referencia en la primera línea y las medidas en la segunda, en la unidad guardada. El ajuste prueba la orientación horizontal y vertical de cada rectángulo. Solo incluye la segunda línea si cabe con un tamaño legible. Las zonas pequeñas conservan su referencia y las medidas completas siguen en el título del SVG y en el detalle del tablero. El rótulo usa hasta cinco cifras significativas para mantener una lectura compacta. El cálculo geométrico y las tablas conservan su precisión previa.

El resultado, las miniaturas del historial y los visores comparten el SVG. La impresión, el PDF y el PNG usan los mismos criterios de ajuste con el tamaño de su soporte. En la impresión del plan, la tabla de retazos acompaña al dibujo. El flujo de selección y el PDF A4 de etiquetas siguen disponibles desde el resultado y sus visores.

**Filtrar retazos** se abre bajo el resumen de cada tablero. Empieza cerrado y describe el efecto de los mínimos. **Limpiar filtros** borra el ancho y el alto mínimos, restaura la lista y recupera la opacidad de las zonas atenuadas. Al cerrar el apartado se conserva el filtro activo.

## Comprobaciones

| Comprobación | Resultado |
| --- | --- |
| Django con SQLite local | 604 pruebas, 592 aprobadas y 12 omisiones del motor |
| JavaScript | 75 pruebas aprobadas |
| Chromium en escritorio y móvil | Resultado, miniatura e historial ampliado, visor del resultado, filtro cerrado, ambos mínimos, limpieza, impresión y descargas individuales y múltiples de etiquetas. Plan en cm en escritorio y en mm en móvil. |
| Rótulos | Comprobaciones de cm, mm, m, in y ft. Revisión visual del PDF vectorial, PNG e impresión del navegador, incluida una medida vertical. |
| Persistencia | `makemigrations --check --dry-run` sin cambios. Las comprobaciones usaron bases locales desechables. |

Las seis variantes de CD-01 coincidieron byte a byte con la ejecución de CL-02 en el formulario. El comparativo incluye la geometría guardada, las métricas y el costo. Ambas ejecuciones tienen el SHA-256 `c9a0fe43d580952a1122faed13fea9ad2a71d8b0b09eadcb289df9d06e706cc8`. El SHA-256 de `cut/cutless/packing.py` en la base y en la rama coincide en `042490d3ffec1a4edb23b90147f16afb74bf5a1cb898fb03c3566ae965145cea`. [Referencia de CD-01](evidencia/cl02/cd01-validacion.json)

El recorrido reproducible usa el servidor local y las cuentas sintéticas de [CL-01B](CL_01B_VALIDACION_ESPESORES.md#validación). Con ese entorno, ejecuta `node cut/cutless/tests/browser/retazos.cjs`. Define `CUTLESS_TEST_EVIDENCE` para guardar capturas y exportaciones.
