# CL-01A · Espesor de tablero y medidas habituales

La rama `feat/cl-01a-correccion-espesor` parte del `main` de `gy0kuroo/optimizador_materiales` en `bcda2c6`, que incorpora CL-01 completo. El destino previsto para el futuro PR es `gy0kuroo/optimizador_materiales:main`.

## Ajuste del formulario

La creación, edición y duplicación comparten la disposición de medidas. En escritorio, ancho y alto forman la primera fila. «Espesor de tablero (mm)» y el ancho de corte de la sierra forman la segunda, seguidos de «Permitir girar las piezas». En móvil los controles conservan ese orden en una columna. El espesor y la sierra se expresan siempre en milímetros.

## Autocompletado y permisos

El fallo reproducido se originaba en el formulario. El selector de medidas habituales delegaba el espesor en `material_select`, un control que puede estar ausente. El selector habitual ahora recibe el espesor vigente de cada ficha predefinida compartida, identificada por nombre y dimensiones internas en centímetros. Una ficha ausente o con valor nulo se muestra como «No especificado» y deja vacío el campo al elegirla. Si existen fichas predefinidas duplicadas para la misma medida, la opción habitual usa la de menor identificador.

Las opciones habituales incluyen solo su nombre, dimensiones y espesor. Los permisos y los datos de la biblioteca de costos mantienen su tratamiento previo. La elección explícita actualiza las tres medidas y permite editar el espesor. Al ingresar medidas personalizadas se descarta el espesor autocompletado en ese recorrido y se conservan los valores manuales. La carga inicial, edición, duplicación y recuperación tras errores mantienen el espesor guardado o enviado, aunque la ficha actual tenga otro valor.

## Verificación de los datos

Las migraciones `0012` y `0013` del `main` original agregan el campo y completan los nulos de las fichas predefinidas existentes. El comando de inicialización crea las seis fichas en una instalación vacía. Los ensayos locales comprobaron los valores acordados y el uso de un valor editado o vaciado desde el catálogo. El diagnóstico y las pruebas usaron bases desechables.

| Material | Dimensiones (cm) | Espesor inicial (mm) |
| --- | --- | ---: |
| OSB | 122 × 244 | 11,1 |
| MDF | 122 × 244 | 18 |
| MDF | 183 × 244 | 18 |
| Melamina | 183 × 244 | 18 |
| Contrachapado | 122 × 244 | 15 |
| Tablero | 152 × 244 | 18 |

## Validación

| Entorno | Resultado |
| --- | --- |
| SQLite 3.50.4 | 579 pruebas aprobadas y 12 omisiones preexistentes |
| PostgreSQL 16.2 | 591 pruebas aprobadas |
| Node 24 | 83 pruebas aprobadas |
| Validación comparativa | 10 pruebas aprobadas |
| Chromium 156 | Escritorio de 1440 × 1100 y móvil emulado de 390 × 844, ambos con y sin permiso de costos |

En Chromium se verificaron las seis opciones de cada cuenta, la alineación de los controles, el cambio a medidas personalizadas, el guardado de un espesor manual de 10,25 mm y la recuperación de formularios con errores. El recorrido de catálogo comprobó la actualización de OSB a 13,25 mm, la ausencia de espesor en Tablero y la conservación de 8,4 mm en un plan histórico. [Prueba de navegador](../cut/cutless/tests/browser/espesor-habitual.cjs) · [Datos sintéticos](../cut/cutless/tests/browser/fixtures-cl01a.py)

El diff de `packing.py` está vacío respecto del `main` de origen. El SHA-256 coincide con la base y el árbol de trabajo, con valor `042490d3ffec1a4edb23b90147f16afb74bf5a1cb898fb03c3566ae965145cea`.

- [Selector con las seis opciones en escritorio](evidencia/cl01a/escritorio-medidas.png)
- [Campos alineados y espesor histórico en edición](evidencia/cl01a/escritorio-edicion.png)
- [Formulario móvil con OSB autocompletado sin permiso de costos](evidencia/cl01a/movil-sin-costos.png)
