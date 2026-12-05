# CutLess · Informe de casos demostrativos

Ingeniería en Informática · INACAP · Defensa de título · Diciembre de 2026

## Resumen ejecutivo

CD-01 reprodujo **tres tableros para FFD y dos para CutLess**, con y sin rotación. CutLess alcanzó el mínimo de dos para esta instancia. Los 97 pares de esta etapa se analizaron por separado de la campaña original.

## Objetivo y antecedentes

La campaña principal comparó 300 pares de 150 conjuntos y registró 600 resultados válidos. FFD usó 17.726 tableros y CutLess 17.711, una diferencia acumulada del 0,085 %. Hubo 6 casos favorables a CutLess, 293 empates y 1 favorable a FFD. El aprovechamiento medio fue 64,49 % frente a 64,55 %. CD-01 procede de una búsqueda dirigida de configuraciones favorables y no pertenece a esos 300 pares. Se utiliza para explicar una decisión geométrica concreta.

## Código evaluado y metodología

Revisión 03f1a76ea01d1ea2fe3a046991ec1f857883fb51. Rama test/cutless-validacion-comparativa-algoritmos. Motor SHA-256 042490d3ffec1a4edb23b90147f16afb74bf5a1cb898fb03c3566ae965145cea. FFD SHA-256 0ad148b7b32137a7cd9ece55bb8e2ab20288ee905417be9e443deb651921d759. Se invocaron ambas funciones existentes con los mismos argumentos, incluyendo orden estable por área, gestión de espacios libres, giro opcional y reserva de sierra. La instrumentación observó marcos Python mediante sys.settrace. Cada llamada real a la búsqueda de ancla conserva claves y posiciones compatibles. Las compatibilidades no visitadas se reconstruyeron posteriormente y se marcan como contrafactuales. Las dos funciones observadas devolvieron exactamente los mismos resultados que las ejecuciones sin instrumentación.

## Entradas y orden

OSB de 122 × 244 cm, área de 29.768 cm² por tablero. Sierra de 3 mm (0,3 cm) en los dos casos principales. Precio ilustrativo de 25.000 CLP.

| Orden | Pieza | Ancho cm | Alto cm | Cantidad |
| --- | --- | --- | --- | --- |
| 1 | A | 80 | 65 | 3 |
| 2 | B | 85 | 45 | 2 |
| 3 | C | 30 | 140 | 1 |
| 4 | D | 60 | 185 | 1 |
| 5 | E | 45 | 45 | 2 |

El recorrido observado fue D1, A1, A2, A3, C1, B1, B2, E1, E2. Las áreas unitarias de los tipos en dicho orden fueron 11.100, 5.200, 4.200, 3.825 y 2.025 cm².

## Resultados de CD-01-R0 · Sin giro

| Motor | Colocadas | Tableros | Disponible cm² | Ocupada cm² | No usada cm² | Uso % |
| --- | --- | --- | --- | --- | --- | --- |
| FFD | 9 | 3 | 89.304 | 42.600 | 46.704 | 47,70 |
| CutLess | 9 | 2 | 59.536 | 42.600 | 16.936 | 71,55 |

## Resultados de CD-01-R1 · Con giro

| Motor | Colocadas | Tableros | Disponible cm² | Ocupada cm² | No usada cm² | Uso % |
| --- | --- | --- | --- | --- | --- | --- |
| FFD | 9 | 3 | 89.304 | 42.600 | 46.704 | 47,70 |
| CutLess | 9 | 2 | 59.536 | 42.600 | 16.936 | 71,55 |

El giro habilitó evaluaciones adicionales para piezas no cuadradas. Los tableros, posiciones y orientaciones elegidas coincidieron exactamente con R0. Ninguna pieza quedó girada.

## Trazabilidad y distribución

Coordenadas del vértice superior izquierdo. El eje X crece hacia la derecha e Y hacia abajo. Los dos casos principales comparten esta distribución.

| Paso | Pieza | FFD tablero | FFD x/y cm | CutLess tablero | CutLess x/y cm |
| --- | --- | --- | --- | --- | --- |
| 1 | D1 | 1 | 0,0/0,0 | 1 | 0,0/0,0 |
| 2 | A1 | 2 | 0,0/0,0 | 2 | 0,0/0,0 |
| 3 | A2 | 2 | 0,0/65,3 | 2 | 0,0/65,3 |
| 4 | A3 | 2 | 0,0/130,6 | 2 | 0,0/130,6 |
| 5 | C1 | 1 | 60,3/0,0 | 2 | 80,3/0,0 |
| 6 | B1 | 1 | 0,0/185,3 | 2 | 0,0/195,9 |
| 7 | B2 | 2 | 0,0/195,9 | 1 | 0,0/185,3 |
| 8 | E1 | 3 | 0,0/0,0 | 1 | 60,3/0,0 |
| 9 | E2 | 3 | 45,3/0,0 | 1 | 60,3/45,3 |

## Decisión determinante y geometría

Antes de C1, el tablero 1 contiene D1 y tiene 11.100 cm² ocupados. El tablero 2 contiene A1, A2 y A3 y tiene 15.600 cm² ocupados. FFD visita el tablero 1, encuentra el ancla (60,3; 0) y se detiene. Su compatibilidad con el tablero 2 se comprobó después. CutLess compara ambos candidatos. En el tablero 1 quedarían 14.468 cm² nominales y en el 2 quedarían 9.968 cm². Elige colocar C1 en (80,3; 0) del tablero 2. La puntuación utiliza área nominal, no la superficie del rectángulo libre.

Después de C1, FFD coloca B1 en el tablero 1 y B2 en el 2. CutLess coloca B1 en el 2 y B2 en el 1. Tras B2, el tablero 1 de CutLess conserva junto a D1 un rectángulo de 61,7 × 185,3 cm, suficiente para E1 y E2 con sierra. En FFD, C1 fragmenta ese sector. Los espacios de ancho suficiente para E1 tienen alturas de 45,0 o 13,4 cm y la reserva interior requiere 45,3 cm de alto. A la derecha, los espacios restantes son demasiado estrechos. En el tablero 2 de FFD, el pasillo junto a las A mide 41,7 cm de ancho y la franja inferior mide 2,8 cm de alto. E1 abre el tercer tablero y E2 cabe en ese mismo tablero.

## Validez y mínimo de tableros

El validador independiente comprobó inventario, dimensiones, límites, separación, orientación, coordenadas y superficies. Hubo 194 resultados válidos y completos, 0 inválidos, 0 incompletos y 0 con error. Las 9 piezas suman 42.600 cm². El cociente con 29.768 cm² es aproximadamente 1,431. La cota es dos y CutLess presenta una colocación válida con dos tableros en ambas configuraciones. Esta certificación se limita a CD-01.

## Sensibilidad al ancho de sierra y al giro

En los 14 pares (0, 1, 2, 3, 4, 5 y 10 mm con y sin giro) se reprodujo la diferencia 3 frente a 2. Estos valores de sierra están dentro del rango del formulario. El CSV conserva el uso, área no ocupada y validez de cada par.

## Sensibilidad dimensional

Se ajustó de a un eje por vez, para un único tipo, en −2, −1, +1 o +2 cm. Hubo 40 conjuntos y 80 pares. CutLess usó menos tableros en 79, empató en 1 y FFD usó menos en 0. El empate fue CD-A-alto-+2-R0, con A de 80 × 67 cm y giro desactivado. Ambos usaron tres tableros. Al habilitar el giro, esa misma entrada volvió a producir tres frente a dos. La sensibilidad es local a la configuración seleccionada.

## Contrastes históricos

| Caso | FFD publicado | CutLess publicado | FFD actual | CutLess actual |
| --- | --- | --- | --- | --- |
| RNF03-R1 | 3 | 3 | 3 | 3 |
| P050-45-R0 | 8 | 7 | 8 | 7 |
| P300-53-R1 | 105 | 107 | 105 | 107 |

RNF03-R1 reprodujo también el 78,38 % de uso. Se utilizó el catálogo publicado para los tres contrastes, incluido el favorable a FFD. No se agregó una búsqueda sintética complementaria. Los contrastes y las variantes dirigidas se mantienen separados de los resultados históricos.

## Rendimiento del motor

Cinco calentamientos y treinta repeticiones medidas por algoritmo para R0 y R1. Entradas nuevas equivalentes, orden alternado, reloj perf_counter_ns y resultados deterministas. La observación de la traza, validación, escritura y dibujos quedan fuera del cronómetro. El percentil 95 usa interpolación inclusiva.

| Caso | Motor | Mín. µs | Máx. µs | Media µs | Mediana µs | Desv. µs | P95 µs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CD-01-R0 | FFD | 44,90 | 71,35 | 47,85 | 46,12 | 5,94 | 59,83 |
| CD-01-R0 | CutLess | 58,61 | 124,69 | 66,78 | 60,27 | 16,03 | 102,97 |
| CD-01-R1 | FFD | 45,96 | 63,51 | 47,99 | 47,09 | 3,56 | 53,45 |
| CD-01-R1 | CutLess | 64,49 | 86,39 | 67,39 | 66,29 | 4,46 | 74,57 |

Entorno Linux-6.18.64-x86_64-with-glibc2.41. Python 3.13.12. Ejecución 2026-12-05T20:29:32.307206-03:00 a 2026-12-05T20:29:32.765129-03:00, 0,458 s para la etapa de cálculo. No se midió la respuesta web.

## Impacto económico ilustrativo

A 25.000 CLP por tablero, el costo de adquisición para CD-01 es 75.000 CLP con FFD y 50.000 CLP con CutLess. La diferencia es 25.000 CLP y 29.768 cm² de superficie no utilizada, con una mejora de 23,85 puntos porcentuales de aprovechamiento. El libro recalcula costos al editar el precio. La compra de tableros es un componente del costo de fabricación.

## Evidencias, alcance y conclusiones

- [Plano final R0](evidencias/CD-01-R0_final.png), [plano final R1](evidencias/CD-01-R1_final.png), [decisión C1](evidencias/CD-01-R0_decision_C1.png) y [secuencia animada](evidencias/CD-01-R0_secuencia.gif).
- [Traza completa](resultados/trazabilidad_decisiones.json), [planillas por caso](CASOS_DEMOSTRATIVOS.xlsx) y [guía de reproducción](GUIA_REPRODUCCION_CASOS_DEMOSTRATIVOS.md).

El ahorro de un tablero, 33,33 % para CD-01, ilustra el efecto que puede tener la elección de C1. La evidencia general sigue siendo la diferencia de 0,085 % en los 300 pares. Las posiciones son geométricamente válidas bajo el modelo digital de sierra. Establecer una secuencia física compatible con guillotina o CNC requiere otra evaluación.

## Referencias y reproducción

Código original: cut/cutless/packing.py. Comparador y validación: tools/validacion_comparativa/ffd_2d.py y validador_geometrico.py. Instrumentación: traza_demostrativa.py. Campaña general: [informe anterior](../INFORME_VALIDACION_COMPARATIVA.md). La [guía](GUIA_REPRODUCCION_CASOS_DEMOSTRATIVOS.md) incluye entradas exactas, imágenes de referencia y comandos.
