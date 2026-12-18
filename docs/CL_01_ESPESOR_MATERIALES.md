# CL-01 — Gestión del espesor de materiales en CutLess

## Entrega y estado del repositorio

La implementación está en el commit `68ea51c7bf74a15a02abd1837c47a6725f2bb4a8` de `feat/cl-01-espesor-materiales`. La rama parte de `03f1a76ea01d1ea2fe3a046991ec1f857883fb51`, el `main` verificado del fork al iniciar CL-01. El cierre agrega este informe y las evidencias en un commit documental separado. Todas las pruebas se ejecutaron con datos sintéticos en bases locales aisladas. [Fork JJBossa/optimizador_materiales](https://github.com/JJBossa/optimizador_materiales)

## Comportamiento

- El catálogo y Django Admin permiten crear, editar y consultar el espesor opcional. El selector de material completa el campo cuando existe un valor. Al seleccionar otro material se usa su valor, y al elegir uno sin espesor o quitar la selección se limpia el campo.
- Un tablero personalizado admite espesor manual. El campo siempre se expresa en milímetros. Una optimización conserva su valor al reabrirse, editarse o duplicarse, incluso si el catálogo cambió. Un cambio exclusivo del espesor actualiza ese campo y conserva la distribución guardada.
- El resultado, la impresión, el historial, las fichas de plantilla y las exportaciones del plan en PDF y Excel muestran el valor o «No especificado». Las plantillas pueden captar el espesor de una optimización o recibirlo de forma manual. Al reutilizarlas, el valor precarga el formulario.
- Un presupuesto en borrador consulta el espesor de la optimización. La emisión lo conserva como texto decimal en `detalle_emitido` y la consulta y el PDF de nuevas emisiones usan ese valor. Se verificó la lectura de una emisión previa cuyo detalle carece del campo. Su PDF conserva la presentación anterior y el total emitido.

## Modelos y migración

`Material`, `Optimizacion` y `Plantilla` incorporan un `DecimalField` independiente con siete dígitos, tres decimales y valor nulo permitido. Los formularios aceptan punto o coma decimal. El intervalo representable es de 0,001 a 9.999,999 mm y el campo se puede vaciar explícitamente. Se validan la sintaxis y el intervalo, con restricciones de base de datos para proteger el valor al escribir por ORM.

La migración `0012_espesor_materiales` añade las tres columnas y sus restricciones. Conserva nulos los espesores de los registros anteriores, junto con sus relaciones, coordenadas, estadísticas e imágenes. El presupuesto reutiliza su campo JSON de emisión.

Se revisaron el alta del optimizador, la edición de plan, el renombrado, la duplicación, el resultado persistido, el historial, las descargas y la impresión, los flujos desde plantilla y el cierre de presupuestos. El almacenamiento del espesor usa el formulario y los modelos. La geometría, la rotación, la sierra, las áreas, el desperdicio y el costo conservan sus entradas y fórmulas existentes.

## Espesores iniciales de los materiales predefinidos

| Material | Dimensiones (cm) | Espesor inicial (mm) |
| --- | --- | ---: |
| OSB | 122 × 244 | 11,1 |
| MDF | 122 × 244 | 18 |
| MDF | 183 × 244 | 18 |
| Melamina | 183 × 244 | 18 |
| Contrachapado | 122 × 244 | 15 |
| Tablero | 152 × 244 | 18 |

La migración de datos `0013_espesores_materiales_predefinidos` actualiza únicamente `espesor_mm` en las fichas predefinidas con nombre y dimensiones exactos de la tabla y cuyo espesor sea `NULL`. Las dimensiones se comparan en centímetros, que es la unidad interna del catálogo. La migración conserva los valores configurados, los precios, las fichas personalizadas y los registros de optimizaciones históricas, plantillas y presupuestos. Al retroceder a `0012`, los espesores registrados se conservan, ya que el campo admite ediciones posteriores.

En instalaciones nuevas, `crear_materiales_predefinidos` agrega las fichas faltantes y completa los espesores nulos de las fichas correspondientes. Las fichas existentes conservan los demás campos, incluida la descripción. Los valores iniciales se pueden editar desde la administración de materiales. Las ejecuciones posteriores respetan todo espesor vigente.

La regresión de este complemento pasó en SQLite 3.50.4 con 577 pruebas aprobadas y 12 omisiones, y en PostgreSQL 16.2 con 589 aprobadas. Ambas ejecuciones verificaron la migración desde `0012`, la conservación de precios y registros históricos, y la edición de un espesor seguido de una nueva ejecución del comando. También pasaron 83 pruebas de JavaScript. En una instalación vacía de cada motor, el comando dejó exactamente seis fichas con espesor, incluso con dos ejecuciones concurrentes en PostgreSQL. `packing.py` conservó el SHA-256 indicado en este informe.

## Conservación de datos al aplicar 0012

La comprobación de cierre creó los datos desde la aplicación en `03f1a76`, con el esquema hasta `0011`. Con los mismos archivos y bases, `68ea51c` ejecutó la migración `0012` y leyó los registros existentes. Las capturas canónicas de antes y después fueron idénticas en cada motor.

| Datos comparados | Resultado en ambos motores |
| --- | --- |
| Dos optimizaciones CD-01 y sus cuatro tableros | Se conservaron todas las columnas previas, incluidos identificadores, fechas, piezas, coordenadas, áreas, aprovechamiento, rotación, sierra y costos. Cada plan mantiene 2 tableros, 71,55 % de uso y un costo de 57.251 CLP en este escenario. La lectura recuperó la geometría guardada sin ejecutar el recálculo. |
| Tres presupuestos y seis asociaciones a planes | Se conservaron el borrador, el emitido con detalle congelado y el presupuesto legado sin detalle. Sus importes guardados y vigentes fueron 123.251,50 CLP cada uno. El JSON emitido mantuvo todas sus claves y valores. |
| Material, plantilla, contador y archivos | Se conservaron las filas, los enlaces y las referencias. La imagen y los tres PDF de prueba mantuvieron sus hashes SHA-256. El endpoint de descarga devolvió los bytes del PDF legado archivado. |
| Columnas nuevas | Los espesores de los dos planes, el material y la plantilla preexistentes quedaron en `NULL`. |

El ensayo de cierre usa precios y mano de obra con decimales para comprobar su conservación. La comparación geométrica CD-01 de la sección siguiente usa el precio de la guía. [Resultados y hashes de la migración](evidencia/cl01/migracion-0012.json)

## Pruebas

| Comprobación | Resultado |
| --- | --- |
| Django sobre SQLite 3.50.4 | 586 pruebas, 574 aprobadas y 12 omitidas. Las 12 omisiones ya existían en la base. |
| Django sobre PostgreSQL 16.2 | 586 aprobadas. |
| Suite JavaScript y Cloudflare con Node 24 | 83 aprobadas. |
| Regresión focalizada de cierre | SQLite ejecutó 34 casos, con 32 aprobados y 2 omitidos. PostgreSQL aprobó los 34. |
| Migración desde `0011` con datos anteriores | Aprobada en ambos motores. Se conservaron la optimización, el tablero y la referencia al PDF emitido. |
| Chromium en escritorio y móvil | Aprobada a 1440 × 1100 y 390 × 844. Se comprobó el acceso normal, el autocompletado, la limpieza al cambiar de material, el rechazo de cero, la independencia de las unidades, la edición del catálogo, la duplicación y el historial. Se inspeccionaron las capturas y la asociación de la etiqueta y la ayuda con el campo. |
| PDF y Excel | Se comprobó la presentación del PDF y el campo numérico del Excel (`11,1`), junto con los totales de CD-01. El PDF de un presupuesto nuevo incluye el espesor congelado. El generado desde un detalle emitido anterior conserva su presentación previa. |

Las pruebas añadidas cubren altas y cambios de material con y sin valor, formatos válidos e inválidos, administración, espesor manual, edición sin regeneración, duplicación con valor o nulo, plantillas, historial, exportación, presupuestos, autenticación, aislamiento y persistencia histórica. `makemigrations --check --dry-run` confirmó que el estado de los modelos coincide con las migraciones.

## CD-01 antes y después

Se ejecutaron CD-01-R0 y CD-01-R1 con un tablero de 122 × 244 cm, sierra de 3 mm, precio de 25.000 CLP y nueve piezas en el orden de la guía. R0 usa giro desactivado y R1 usa giro activado. La revisión comparó cada variante con su propia referencia de `main` y verificó coordenadas, dimensiones, perímetro, separación de sierra, inventario y métricas con el validador geométrico de la rama local de demostraciones.

| Ejecución | Espesores | Piezas | Tableros | Uso | Área usada | Desperdicio | Costo total | Geometría |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Antes, R0 y R1 | Campo ausente | 9 | 2 | 71,55 % | 42.600 cm² | 16.936 cm² | 50.000 CLP | Válida |
| Después, R0 y R1 | Nulo, 6,35, 11,1 y 18 mm | 9 | 2 | 71,55 % | 42.600 cm² | 16.936 cm² | 50.000 CLP | Válida |

Cada resultado posterior fue idéntico a su referencia, incluida la distribución de cuatro y cinco piezas por tablero, los giros y las coordenadas. Los hashes SHA-256 de los resultados comparados, que incluyen las coordenadas persistidas y las métricas, fueron los siguientes.

- R0 `327347d851e23db6b1a3c5ce47e1832761319efed48563b878a116e035330caf`
- R1 `380b4e87e952a36fb16e06365852a9a6f01acd1a62ee95604ededb2970a7d451`

[Datos y geometría de las diez ejecuciones](evidencia/cl01/CD-01.json)

## Integridad de `packing.py`

`git diff --exit-code origin/main HEAD -- cut/cutless/packing.py` terminó con código 0 y diff vacío. Git devolvió el mismo objeto `10304fdf01525ac9b4d58f2255f157d69332e2e4` para la base y el commit. El SHA-256 del archivo en `main`, `HEAD` y el árbol de trabajo fue `042490d3ffec1a4edb23b90147f16afb74bf5a1cb898fb03c3566ae965145cea`.

## Evidencias visuales

- [Optimizador de escritorio con OSB seleccionado y 11,1 mm precargados](evidencia/cl01/01-optimizador-escritorio.png)
- [Resultado de escritorio de CD-01](evidencia/cl01/02-resultado-escritorio.png)
- [Resultado móvil de CD-01](evidencia/cl01/03-resultado-movil.png)
- [Duplicación móvil con el espesor conservado](evidencia/cl01/04-duplicacion-movil.png)
- [Catálogo con valores explícitos y «No especificado»](evidencia/cl01/05-catalogo-escritorio.png)
- [Primera página del PDF exportado](evidencia/cl01/06-pdf-resumen.png)
- [PDF del plan](evidencia/cl01/plan-CD-01.pdf) y [Excel del plan](evidencia/cl01/plan-CD-01.xlsx)

## Riesgos y límites

La creación de restricciones puede requerir reconstrucción de tablas en SQLite y bloqueos de esquema en PostgreSQL. La validación se hizo con bases locales. Queda por medir la duración con un volumen equivalente al de producción. La revisión móvil corresponde a emulación de Chromium. Los registros históricos muestran «No especificado» hasta que se les asigne un valor de forma expresa. Los costos históricos se contrastaron en las dos bases locales con datos sintéticos.

## Alcance de las evidencias

Las capturas corresponden a Chromium con una cuenta de demostración. Los ejemplos de PDF y Excel, la geometría CD-01 y las huellas de la migración se obtuvieron de los escenarios sintéticos de este informe. La revisión de publicación abarcó el diff, los archivos versionados y el contenido y los metadatos de las evidencias binarias. Gitleaks no detectó secretos en los cambios de CL-01 ni en los textos extraídos de las evidencias. Los tres avisos al escanear el árbol completo correspondieron a valores ficticios en pruebas preexistentes, idénticas a las de la rama base.

## Archivos modificados

La siguiente lista corresponde al diff del commit funcional respecto de la base. `A` indica un archivo añadido y `M` uno modificado.

```text
M	cut/cutless/admin.py
A	cut/cutless/espesor.py
M	cut/cutless/exports/excel.py
M	cut/cutless/exports/pdf.py
M	cut/cutless/forms/materials.py
M	cut/cutless/forms/numeros.py
M	cut/cutless/forms/optimization.py
M	cut/cutless/forms/plantillas.py
A	cut/cutless/migrations/0012_espesor_materiales.py
M	cut/cutless/models.py
A	cut/cutless/static/cutless/js/espesor-material.js
M	cut/cutless/templates/cutless/crear_material.html
M	cut/cutless/templates/cutless/crear_plantilla.html
M	cut/cutless/templates/cutless/detalle_presupuesto.html
M	cut/cutless/templates/cutless/editar_material.html
M	cut/cutless/templates/cutless/editar_optimizacion.html
M	cut/cutless/templates/cutless/editar_plantilla.html
M	cut/cutless/templates/cutless/eliminar_material.html
M	cut/cutless/templates/cutless/historial.html
M	cut/cutless/templates/cutless/historial_cliente.html
M	cut/cutless/templates/cutless/historial_costos.html
M	cut/cutless/templates/cutless/imprimir_plan_corte.html
A	cut/cutless/templates/cutless/includes/espesor-field.html
M	cut/cutless/templates/cutless/index.html
M	cut/cutless/templates/cutless/lista_materiales.html
M	cut/cutless/templates/cutless/lista_plantillas.html
M	cut/cutless/templates/cutless/resultado.html
A	cut/cutless/templatetags/espesor.py
A	cut/cutless/tests/test_espesor_materiales.py
M	cut/cutless/tests/test_limites_descripciones.py
M	cut/cutless/views/optimization.py
M	cut/cutless/views/plantillas.py
```
