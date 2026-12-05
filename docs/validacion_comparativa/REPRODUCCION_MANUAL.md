# Reproducción manual en CutLess

Desde una instancia de desarrollo del fork en la revisión evaluada, inicia sesión con una cuenta de prueba. Abre el optimizador y crea un trabajo con el ID exacto del caso. Selecciona centímetros y el tablero OSB correspondiente. Ajusta el ancho de sierra en milímetros y la casilla de rotación. Introduce las filas del catálogo en el orden indicado, con sus nombres, dimensiones y cantidades. Genera el plan de corte y compara tableros, aprovechamiento y piezas colocadas con la columna de CutLess. Si necesitas registrar la interfaz, descarga PDF, Excel o PNG desde los resultados. El FFD experimental se reproduce desde la herramienta de línea de comandos.

Para cotejar un plano, filtra primero por caso y algoritmo, y luego por número de tablero en `resultados/posicionamiento_piezas.csv`. El origen está en (0,0), X crece a la derecha e Y hacia abajo en los PNG. El ordinal de posición enumera copias dentro del tablero. Para copiar valores desde Excel, usa la hoja Detalle de piezas filtrada por conjunto. Consulta la rotación en Comparación por caso. La aplicación puede rechazar los casos deliberadamente imposibles antes de ejecutar el motor.

## Evidencias seleccionadas

### P050-45-R0

Resultado CutLess. OSB de 122 × 244 cm, sierra de 3 mm, giro desactivado.

| Orden | Pieza | Ancho cm | Alto cm | Cantidad |
| --- | --- | --- | --- | --- |
| 1 | A | 13 | 224 | 3 |
| 2 | B | 10 | 133 | 2 |
| 3 | C | 10 | 101 | 3 |
| 4 | D | 12 | 142 | 4 |
| 5 | E | 7 | 203 | 2 |
| 6 | F | 8 | 146 | 2 |
| 7 | G | 13 | 158 | 3 |
| 8 | H | 18 | 124 | 4 |
| 9 | I | 9 | 120 | 3 |
| 10 | J | 20 | 222 | 2 |
| 11 | K | 20 | 138 | 1 |
| 12 | L | 11 | 107 | 3 |
| 13 | M | 17 | 128 | 4 |
| 14 | N | 15 | 123 | 1 |
| 15 | O | 22 | 102 | 2 |
| 16 | P | 18 | 181 | 2 |
| 17 | Q | 22 | 156 | 3 |
| 18 | R | 13 | 196 | 3 |
| 19 | S | 23 | 220 | 3 |

FFD: 50 colocadas en 8 tableros, 48,12 %. CutLess: 50 colocadas en 7 tableros, 54,99 %.

[Plano comparativo](evidencias/P050-45-R0.png)

### P010-11-R0

Resultado empate, Familia pequenas. OSB de 122 × 244 cm, sierra de 3 mm, giro desactivado.

| Orden | Pieza | Ancho cm | Alto cm | Cantidad |
| --- | --- | --- | --- | --- |
| 1 | A | 12 | 25 | 1 |
| 2 | B | 18 | 19 | 2 |
| 3 | C | 18 | 25 | 3 |
| 4 | D | 15 | 12 | 2 |
| 5 | E | 16 | 17 | 2 |

FFD: 10 colocadas en 1 tableros, 10,88 %. CutLess: 10 colocadas en 1 tableros, 10,88 %.

[Plano comparativo](evidencias/P010-11-R0.png)

### P300-53-R1

Resultado FFD. OSB de 122 × 244 cm, sierra de 3 mm, giro activado.

| Orden | Pieza | Ancho cm | Alto cm | Cantidad |
| --- | --- | --- | --- | --- |
| 1 | A | 115 | 87 | 29 |
| 2 | B | 69 | 79 | 27 |
| 3 | C | 19 | 111 | 28 |
| 4 | D | 104 | 156 | 27 |
| 5 | E | 59 | 45 | 26 |
| 6 | F | 67 | 42 | 26 |
| 7 | G | 24 | 186 | 20 |
| 8 | H | 112 | 172 | 23 |
| 9 | I | 88 | 171 | 25 |
| 10 | J | 66 | 114 | 21 |
| 11 | K | 118 | 123 | 20 |
| 12 | L | 111 | 97 | 28 |

FFD: 300 colocadas en 105 tableros, 87,50 %. CutLess: 300 colocadas en 107 tableros, 85,86 %.

[Plano comparativo](evidencias/P300-53-R1.png)

### RNF03-R1

RNF-03 con rotación. OSB de 122 × 244 cm, sierra de 3 mm, giro activado.

| Orden | Pieza | Ancho cm | Alto cm | Cantidad |
| --- | --- | --- | --- | --- |
| 1 | A | 30 | 40 | 20 |
| 2 | B | 40 | 50 | 20 |
| 3 | C | 20 | 30 | 10 |

FFD: 50 colocadas en 3 tableros, 78,38 %. CutLess: 50 colocadas en 3 tableros, 78,38 %.

[Plano comparativo](evidencias/RNF03-R1.png)

### P500-14-R0

Volumen de 500 piezas. OSB de 122 × 244 cm, sierra de 3 mm, giro desactivado.

| Orden | Pieza | Ancho cm | Alto cm | Cantidad |
| --- | --- | --- | --- | --- |
| 1 | A | 10 | 17 | 80 |
| 2 | B | 22 | 9 | 92 |
| 3 | C | 16 | 23 | 77 |
| 4 | D | 11 | 9 | 92 |
| 5 | E | 19 | 16 | 87 |
| 6 | F | 12 | 19 | 72 |

FFD: 500 colocadas en 5 tableros, 75,33 %. CutLess: 500 colocadas en 5 tableros, 75,33 %.

[Plano comparativo](evidencias/P500-14-R0.png)

### P010-41-R0

Familia alargadas. OSB de 122 × 244 cm, sierra de 3 mm, giro desactivado.

| Orden | Pieza | Ancho cm | Alto cm | Cantidad |
| --- | --- | --- | --- | --- |
| 1 | A | 7 | 107 | 1 |
| 2 | B | 21 | 158 | 1 |
| 3 | C | 18 | 170 | 2 |
| 4 | D | 9 | 154 | 4 |
| 5 | E | 11 | 87 | 2 |

FFD: 10 colocadas en 2 tableros, 29,64 %. CutLess: 10 colocadas en 2 tableros, 29,64 %.

[Plano comparativo](evidencias/P010-41-R0.png)

### P010-34-R0

Familia grandes. OSB de 122 × 244 cm, sierra de 3 mm, giro desactivado.

| Orden | Pieza | Ancho cm | Alto cm | Cantidad |
| --- | --- | --- | --- | --- |
| 1 | A | 68 | 174 | 1 |
| 2 | B | 90 | 205 | 1 |
| 3 | C | 67 | 183 | 1 |
| 4 | D | 77 | 154 | 1 |
| 5 | E | 118 | 151 | 1 |
| 6 | F | 85 | 172 | 1 |
| 7 | G | 103 | 132 | 1 |
| 8 | H | 85 | 142 | 1 |
| 9 | I | 102 | 110 | 1 |
| 10 | J | 77 | 174 | 1 |

FFD: 10 colocadas en 9 tableros, 51,18 %. CutLess: 10 colocadas en 9 tableros, 51,18 %.

[Plano comparativo](evidencias/P010-34-R0.png)

### P010-21-R0

Familia medianas. OSB de 122 × 244 cm, sierra de 3 mm, giro desactivado.

| Orden | Pieza | Ancho cm | Alto cm | Cantidad |
| --- | --- | --- | --- | --- |
| 1 | A | 54 | 79 | 1 |
| 2 | B | 31 | 43 | 3 |
| 3 | C | 31 | 66 | 1 |
| 4 | D | 41 | 30 | 1 |
| 5 | E | 49 | 53 | 1 |
| 6 | F | 64 | 79 | 1 |
| 7 | G | 49 | 39 | 1 |
| 8 | H | 43 | 42 | 1 |

FFD: 10 colocadas en 1 tableros, 76,97 %. CutLess: 10 colocadas en 1 tableros, 76,97 %.

[Plano comparativo](evidencias/P010-21-R0.png)

### P010-56-R0

Familia mixtas. OSB de 122 × 244 cm, sierra de 3 mm, giro desactivado.

| Orden | Pieza | Ancho cm | Alto cm | Cantidad |
| --- | --- | --- | --- | --- |
| 1 | A | 54 | 18 | 2 |
| 2 | B | 24 | 135 | 1 |
| 3 | C | 62 | 91 | 2 |
| 4 | D | 18 | 43 | 3 |
| 5 | E | 10 | 208 | 2 |

FFD: 10 colocadas en 2 tableros, 38,55 %. CutLess: 10 colocadas en 2 tableros, 38,55 %.

[Plano comparativo](evidencias/P010-56-R0.png)
