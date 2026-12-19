# CL-02 · Identificación y etiquetado de retazos

La rama `feat/cl-02-identificacion-etiquetado-retazos` parte de `abd24a606106ecff9ac5436aae00a4fa5f3ece71`, el `main` de `gy0kuroo/optimizador_materiales` verificado al iniciar el trabajo. Esta revisión de partida ya integra CL-01, CL-01A, CL-01B, CL-01C y CL-01D.

## Uso

En el resultado y en los visores ampliados, los retazos aparecen rayados y llevan referencias `R01`, `R02`, etc. El apartado **Retazos del tablero** está debajo del detalle de piezas y muestra el material, ancho, alto, espesor, superficie, cantidad y total del tablero. En el historial, la tarjeta muestra el total del primer tablero y su visor permite recorrer los demás.

Los mínimos de ancho y alto se aplican a cada tablero en la unidad guardada. El filtro actualiza el recuento y la superficie visibles y atenúa en el plano las zonas excluidas. Los informes PDF, Excel y PNG incluyen la lista completa. La hoja **Retazos** suma por tablero y permite filtrar sus columnas numéricas.

**Imprimir etiquetas** abre la selección de todos los tableros de la optimización. Las casillas permiten marcar una, varias o todas las opciones visibles. El PDF coloca hasta doce etiquetas de 91 × 42 mm por página A4. Se imprime al 100 %. Cada etiqueta incluye el logotipo, la referencia completa, el material, las dimensiones, el espesor en milímetros, la superficie y el tablero de origen.

## Geometría e identidad

`board_presentation.py` ya calculaba el complemento de las piezas y la reserva de sierra para rayar el plano horizontal. CL-02 conserva ese cálculo de presentación. Lee `resultado_extra.vistas_web`, aplica `reserva_sierra` sobre las coordenadas guardadas y gira las reservas con la misma transformación que aplica al dibujo de las piezas. Los cortes verticales delimitan franjas con ocupación constante. En cada franja se toma el complemento de la unión de las reservas. Dos intervalos solo se unen si sus límites coinciden y las franjas son contiguas. La precisión mínima del barrido es de `10⁻⁷ cm`.

Los rectángulos se numeran por coordenada vertical y luego horizontal, en la orientación del plano. Los identificadores completos siguen el formato `OPT-0006-V3D5437A9BB1F3AD3-T01-R01`. El sello de revisión se deriva de la identidad persistida, la fecha de generación y el espesor guardado. La fecha de creación sirve para los resultados antiguos sin fecha de generación. Tanto un recálculo persistido como una corrección de espesor de CL-01A producen una referencia de revisión distinta. El servidor verifica la revisión, el propietario y cada referencia al solicitar el PDF.

Un sobrante irregular puede dar lugar a varios rectángulos, incluso contiguos. Todos se presentan como **potencialmente reutilizables**. Su recuperación física depende de la secuencia de corte, del estado del material y de la comprobación en taller. En zonas muy estrechas, la referencia se ajusta al espacio disponible. El visor ampliado, el título de la zona y la tabla permiten localizarla.

## Integridad histórica

Las consultas y descargas leen las coordenadas, la sierra, la unidad y el espesor ya guardados. Para los resultados nuevos, el nombre del material se congela en el JSON existente al persistir el plan. En resultados anteriores con un vínculo a una ficha editable, ese vínculo por sí solo es insuficiente para reconstruir el nombre histórico. La interfaz y las etiquetas muestran **No especificado** cuando falta el material histórico o el espesor.

Si faltan coordenadas fiables, CutLess avisa que es imposible identificar los retazos. Cuando hay una imagen antigua, el visor la usa como respaldo y la descarga PNG añade el aviso encima de sus píxeles. El informe PDF y el Excel consignan el mismo estado. La verificación con archivos históricos confirmó que sus bytes y sus registros se conservaron tras las consultas y descargas.

## Validación

| Entorno | Resultado |
| --- | --- |
| Django con SQLite 3.50.4 | 602 ejecutadas, 590 aprobadas y 12 omisiones previstas para SQLite |
| Django con PostgreSQL 16.16 | 602 pruebas aprobadas |
| JavaScript | 75 pruebas aprobadas |
| Suite de validación comparativa | 10 pruebas aprobadas |
| Chromium 156 | CL-02 en escritorio de 1440 × 1100 con costos y móvil de 390 × 844 sin costos. Los recorridos CL-01A/B/D y CL-01C cubrieron ambos permisos y tamaños. |
| Esquema | `manage.py check` y `makemigrations --check --dry-run` correctos |

Las pruebas de CL-02 cubren la unión de reservas de sierra, el giro del plano, los límites del tablero, la ausencia de solapamientos, el área, la estabilidad de referencias, los tableros llenos, los vacíos y los retazos estrechos. También cubren datos históricos incompletos, etiquetas individuales y múltiples, paginación, una selección de una revisión anterior, permiso de costos y acceso cruzado entre cuentas. Todas las bases y los materiales usados en la validación fueron desechables.

Para ejecutar las suites desde la raíz, configura primero una base local desechable.

```bash
python cut/manage.py test cutless.tests usuarios --noinput
python cut/manage.py check
python cut/manage.py makemigrations --check --dry-run
node --test cut/cutless/tests/js/*.test.cjs cut/cutless/tests/*.test.cjs cut/usuarios/tests_js/*.test.cjs
python -m unittest discover -s tools/validacion_comparativa/tests
```

El recorrido de navegador usa las cuentas y variables de [CL-01B](CL_01B_VALIDACION_ESPESORES.md#validación). Con el servidor local en marcha, ejecuta `node cut/cutless/tests/browser/retazos.cjs`. `CUTLESS_TEST_EVIDENCE` indica el directorio para las capturas y descargas sintéticas.

## CD-01

El formulario se ejecutó en el `main` de partida y en la rama con rotación activada y desactivada y con espesor ausente, 11,1 mm y 18 mm. Los seis resultados guardados coincidieron byte a byte al comparar distribuciones, coordenadas, dimensiones, costos y métricas. Cada variante usó 2 tableros, 42.600 cm² de área de piezas, 16.936 cm² de desperdicio, 71,55 % de aprovechamiento guardado y un costo de 50.000 CLP.

`tools/validacion_comparativa/ejecutar_demostrativos.py --sesion <directorio-nuevo>` reprodujo además los 97 pares y 194 resultados publicados, incluidos CD-01-R0 y CD-01-R1. Se compararon los resultados de ambos motores y se verificó la igualdad byte a byte de la traza. Los tiempos de ejecución quedaron fuera de esa comparación.

SHA-256 de `cut/cutless/packing.py` en ambas revisiones: `042490d3ffec1a4edb23b90147f16afb74bf5a1cb898fb03c3566ae965145cea`. [Informe de comparación y huellas](evidencia/cl02/cd01-validacion.json)

## Evidencias

- Resultado con plano identificado y tabla, en escritorio y móvil. [Escritorio](evidencia/cl02/resultado-escritorio.png) · [Móvil](evidencia/cl02/resultado-movil.png)
- Plano ampliado desde el historial y selección de etiquetas. [Visor del historial](evidencia/cl02/visor-historial.png) · [Selección](evidencia/cl02/seleccion-etiquetas.png)
- Exportaciones del mismo resultado de escritorio. [PDF del plan](evidencia/cl02/plan-identificado.pdf) · [PNG del tablero](evidencia/cl02/plano-identificado.png) · [Excel con hoja Retazos](evidencia/cl02/tabla-retazos.xlsx)
- Una etiqueta y ocho etiquetas de dos tableros. [PDF individual](evidencia/cl02/etiqueta-individual.pdf) · [PDF múltiple](evidencia/cl02/etiquetas-multiples.pdf)
