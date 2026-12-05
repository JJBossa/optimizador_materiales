# Defensa de título · CutLess

## Diapositiva 4 · Decisión técnica

Conservar el mismo orden por área, gestión de rectángulos, giro y sierra permite aislar la selección del tablero. CutLess evalúa todos los tableros compatibles y FFD 2D se detiene en el primero. Ambos son métodos heurísticos.

## Diapositiva 6 · Validación y resultado

**Pregunta.** ¿Seleccionar el tablero más ocupado compatible reduce el número de tableros?

- 150 conjuntos, 300 pares, 600 resultados principales con geometría válida y sin piezas omitidas. OSB de 122 × 244 cm, sierra de 3 mm y dos condiciones de giro.
- FFD **17.726** y CutLess **17.711**. Balance CutLess/empate/FFD **6/293/1**.
- Aprovechamiento medio **64,49 %** frente a **64,55 %**. Diferencia de compra estimada **375.000 CLP** al suponer 25.000 CLP por tablero.
- Mediana del motor **1,785 ms** frente a **2,137 ms**. CutLess redujo el consumo agregado en **0,085 %** en esta muestra.

Mostrar el [balance de pares](graficos/05_balance.png) y el [RNF-03](evidencias/RNF03-R1.png). Tener disponibles el gráfico de tiempos y la evidencia favorable a FFD.

## Diapositiva 7 · Aporte, límites y próximo paso

El principal aporte es una comparación reproducible con controles geométricos y evidencia por pieza. La diferencia observada en tableros fue pequeña. El próximo contraste es con órdenes reales anonimizadas y restricciones de taller.

## Guion oral · 60–90 segundos

Comparamos dos maneras de escoger un tablero manteniendo la misma geometría de colocación. FFD toma el primer tablero compatible. CutLess recorre los candidatos y elige el que deja menos superficie tras colocar la pieza. Preparamos ciento cincuenta conjuntos y probamos cada uno con y sin rotación. Revisamos las coordenadas de las piezas de forma independiente para comprobar inventario, sierra y límites. Obtuvimos 600 resultados principales válidos y completos. CutLess usó menos tableros en 6 casos, empató en 293 y utilizó más en 1. La diferencia agregada fue de 15 tableros, equivalente al 0,085 por ciento del total de FFD. La mayoría de los planes tuvo el mismo consumo con ambos métodos y FFD registró un tiempo de motor menor. En el caso histórico ambos alcanzaron tres tableros, el mínimo por superficie. El resultado apoya una reducción pequeña para esta muestra, y deja pendiente medir el efecto sobre pedidos y costos reales de taller.

## Preguntas de comisión

- **¿Tres tableros demuestran que la heurística es óptima?** Para RNF-03, dos no tienen superficie suficiente y hay una colocación válida con tres. La certificación se limita a ese caso.
- **¿Se eliminaron resultados desfavorables?** El balance incluye 293 empates y 1 casos favorables a FFD. Hubo 0 pares principales excluidos.
- **¿Qué significa superficie no utilizada?** Es capacidad sin pieza colocada. Puede incluir reserva de sierra y material recuperable.
- **¿Es un ahorro económico real?** Es un escenario de compra a precio supuesto. Queda pendiente medir precios, costos y retazos reutilizables en taller.
- **¿Los tiempos son los de la página?** Las mediciones actuales cubren la función de empaquetado. El registro histórico del navegador se presenta por separado.
