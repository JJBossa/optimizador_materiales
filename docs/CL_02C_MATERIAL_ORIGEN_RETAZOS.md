# CL-02C · Material de origen de los retazos

La rama parte de `80b5e76a60b7633c1860a8b339352290000b9f7c`, el `main` original que integra CL-02B.

Al persistir una optimización, el nombre de la ficha de biblioteca tiene prioridad. Si el plan se generó desde una medida habitual sin ficha, se congela el nombre de la opción validada en el mismo campo JSON `resultado_extra.material_retazos`. La validación de `board_presets.medida_valida` exige que la clave guardada corresponda a las dimensiones del tablero. Dos tableros con dimensiones idénticas pueden tener materiales distintos según la clave seleccionada.

Las consultas usan primero el nombre congelado. Para un plan anterior sin ficha ni nombre congelado, una clave habitual válida aporta el nombre en memoria. Un plan histórico con ficha de biblioteca y sin nombre congelado muestra **No especificado**. La ficha puede haber cambiado de nombre desde el corte. Una clave ausente, desconocida o incompatible con las dimensiones también deja el material **No especificado**.

El historial muestra el material en el resumen de retazos del primer tablero. Los resultados, las tablas, los visores y las exportaciones PDF, Excel, PNG y de etiquetas comparten la misma lógica de lectura. La identificación de origen se aplica con ambos permisos de costos.

## Verificación

- El formulario generó las seis opciones habituales con cuentas con y sin permiso de costos. Se verificaron el nombre congelado, la clave y la ausencia de ficha y precio en esos resultados.
- Las pruebas cubrieron fichas personalizadas junto a una selección habitual, cambios posteriores en el catálogo, las seis claves históricas y los tableros con medidas coincidentes pero sin clave. Las lecturas del historial y las exportaciones conservaron el registro y los tableros guardados.
- Chromium verificó OSB en escritorio con ficha de biblioteca y en móvil con selección habitual. El recorrido incluyó resultado, historial, visores y descargas de etiquetas. [Prueba de navegador](../cut/cutless/tests/browser/retazos.cjs)
- SQLite local ejecutó 607 pruebas de Django, con 595 aprobadas y 12 omisiones previstas para ese motor. Pasaron 75 pruebas de JavaScript. La comprobación de migraciones confirmó la igualdad del esquema.
- Las seis variantes de CD-01 conservaron exactamente las coordenadas, los costos y las métricas. El SHA-256 de `packing.py` coincide con el de la base en `042490d3ffec1a4edb23b90147f16afb74bf5a1cb898fb03c3566ae965145cea`.

El recorrido de navegador usa el servidor local y las cuentas sintéticas descritas en [CL-01B](CL_01B_VALIDACION_ESPESORES.md#validación). Las pruebas se ejecutaron en bases locales desechables.
