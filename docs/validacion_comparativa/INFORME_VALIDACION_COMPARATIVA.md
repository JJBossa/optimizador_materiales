# CutLess · Validación experimental comparativa

Ingeniería en Informática · INACAP · Defensa de título · Diciembre de 2026

## Resumen ejecutivo

Se compararon dos heurísticas de corte rectangular sobre 150 conjuntos sintéticos y 300 pares. De los resultados individuales principales, 600 fueron válidos y completos, 0 inválidos, 0 incompletos y 0 con error. CutLess usó menos tableros en 6 casos, ambos empataron en 293 y FFD usó menos en 1. CutLess utilizó 15 tableros menos en el total emparejado (0,085 %). El efecto agregado observado fue pequeño.

## Contexto, objetivo y preguntas

CutLess apoya la planificación de cortes de tableros para carpintería. La pregunta principal es cuánto cambia el consumo estimado de tableros al elegir el más ocupado compatible frente al primer compatible. Las preguntas secundarias cubren la influencia del volumen, las proporciones y la rotación, el acercamiento a la cota superficial, la validez de los planos y el costo computacional de la decisión.

## Motores y decisión técnica

**CutLess.** Heurística de empaquetado bidimensional por área decreciente y rectángulos libres, con selección de tablero por menor área restante. Se llama directamente a `optimizar_corte`. La expansión por cantidad conserva el orden de ingreso para empates de área. Para cada orientación, el ancla minimiza ancho libre restante tras la reserva, alto restante, Y y X. El tablero se elige por el área nominal restante después de sumar la pieza a la superficie ya ocupada. Empatan primero la orientación original y luego la antigüedad del tablero. Un tablero nuevo es candidato y gana cuando los existentes no son compatibles. Se sustrae la reserva del rectángulo y se normalizan los espacios mediante contención y fusión de adyacentes. La reserva hacia +X y +Y se recorta en el perímetro físico.

**FFD adaptado 2D — primer tablero compatible.** Ordena y coloca con las mismas rutinas. Recorre los tableros por creación y detiene la búsqueda en el primero compatible, con orientación original antes del giro. Solo abre uno nuevo si agotó los existentes. La copia experimental se construye en memoria a partir de la función versionada, con una comprobación SHA-256 y una sustitución localizada de la decisión. Las funciones geométricas, orden, salidas y áreas conservan el código de origen. Esta comparación usa una adaptación bidimensional de FFD. Las decisiones de CutLess también incluyen puntuación entre tableros y preferencia de orientación, propias de esa implementación.

El formulario aplica límites, convierte unidades y prepara las piezas antes de llamar al motor. La campaña aplica los mismos límites a las entradas generadas y cronometra la función de empaquetado. Los casos extremos de incompatibilidad documentan la respuesta del motor ante entradas que el formulario web puede rechazar antes de optimizar.

## Entorno y trazabilidad

- Revisión evaluada del checkout **03f1a76ea01d1ea2fe3a046991ec1f857883fb51**. Último commit que modificó packing.py **437e301408cee77e511a7cef695e0d735b62dcdd**.
- Rama `test/cutless-validacion-comparativa-algoritmos`. SHA-256 de packing.py `042490d3ffec1a4edb23b90147f16afb74bf5a1cb898fb03c3566ae965145cea`.
- Inicio 2026-12-05T19:57:12.394267-03:00 (America/Santiago). Periodo de sesión 41,34 s. Suma de casos 40,83 s. Exportar y dibujar se hizo aparte.
- Linux-6.18.64-x86_64-with-glibc2.41. CPU Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz, 5 CPU lógicas disponibles. RAM visible 33,29 GiB. Memoria visible y disponibilidad del anfitrión pueden diferir de los límites efectivos de la instancia.
- Python 3.13.12. Dependencias de exportación matplotlib 3.9.2, openpyxl 3.1.5, reportlab 4.2.5.
- Comando `/workspace/optimizador_materiales/.venv/bin/python tools/validacion_comparativa/ejecutar_validacion.py --sesion /tmp/cutless-validacion-20261205`. Estado al inicio `?? tools/validacion_comparativa/`. Las huellas de los scripts medidos están en [entorno_ejecucion.json](resultados/entorno_ejecucion.json).

## Diseño, variables controladas y entradas

OSB de 122 × 244 cm (29.768 cm²), sierra de 3 mm (0,3 cm internos), rotación activada y desactivada. Límites del formulario de 20 tipos, 100 unidades por tipo, tablero de 10 a 300 cm por lado y piezas de 0,1 a 300 cm por lado. Se generaron seis conjuntos por cada combinación de cinco familias y cinco volúmenes (10, 50, 100, 300 y 500 piezas). Los dos estados de giro se aplican a cada conjunto. Se muestrean medidas enteras sin repetir dentro de cada conjunto y cantidades positivas que totalizan el volumen. El número de tipos es variable, con hasta 10 en piezas pequeñas y hasta 20 en el resto. Semilla = 20261205 + 100 × volumen + 10 × índice de familia (orden del generador) + réplica (1–6). Todos los tipos principales caben individualmente sin giro. La duplicación se comprueba sobre dimensiones y cantidades, independientemente del orden.

| Familia | Ancho cm | Alto cm |
| --- | --- | --- |
| pequenas | 6–22 | 8–28 |
| medianas | 26–64 | 30–83 |
| grandes | 66–120 | 110–242 |
| alargadas | 6–23 | 85–238 |
| mixtas | 8–120 | 10–242 |

## Indicadores y validación independiente

Área pedida = suma de ancho × alto × cantidad. Área disponible = tableros × área unitaria. Uso = 100 × área colocada / área disponible. Área no utilizada = disponible − colocada. El residuo incluye superficies potencialmente reutilizables y la reserva de corte. La cota inferior por superficie es el techo de área pedida / área unitaria. El ahorro porcentual conserva signo y divide los tableros ahorrados por los tableros FFD. El costo se calcula multiplicando tableros por precio.

Se cotejaron inventario, orientación, dimensiones originales, coordenadas finitas, perímetro, separación entre cada par, recuento de tableros y reconciliación de área y uso. Para cada par, al menos un eje debe tener una distancia mayor o igual a la sierra. Tolerancia de 0,00001 cm en límites y separación, coherente con la tolerancia de fusión del motor y muy inferior al milímetro. Las áreas se cotejan con tolerancia relativa 10⁻¹² y absoluta 10⁻⁷ cm², el uso publicado con medio centésimo de punto por redondeo. Las ocupaciones se reconstruyen a partir de posiciones, sin los rectángulos libres internos. La identificación de copias de un mismo tipo es por ordinal de colocación e inventario, porque el motor no asigna un identificador de origen a cada copia indistinguible. La validez cartesiana tampoco certifica una secuencia de guillotina o una operación de CNC.

## Resultados principales y estratificación

FFD utilizó **17.726 tableros**, y CutLess **17.711**. El uso medio por caso fue 64,49 % y 64,55 %, respectivamente. Las medianas fueron 67,23 % y 67,23 %. La superficie no utilizada acumulada fue 17.669,00 m² con FFD y 17.624,35 m² con CutLess. 57 pares alcanzaron la cota con FFD y 57 con CutLess. Alcanzarla certifica el número mínimo para el caso evaluado con su distribución factible.

| Segmento | Valor | Pares | FFD tableros | CutLess tableros | FFD uso % | CutLess uso % | CutLess / empate / FFD |
| --- | --- | --- | --- | --- | --- | --- | --- |
| solicitadas | 10 | 60 | 228 | 228 | 43,54 | 43,54 | 0/60/0 |
| solicitadas | 50 | 60 | 1004 | 1003 | 60,83 | 60,94 | 1/59/0 |
| solicitadas | 100 | 60 | 1924 | 1924 | 68,54 | 68,54 | 0/60/0 |
| solicitadas | 300 | 60 | 5642 | 5634 | 72,32 | 72,39 | 2/57/1 |
| solicitadas | 500 | 60 | 8928 | 8922 | 77,24 | 77,33 | 3/57/0 |
| familia | alargadas | 60 | 1223 | 1221 | 62,19 | 62,34 | 2/58/0 |
| familia | grandes | 60 | 10525 | 10525 | 60,28 | 60,28 | 0/60/0 |
| familia | medianas | 60 | 1194 | 1193 | 73,24 | 73,27 | 1/59/0 |
| familia | mixtas | 60 | 4636 | 4624 | 70,35 | 70,45 | 3/56/1 |
| familia | pequenas | 60 | 148 | 148 | 56,40 | 56,40 | 0/60/0 |
| rotacion | False | 150 | 9023 | 9016 | 63,18 | 63,26 | 3/147/0 |
| rotacion | True | 150 | 8703 | 8695 | 65,80 | 65,84 | 3/146/1 |

Los pares son la unidad de comparación. Las dos configuraciones de rotación comparten entradas y no se tratan como muestras independientes para inferencia. Los promedios de aprovechamiento ponderan cada caso por igual. Los totales de tableros y superficie dan más peso a los conjuntos grandes. Los gráficos y el anexo permiten examinar esa diferencia.

## Rendimiento

`perf_counter_ns()` midió solo cada llamada a la función. Se prepararon argumentos nuevos, se calentó cada algoritmo una vez por caso y se alternó el orden dentro de cada par y entre casos. Se verificó que posiciones, omitidas y áreas coincidieran en las repeticiones. El límite de cada intento fue 60 s. Se conservaron todas las muestras, incluidos calentamientos, y se calcularon mínimo, máximo, media, mediana, desviación muestral y percentil 95 por interpolación inclusiva. Hubo 4200 mediciones principales (7 por algoritmo/caso), 600 calentamientos principales y 4948 llamadas totales contando anexos y calentamientos.

La mediana de las medianas principales fue **1,785 ms para FFD** y **2,137 ms para CutLess**. El recorrido de FFD corta la búsqueda en el primer tablero compatible. CutLess compara candidatos en todos los tableros y puntúa también un tablero vacío. Esta diferencia de trabajo, el orden de los bucles y las características de la máquina influyen en la temporización. No se extrapola al tiempo de carga en web.

## Impacto económico ilustrativo

Los importes representan adquisición de tableros a precios supuestos. Excluyen mano de obra, recuperación de sobrantes, corte, transporte y otros costos de fabricación. El libro permite cambiar precios sin repetir la campaña. El ahorro porcentual es el mismo cuando el precio unitario es común y positivo.

| CLP por tablero | FFD CLP | CutLess CLP | Diferencia CLP |
| --- | --- | --- | --- |
| 15.000 | 265.890.000 | 265.665.000 | 225.000 |
| 25.000 | 443.150.000 | 442.775.000 | 375.000 |
| 35.000 | 620.410.000 | 619.885.000 | 525.000 |

## Reproducción histórica RNF-03

OSB 122 × 244 cm, sierra de 3 mm. Orden A 30 × 40 cm (20), B 40 × 50 cm (20), C 20 × 30 cm (10). Son 70.000 cm² pedidos, frente a 59.536 cm² de dos tableros, por lo que se requieren al menos tres. Se completaron las 50 piezas con ambos motores en ambas variantes. Con giro se reprodujeron tres tableros y 78,38 % de aprovechamiento. Ambos motores alcanzaron la cota de tres tableros también sin giro. Las 20 repeticiones medidas por motor y variante se registraron aparte.

| Caso | FFD tableros | CutLess tableros | FFD uso % | CutLess uso % | FFD ms | CutLess ms |
| --- | --- | --- | --- | --- | --- | --- |
| RNF03-R0 | 3 | 3 | 78,38 | 78,38 | 0,566 | 0,671 |
| RNF03-R1 | 3 | 3 | 78,38 | 78,38 | 0,544 | 0,726 |

El estudio de 25/10/2026 registró 20/20 respuestas del navegador ≤10 s, media percibida 1,0505 s, máximo 3,0325 s y promedio del motor 1,3280 ms en otro entorno y revisión. Aquí solo se midió el motor. El cumplimiento de la meta de navegador no se volvió a evaluar.

## Casos extremos

| Caso | Esperado piezas | Esperado tableros | FFD piezas / tableros | CutLess piezas / tableros | Cumple |
| --- | --- | --- | --- | --- | --- |
| E-una | 1 | 1 | 1 / 1 | 1 / 1 | Sí |
| E-completa | 1 | 1 | 1 / 1 | 1 / 1 | Sí |
| E-borde | 1 | 1 | 1 / 1 | 1 / 1 | Sí |
| E-decimal | 2 | 1 | 2 / 1 | 2 / 1 | Sí |
| E-cuadradas | 8 | 1 | 8 / 1 | 8 / 1 | Sí |
| E-estrechas | 10 | 1 | 10 / 1 | 10 / 1 | Sí |
| E-solo_girando | 1 | 1 | 1 / 1 | 1 / 1 | Sí |
| E-giro_bloqueado | 0 | 0 | 0 / 0 | 0 / 0 | Sí |
| E-imposible | 0 | 0 | 0 / 0 | 0 / 0 | Sí |
| E-igual_area | 3 | 1 | 3 / 1 | 3 / 1 | Sí |
| E-cantidad_100 | 100 | Sin cota fijada | 100 / 1 | 100 / 1 | Sí |
| E-sierra_0 | 2 | 1 | 2 / 1 | 2 / 1 | Sí |
| E-sierra_3 | 2 | 2 | 2 / 2 | 2 / 2 | Sí |
| E-sierra_10 | 2 | 2 | 2 / 2 | 2 / 2 | Sí |
| E-otro_tablero | 2 | 1 | 2 / 1 | 2 / 1 | Sí |
| E-limite_2000 | 2000 | Sin cota fijada | 2000 / 8 | 2000 / 8 | Sí |

Los casos de giro bloqueado e incompatibilidad total dejaron la pieza sin colocar, según lo previsto. Se registraron cuatro resultados individuales incompletos esperados fuera de la campaña principal. El máximo de 2.000 piezas se ejecutó con 20 tipos de 100 unidades. Su distribución de piezas pequeñas es un caso concreto y no una prueba de la peor carga.

## Evidencias e incidencias

| Caso | Motivo |
| --- | --- |
| [P050-45-R0](evidencias/P050-45-R0.png) | Resultado CutLess |
| [P010-11-R0](evidencias/P010-11-R0.png) | Resultado empate, Familia pequenas |
| [P300-53-R1](evidencias/P300-53-R1.png) | Resultado FFD |
| [RNF03-R1](evidencias/RNF03-R1.png) | RNF-03 con rotación |
| [P500-14-R0](evidencias/P500-14-R0.png) | Volumen de 500 piezas |
| [P010-41-R0](evidencias/P010-41-R0.png) | Familia alargadas |
| [P010-34-R0](evidencias/P010-34-R0.png) | Familia grandes |
| [P010-21-R0](evidencias/P010-21-R0.png) | Familia medianas |
| [P010-56-R0](evidencias/P010-56-R0.png) | Familia mixtas |

Para cada criterio se elige el caso con menos piezas, menos tableros FFD y luego menor identificador. Se reutiliza la evidencia si un caso cumple varios criterios. Cada plano muestra hasta cuatro tableros por algoritmo para conservar legibilidad. Las comparaciones y el archivo de posiciones comprenden todos los tableros. El porcentaje de ocupación elevado no implica por sí solo una mejora en consumo si ambos algoritmos usan la misma cantidad. El caso favorable a FFD se conserva junto con las demás evidencias. Los resultados principales no requirieron exclusiones.

## Límites, conclusiones y trabajo futuro

En esta campaña, la selección por menor área restante produjo una reducción agregada pequeña de tableros y una mediana de tiempo superior. Los empates dominan la muestra y existe un caso favorable a FFD. Estos resultados describen las entradas y el equipo evaluados. Las dimensiones sintéticas, precios supuestos y ausencia de restricciones de veta, secuencias de máquina o reutilización en taller limitan su aplicación directa. Para extender el estudio conviene repetirlo con órdenes reales anonimizadas y registrar aprovechamiento de retazos, tiempo operativo y restricciones de fabricación.

## Fuentes y anexos

- Código evaluado: cut/cutless/packing.py, cut/cutless/pieces.py, cut/cutless/units.py y cut/cutless/services/optimization.py.
- Límites y entrada: cut/cutless/forms/optimization.py, README.md, .python-version y cut/requirements.txt.
- Antecedentes: docs/AUDITORIA_INTEGRAL_CUTLESS.md, docs/CAMBIOS_PRECISION_DIMENSIONAL_RNF09.md y docs/rendimiento/RNF-03_2026-10-25/INFORME.md. Pruebas de precisión: cut/cutless/tests/test_precision_rnf09.py.
- [Catálogo completo](CATALOGO_COMPLETO_DE_CASOS.md), [Libro Excel](DATOS_EXPERIMENTALES.xlsx), [Reproducción manual](REPRODUCCION_MANUAL.md) y [datos estructurados](resultados/resultados_completos.json).
- Gráficos de consumo, aprovechamiento, área no ocupada, rendimiento, balance, costos y cota superficial en `graficos/`. [Resumen para la defensa](RESUMEN_DEFENSA.md).
