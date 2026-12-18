# CL-01C · Visualización integral del espesor

La rama `feat/cl-01c-visualizacion-espesor` parte de `f6dd6e3`, el `main` original que integra CL-01B mediante el PR #53. El espesor proviene de `Optimizacion.espesor_mm` y se presenta en milímetros. Los valores ausentes se muestran como «No especificado».

## Presentación

| Superficie | Cambio |
| --- | --- |
| Resultados | «Dimensiones del tablero» y «Espesor de tablero» tienen indicadores contiguos en el resumen y filas en detalles técnicos. |
| Planos y visores | El espesor se muestra junto al plano, fuera del área de dibujo. Las cotas conservan los valores y la unidad del ancho y el alto. El visor del resultado y el del historial mantienen la etiqueta visible al ampliar o recorrer el plano. |
| Historial | Las optimizaciones muestran las dimensiones en la unidad guardada y el espesor en mm. El visor y el resultado enlazado usan el espesor de esa optimización. |
| Tablas de piezas | La columna «Espesor (mm)» se añade al resultado, los visores y la impresión. Las listas antiguas que solo conservan las piezas solicitadas muestran el mismo valor histórico. |
| PDF | El espesor figura en la información general, la configuración, la lista de piezas y la cabecera de cada plano. Los planos vectoriales incluyen también la columna en el detalle por tablero. |
| Excel | El resumen y la columna de la hoja «Piezas» usan el espesor histórico. Las celdas con un valor especificado son numéricas. Los encabezados de ancho y alto indican la unidad guardada. |
| PNG | El plano y su tabla incluyen el espesor. En descargas de resultados antiguos con solo una imagen guardada, se genera en memoria una cabecera sobre los píxeles originales. |
| Impresión | Cada tablero muestra sus dimensiones y espesor junto al plano y en la lista de piezas. |

Los documentos ya emitidos y los archivos originales conservan su contenido. Las exportaciones nuevas usan la presentación actual a partir del plan guardado. Las comprobaciones de integridad verifican que cambiar el catálogo no cambia el espesor de los planes previos y que abrir o exportar un resultado persistido no modifica sus datos. El cambio no requiere migraciones.

## Validación

| Entorno | Resultado |
| --- | --- |
| SQLite 3.50.4 | 581 pruebas aprobadas y 12 omisiones previstas para este motor. |
| PostgreSQL 16.2 | 593 pruebas aprobadas. |
| JavaScript y validación comparativa | 83 y 10 pruebas aprobadas, respectivamente. |
| Chromium 156 | Escritorio de 1440 × 1100 y móvil emulado de 390 × 844, cada uno con y sin permiso de costos. |

El recorrido de Chromium creó planes en metros, milímetros y centímetros con 11,1 mm, 18 mm y espesor ausente. Comprobó indicadores, cotas, tabla, visores, impresión, las tres descargas, edición y duplicación. Se repitió el recorrido de CL-01B para comprobar los seis tableros predefinidos y la recuperación de formularios. Las pruebas Django comprobaron también una edición posterior del catálogo, el Excel numérico, el texto del PDF y la descarga PNG histórica.

Para reproducir el recorrido usa la base, las cuentas sintéticas y las variables descritas en [CL-01B](CL_01B_VALIDACION_ESPESORES.md), y ejecuta `node cut/cutless/tests/browser/visualizacion-espesor.cjs`. `CUTLESS_TEST_EVIDENCE` permite guardar imágenes y exportaciones de prueba en un directorio de trabajo. [Recorrido de Chromium](../cut/cutless/tests/browser/visualizacion-espesor.cjs)

## Independencia geométrica en CD-01

Se ejecutó [CD-01](CL_01_ESPESOR_MATERIALES.md#cd-01-antes-y-después) en el `main` de partida y en la rama de trabajo, mediante el formulario de optimización. En cada revisión se compararon las variantes con y sin giro, usando espesor ausente, 11,1 mm y 18 mm. Se mantuvieron las nueve piezas, los tableros de 122 × 244 cm, la sierra de 3 mm y el precio de 25.000 CLP por tablero.

En cada variante coincidieron exactamente las coordenadas, dimensiones, orientaciones, sobrantes, costos y métricas antes y después. El validador geométrico comprobó inventario, límites, solapamiento y separación.

| Variante | Piezas | Tableros | Aprovechamiento | Área usada | Desperdicio | Costo |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| R0, sin giro | 9 | 2 | 71,55334587 % | 42.600 cm² | 16.936 cm² | 50.000 CLP |
| R1, con giro | 9 | 2 | 71,55334587 % | 42.600 cm² | 16.936 cm² | 50.000 CLP |

La huella del resultado geométrico y económico es `327347d851e23db6b1a3c5ce47e1832761319efed48563b878a116e035330caf` para R0 y `380b4e87e952a36fb16e06365852a9a6f01acd1a62ee95604ededb2970a7d451` para R1. La huella SHA-256 de `cut/cutless/packing.py` coincide entre ambas revisiones: `042490d3ffec1a4edb23b90147f16afb74bf5a1cb898fb03c3566ae965145cea`.

## Evidencias visuales

- [Resultado en escritorio con el resumen y la tabla](evidencia/cl01c/resultado-escritorio.png)
- [Visor del resultado en móvil sin permiso de costos](evidencia/cl01c/visor-movil.png)
- [Visor desde el historial](evidencia/cl01c/visor-historial.png)
- [Plano y lista de piezas en PDF](evidencia/cl01c/pdf-plano.png)
- [Plano y tabla de la versión imprimible](evidencia/cl01c/impresion.png)
- [Exportación PNG con espesor en el plano y en la tabla](evidencia/cl01c/plan.png)
