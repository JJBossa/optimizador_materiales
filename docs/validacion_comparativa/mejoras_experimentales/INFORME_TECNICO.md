# CUTLESS · OPT-01

## Síntesis de resultados

**M7 + BL3 obtuvo el menor consumo en las 300 configuraciones independientes.** Utilizó 17.908 tableros, 192 menos que CutLess actual (1,06 %) y 194 menos que FFD. Mejoró 76 casos, empató en 224 y empeoró en 0. Sus 300 distribuciones fueron completas y geométricamente válidas.

La mediana pasó de **3,43 ms a 35,50 ms**. El aumento mediano emparejado fue de 32,75 ms. El p95 total de las muestras pasó de 64,06 ms a 458,28 ms.

BL3 agregó **5 tableros** de ahorro a M3 en 5 casos y **3** a M7 en 3 casos. Entre las búsquedas locales sobre CutLess, CutLess + BL3 registró el mayor ahorro, con 53 tableros en 46 casos.

BL1 ofreció el mejor equilibrio entre las búsquedas locales sobre CutLess. Ahorró 47 tableros con una mediana de 4,82 ms. CutLess + BL3 alcanzó 13,69 ms de mediana.

M3 anticipada ahorró 176 tableros con una mediana de 8,20 ms. M7 anticipada elevó el ahorro a 189 con una mediana de 17,88 ms. Para una evaluación posterior conviene probar M3 anticipada de extremo a extremo y usar M7 + BL3 como referencia de calidad. La integración productiva queda pendiente de confirmar el RNF-03 con la interacción completa y de evaluar pedidos reales.

Con un precio supuesto de **25.000 CLP por tablero**, el ahorro de 192 tableros equivale a **4.800.000 CLP** en estas entradas sintéticas.

[Informe técnico](INFORME_TECNICO.md) · [Indicadores](indicadores.csv) · [Integridad](INTEGRIDAD.md)

## Diseño experimental y reproducción histórica

Se reprodujeron 300 configuraciones principales de 150 conjuntos, 97 pares de la segunda etapa y 18 escenarios históricos adicionales. Los 830 resultados de FFD y CutLess coincidieron con lo publicado en configuraciones, métricas, inventario, posiciones, omisiones y tableros. La campaña principal confirmó 17.726 tableros de FFD, 17.711 de CutLess, 600 resultados completos y válidos, 6 casos favorables a CutLess, 293 empates y 1 favorable a FFD.

La segunda etapa conserva CD-01, sensibilidades de dimensiones y de sierra y contrastes. El catálogo indica tres contrastes repetidos respecto de otras campañas. Los totales se mantienen por separado. La evaluación de 150 conjuntos independientes y la calibración de 25 usan semillas diferentes, con dos opciones de rotación y sin duplicados de inventario entre ellas o con los conjuntos históricos. Cada grupo incluye volúmenes de 10, 50, 100, 300 y 500 piezas pequeñas, medianas, grandes, alargadas y mixtas. Varían los tipos de pieza y se usan hasta 100 unidades por tipo. La escalabilidad agrega cuatro configuraciones con 1.000 y 2.000 piezas.

## Multiestrategia

M3 evalúa CutLess por área decreciente, lado mayor y perímetro en ese orden. M7 agrega lado menor, BSSF, BAF y BLSF. El ordenamiento es estable y decreciente. BSSF prioriza el menor sobrante lateral y luego el mayor. BLSF prioriza el mayor sobrante y luego el menor. BAF prioriza la diferencia de área entre rectángulo libre y reserva de la pieza, seguida por el menor sobrante lateral. Las coordenadas desempatan el ancla y la selección del tablero conserva la política productiva.

Gana la primera distribución completa y geométricamente válida que minimiza el número de tableros. CutLess abre la lista y conserva los empates. Si ninguna es elegible se conserva la salida original con su estado. La modalidad anticipada termina al obtener una solución válida con el techo nominal de superficie. Se usan decimales exactos para el cociente en tableros homogéneos. La sierra y la geometría pueden exigir más tableros. Dos piezas de 60,9 × 130 cm con sierra de 3 mm ejemplifican esa diferencia.

## Búsqueda local y calibración

BL1 intenta evacuar un tablero de baja ocupación insertando sus piezas por área o lado mayor en los tableros existentes. BL2 intercambia dos piezas, reconstruye los espacios libres donde corresponde e intenta evacuar el tablero donante. Examina hasta doce tableros poco utilizados y hasta tres piezas por lado del intercambio. BL3 evalúa grupos de dos a cuatro entre los ocho tableros menos aprovechados, con hasta 180 piezas por grupo. Intenta reempaquetar por área, lado mayor o BSSF y poda por área nominal.

Cada propuesta nace de copias descartables. Solo se acepta tras reducir tableros y superar la validación independiente. Los límites se aplican por candidatos, rondas y tiempo. El control temporal es cooperativo y una llamada indivisible puede consumir más que el plazo. Una propuesta que ya excedió el plazo queda descartada.

Se probaron 10, 50 y 100 candidatos con 100, 500 y 1.000 ms y 2, 3 y 4 rondas. Por técnica se eligió el menor presupuesto que retuvo el 90 % o más del mejor ahorro observado. La técnica de combinación se decidió por mayor ahorro, menor presupuesto y orden BL1, BL2, BL3. Los parámetros quedaron congelados el 2026-12-09T22:25:41.768344-03:00, antes de medir la evaluación independiente.

| Técnica | Candidatos | Tope ms | Rondas | Ahorro | Mediana ms |
| --- | --- | --- | --- | --- | --- |
| BL1 | 10 | 100 | 2 | 5 | 0,34 |
| BL1 | 50 | 500 | 3 | 6 | 0,74 |
| BL1 | 100 | 1000 | 4 | 6 | 0,57 |
| BL2 | 10 | 100 | 2 | 3 | 0,75 |
| BL2 | 50 | 500 | 3 | 3 | 2,44 |
| BL2 | 100 | 1000 | 4 | 3 | 3,01 |
| BL3 | 10 | 100 | 2 | 8 | 0,58 |
| BL3 | 50 | 500 | 3 | 9 | 2,16 |
| BL3 | 100 | 1000 | 4 | 10 | 4,20 |


## Validación y medición

El validador histórico comprueba perímetro, solapamiento, separación de sierra, inventario, giro, dimensiones y consistencia de superficies a partir de las coordenadas. Exige dimensiones originales y permite 0,00001 cm de tolerancia geométrica. Las pruebas originales de RNF-09 verifican conversiones con tolerancia de 0,01 cm, además de casos de borde y sierra. Una pieza imposible se informa como omisión esperada.

Cada caso tiene un calentamiento y cinco repeticiones medidas mediante `time.perf_counter_ns()`. El orden de modalidades se alterna. Las modalidades completas y anticipadas se ejecutan independientemente. El tiempo total incorpora validaciones. La búsqueda aporta un tiempo separado, añadido al de su semilla en la misma vuelta. Los puntos de control conservan promedio, mediana, p95 inclusivo y máximo por componente. El p95 de campaña agrupa las muestras. Las medianas comparativas usan las medianas por caso. Las huellas geométricas miden reproducibilidad entre calentamiento y repeticiones. La traza de intentos proviene del calentamiento.

Se midió memoria por separado mediante `tracemalloc`, en 25 configuraciones independientes estratificadas y cuatro de escala. El pico mide asignaciones de Python de motor y validación. Las filas de búsqueda miden el consumo incremental sobre la distribución ya construida. La instrumentación puede adelantar una parada por plazo. Los tiempos del motor aislado dejan pendiente el RNF-03, que abarca solicitud, procesamiento y visualización.

Se usó Python 3.13.12, Linux-6.18.64-x86_64-with-glibc2.41, CPU INTEL(R) XEON(R) PLATINUM 8573C, cuota `200000 100000` y 9,73 GiB de RAM visible. La revisión base fue `2f89c9a424ee57e2024f02743a96bb64ed00dae1`. El catálogo, los tiempos crudos, las versiones y el entorno acompañan este informe.

El entorno de medición es compartido dentro de la máquina experimental. Un segundo proceso usó el mismo ejecutor para completar parte del lote tardío. Su registro de casos y horario acompaña la captura del entorno.

## Resultados por campaña

Los tableros y el aprovechamiento se agregan sobre distribuciones completas y válidas. El ahorro es emparejado frente a CutLess. El Excel y los CSV incluyen las 17 configuraciones de algoritmo y permiten consultar resultados por volumen, familia y rotación. Contienen también ahorro frente a FFD, casos en la cota, estadísticas desglosadas, resultados inválidos, memoria y costos ilustrativos.

**Campaña histórica principal.**

| Método | Tableros | Ahorro | Mejora / igual / peor | Uso pond. % | Med. ms |
| --- | --- | --- | --- | --- | --- |
| FFD | 17.726 | -15 | 1 / 293 / 6 | 66,51 | 2,84 |
| CutLess | 17.711 | 0 | 0 / 300 / 0 | 66,57 | 3,05 |
| M3 | 17.566 | 145 | 66 / 234 / 0 | 67,12 | 9,68 |
| M3 anticipada | 17.566 | 145 | 66 / 234 / 0 | 67,12 | 8,11 |
| M7 | 17.545 | 166 | 78 / 222 / 0 | 67,20 | 22,23 |
| M7 anticipada | 17.545 | 166 | 78 / 222 / 0 | 67,20 | 15,88 |
| CutLess + BL1 | 17.664 | 47 | 46 / 254 / 0 | 66,75 | 4,32 |
| CutLess + BL2 | 17.699 | 12 | 12 / 288 / 0 | 66,62 | 4,38 |
| CutLess + BL3 | 17.661 | 50 | 48 / 252 / 0 | 66,76 | 11,14 |
| M3 + BL3 | 17.564 | 147 | 68 / 232 / 0 | 67,13 | 19,05 |
| M7 + BL3 | 17.543 | 168 | 80 / 220 / 0 | 67,21 | 32,95 |


**Segunda etapa histórica.**

| Método | Tableros | Ahorro | Mejora / igual / peor | Uso pond. % | Med. ms |
| --- | --- | --- | --- | --- | --- |
| FFD | 398 | -92 | 1 / 2 / 94 | 58,44 | 0,15 |
| CutLess | 306 | 0 | 0 / 97 / 0 | 76,01 | 0,18 |
| M3 | 305 | 1 | 1 / 96 / 0 | 76,26 | 0,57 |
| M3 anticipada | 305 | 1 | 1 / 96 / 0 | 76,26 | 0,20 |
| M7 | 304 | 2 | 2 / 95 / 0 | 76,51 | 1,34 |
| M7 anticipada | 304 | 2 | 2 / 95 / 0 | 76,51 | 0,21 |
| CutLess + BL1 | 306 | 0 | 0 / 97 / 0 | 76,01 | 0,19 |
| CutLess + BL2 | 306 | 0 | 0 / 97 / 0 | 76,01 | 0,19 |
| CutLess + BL3 | 305 | 1 | 1 / 96 / 0 | 76,26 | 0,19 |
| M3 + BL3 | 305 | 1 | 1 / 96 / 0 | 76,26 | 0,58 |
| M7 + BL3 | 304 | 2 | 2 / 95 / 0 | 76,51 | 1,36 |


**Evaluación independiente.**

| Método | Tableros | Ahorro | Mejora / igual / peor | Uso pond. % | Med. ms |
| --- | --- | --- | --- | --- | --- |
| FFD | 18.102 | -2 | 13 / 279 / 8 | 64,72 | 3,08 |
| CutLess | 18.100 | 0 | 0 / 300 / 0 | 64,72 | 3,43 |
| M3 | 17.924 | 176 | 65 / 235 / 0 | 65,36 | 10,57 |
| M3 anticipada | 17.924 | 176 | 65 / 235 / 0 | 65,36 | 8,20 |
| M7 | 17.911 | 189 | 73 / 227 / 0 | 65,41 | 25,09 |
| M7 anticipada | 17.911 | 189 | 73 / 227 / 0 | 65,41 | 17,88 |
| CutLess + BL1 | 18.053 | 47 | 42 / 258 / 0 | 64,89 | 4,82 |
| CutLess + BL2 | 18.083 | 17 | 17 / 283 / 0 | 64,78 | 5,37 |
| CutLess + BL3 | 18.047 | 53 | 46 / 254 / 0 | 64,91 | 13,69 |
| M3 + BL3 | 17.919 | 181 | 70 / 230 / 0 | 65,38 | 19,80 |
| M7 + BL3 | 17.908 | 192 | 76 / 224 / 0 | 65,42 | 35,50 |


**Escenarios históricos adicionales.**

| Método | Tableros | Ahorro | Mejora / igual / peor | Uso pond. % | Med. ms |
| --- | --- | --- | --- | --- | --- |
| FFD | 29 | 0 | 0 / 16 / 0 | 62,53 | 0,05 |
| CutLess | 29 | 0 | 0 / 16 / 0 | 62,53 | 0,05 |
| M3 | 29 | 0 | 0 / 16 / 0 | 62,53 | 0,18 |
| M3 anticipada | 29 | 0 | 0 / 16 / 0 | 62,53 | 0,08 |
| M7 | 29 | 0 | 0 / 16 / 0 | 62,53 | 0,43 |
| M7 anticipada | 29 | 0 | 0 / 16 / 0 | 62,53 | 0,12 |
| CutLess + BL1 | 29 | 0 | 0 / 16 / 0 | 62,53 | 0,08 |
| CutLess + BL2 | 29 | 0 | 0 / 16 / 0 | 62,53 | 0,07 |
| CutLess + BL3 | 29 | 0 | 0 / 16 / 0 | 62,53 | 0,09 |
| M3 + BL3 | 29 | 0 | 0 / 16 / 0 | 62,53 | 0,22 |
| M7 + BL3 | 29 | 0 | 0 / 16 / 0 | 62,53 | 0,56 |


**Escalabilidad.**

| Método | Tableros | Ahorro | Mejora / igual / peor | Uso pond. % | Med. ms |
| --- | --- | --- | --- | --- | --- |
| FFD | 782 | -1 | 2 / 0 / 2 | 87,08 | 213,96 |
| CutLess | 781 | 0 | 0 / 4 / 0 | 87,19 | 235,36 |
| M3 | 776 | 5 | 2 / 2 / 0 | 87,75 | 729,49 |
| M3 anticipada | 776 | 5 | 2 / 2 / 0 | 87,75 | 717,87 |
| M7 | 758 | 23 | 4 / 0 / 0 | 89,84 | 1.440,22 |
| M7 anticipada | 758 | 23 | 4 / 0 / 0 | 89,84 | 1.705,97 |
| CutLess + BL1 | 781 | 0 | 0 / 4 / 0 | 87,19 | 282,41 |
| CutLess + BL2 | 781 | 0 | 0 / 4 / 0 | 87,19 | 241,05 |
| CutLess + BL3 | 781 | 0 | 0 / 4 / 0 | 87,19 | 266,52 |
| M3 + BL3 | 776 | 5 | 2 / 2 / 0 | 87,75 | 747,00 |
| M7 + BL3 | 757 | 24 | 4 / 0 / 0 | 89,96 | 1.469,10 |


En la campaña principal, M3 obtuvo 17.566 tableros y M7 obtuvo 17.545. Las diferencias respecto de las cifras exploratorias de 17.566 y 17.545 fueron +0 y +0 tableros, respectivamente.

Se registraron 0 distribuciones de referencia inválidas. Las omisiones esperadas corresponden a E-giro_bloqueado, E-imposible. Hubo 0 empeoramientos frente a una línea base válida en las estrategias de selección y búsqueda. Las variantes simples pueden empeorar al cambiar de política. En el total de salidas se observaron 0 cambios de huella entre el calentamiento y las cinco repeticiones.

## Equilibrio entre calidad y rendimiento

| Modalidad | Variantes medias | Mediana ms | P95 ms | Pico med. KiB |
| --- | --- | --- | --- | --- |
| CutLess | 1,00 | 3,43 | 64,06 | 59,58 |
| M3 | 3,00 | 10,57 | 194,50 | 137,95 |
| M3 anticipada | 2,52 | 8,20 | 192,32 | 103,72 |
| M7 | 7,00 | 25,09 | 448,34 | 230,66 |
| M7 anticipada | 5,51 | 17,88 | 451,73 | 145,55 |
| M7 + BL3 | 7,00 | 35,50 | 458,28 | 8,31 |


M3 anticipada obtuvo 17924 tableros frente a 17924 de M3 completa. M7 anticipada obtuvo 17911 frente a 17911 de M7 completa. El incremento de M3 a M7 anticipada gana 13 tableros con 14,19 s adicionales al sumar las medianas por caso. La finalización anticipada aporta cuando se alcanza la cota nominal.

Añadir BL3 a M3 y M7 cambió la suma de medianas por caso en 2,69 s y 2,65 s, respectivamente. El máximo ahorro total observado equivale a 1,06 % de los tableros de CutLess. Dada esa magnitud y el aumento de latencia, la prioridad de una futura prueba es la finalización anticipada de M3. El ahorro marginal de la combinación debe validarse con una carga real antes de justificar su coste adicional.

Sobre CutLess, las búsquedas locales registraron 20041 intentos de referencia en la evaluación independiente. Los motivos más frecuentes fueron reempaquetado sin reduccion (8499), reinsercion no cabe (8060), cota nominal del grupo (1402), intercambio no cabe (1041), evacuacion posterior no cabe (869). El pico de la fila combinada refleja el consumo incremental de la búsqueda.

| Piezas | Método | Tableros | Mediana ms | P95 ms |
| --- | --- | --- | --- | --- |
| 1000 | CutLess | 261 | 173,60 | 231,73 |
| 1000 | M3 anticipada | 259 | 528,62 | 686,58 |
| 1000 | M7 anticipada | 253 | 1.224,83 | 1.616,35 |
| 1000 | M7 + BL3 | 253 | 1.042,70 | 1.568,11 |
| 2000 | CutLess | 520 | 506,23 | 774,82 |
| 2000 | M3 anticipada | 517 | 1.073,67 | 2.035,63 |
| 2000 | M7 anticipada | 505 | 2.685,84 | 4.998,75 |
| 2000 | M7 + BL3 | 504 | 3.614,90 | 5.677,63 |


La escala evalúa un inventario mixto por volumen, con ambas opciones de giro. Con un supuesto de 25.000 CLP por tablero, la conveniencia de M7 + BL3 depende del valor del ahorro marginal sobre M3 y del tiempo de espera permitido. Faltan mediciones de mano de obra, reutilización de sobrantes, restricciones de secuencia de corte y pedidos reales.

## Planos y trazabilidad

IND010-41-R1 pasó de 3 a 1 tableros al pasar de CutLess a M3. [Plano](planos/multiestrategia_IND010-41-R1.png)

IND010-41-R1 pasó de 3 a 1 tableros al pasar de CutLess a CutLess + BL3. [Plano](planos/busqueda_local_IND010-41-R1.png) · [Animación](planos/busqueda_local_IND010-41-R1.gif)

IND050-26-R1 pasó de 6 a 5 tableros al pasar de M7 a M7 + BL3. [Plano](planos/incremento_combinado_IND050-26-R1.png)

Los ejemplos se eligieron por mejora observable y hasta siete tableros iniciales. Los planos reproducen las huellas de las posiciones medidas. La comparación general usa todos los casos de cada campaña.

## Pruebas e integridad

Se registraron las pruebas originales de Django, JavaScript y del comparador, junto con las pruebas de las nuevas estrategias. El protocolo de Django usa SQLite en memoria. El [informe de integridad](INTEGRIDAD.md) documenta los resultados de las suites, sus omisiones y las comprobaciones por Git y SHA-256.

El alcance es tableros homogéneos, distribuciones sintéticas estratificadas, históricos y los escenarios de escala descritos. Los tiempos dependen del procesador, la cuota, el tamaño del problema y la carga del entorno. Se requieren pedidos reales y mediciones de extremo a extremo para decidir una futura integración.

[Reproducción](REPRODUCCION.md) · [Excel](datos_opt01.xlsx) · [Resultados individuales](resultados_individuales.csv) · [Escalabilidad](graficos/rendimiento_escalabilidad.png) · [Equilibrio tiempo y ahorro](graficos/tiempo_ahorro.png)
