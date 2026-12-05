# Guía de reproducción · Casos demostrativos

En CutLess, inicia sesión y abre el optimizador. Configura OSB y centímetros. Usa el nombre de trabajo indicado, define el tablero y la sierra en milímetros, y activa el giro según el caso. Añade los tipos en el orden indicado y ejecuta Generar plan de corte. Contrasta exclusivamente la columna CutLess con la interfaz. Para FFD emplea la herramienta experimental. Todos los casos de esta guía están dentro de los límites dimensionales y de cantidad del formulario.

## Comandos desde la raíz del fork

```bash
sesion=$(mktemp -d /tmp/cutless-etapa2.XXXXXX)
.venv/bin/python tools/validacion_comparativa/ejecutar_demostrativos.py --sesion "$sesion/datos"
.venv/bin/python tools/validacion_comparativa/exportar_demostrativos.py --sesion "$sesion/datos" --salida "$sesion/entrega"
```

## CD-01-R0

Trabajo **Comparativa FFD 9 piezas · CD-01-R0**. OSB 122 × 244 cm, sierra 3 mm, giro desactivado. Precio ilustrativo 25.000 CLP. Total 9 piezas.

| Orden | Pieza | Ancho cm | Alto cm | Cantidad |
| --- | --- | --- | --- | --- |
| 1 | A | 80 | 65 | 3 |
| 2 | B | 85 | 45 | 2 |
| 3 | C | 30 | 140 | 1 |
| 4 | D | 60 | 185 | 1 |
| 5 | E | 45 | 45 | 2 |

| Motor | Colocadas | Tableros | Disponible cm² | Ocupada cm² | No usada cm² | Uso % |
| --- | --- | --- | --- | --- | --- | --- |
| FFD | 9 | 3 | 89.304 | 42.600 | 46.704 | 47,70 |
| CutLess | 9 | 2 | 59.536 | 42.600 | 16.936 | 71,55 |


**FFD, por tablero (número: piezas / uso).** 1: 3 / 64,25 %, 2: 4 / 65,25 %, 3: 2 / 13,61 %

**CutLess, por tablero (número: piezas / uso).** 1: 4 / 63,74 %, 2: 5 / 79,36 %

![Plano CD-01-R0](evidencias/CD-01-R0_final.png)

## CD-01-R1

Trabajo **Comparativa FFD 9 piezas · CD-01-R1**. OSB 122 × 244 cm, sierra 3 mm, giro activado. Precio ilustrativo 25.000 CLP. Total 9 piezas.

| Orden | Pieza | Ancho cm | Alto cm | Cantidad |
| --- | --- | --- | --- | --- |
| 1 | A | 80 | 65 | 3 |
| 2 | B | 85 | 45 | 2 |
| 3 | C | 30 | 140 | 1 |
| 4 | D | 60 | 185 | 1 |
| 5 | E | 45 | 45 | 2 |

| Motor | Colocadas | Tableros | Disponible cm² | Ocupada cm² | No usada cm² | Uso % |
| --- | --- | --- | --- | --- | --- | --- |
| FFD | 9 | 3 | 89.304 | 42.600 | 46.704 | 47,70 |
| CutLess | 9 | 2 | 59.536 | 42.600 | 16.936 | 71,55 |


**FFD, por tablero (número: piezas / uso).** 1: 3 / 64,25 %, 2: 4 / 65,25 %, 3: 2 / 13,61 %

**CutLess, por tablero (número: piezas / uso).** 1: 4 / 63,74 %, 2: 5 / 79,36 %

![Plano CD-01-R1](evidencias/CD-01-R1_final.png)

## CD-A-alto-+2-R0

Trabajo **CD-A-alto-+2-R0**. OSB 122 × 244 cm, sierra 3 mm, giro desactivado. Precio ilustrativo 25.000 CLP. Total 9 piezas.

| Orden | Pieza | Ancho cm | Alto cm | Cantidad |
| --- | --- | --- | --- | --- |
| 1 | A | 80 | 67 | 3 |
| 2 | B | 85 | 45 | 2 |
| 3 | C | 30 | 140 | 1 |
| 4 | D | 60 | 185 | 1 |
| 5 | E | 45 | 45 | 2 |

| Motor | Colocadas | Tableros | Disponible cm² | Ocupada cm² | No usada cm² | Uso % |
| --- | --- | --- | --- | --- | --- | --- |
| FFD | 9 | 3 | 89.304 | 43.080 | 46.224 | 48,24 |
| CutLess | 9 | 3 | 89.304 | 43.080 | 46.224 | 48,24 |


**FFD, por tablero (número: piezas / uso).** 1: 3 / 64,25 %, 2: 3 / 54,02 %, 3: 3 / 26,45 %

**CutLess, por tablero (número: piezas / uso).** 1: 4 / 63,74 %, 2: 4 / 68,13 %, 3: 1 / 12,85 %

[Plano comparativo](evidencias/CD-A-alto-+2-R0.png)

## RNF03-R1

Trabajo **RNF03-R1**. OSB 122 × 244 cm, sierra 3 mm, giro activado. Precio ilustrativo 25.000 CLP. Total 50 piezas.

| Orden | Pieza | Ancho cm | Alto cm | Cantidad |
| --- | --- | --- | --- | --- |
| 1 | A | 30 | 40 | 20 |
| 2 | B | 40 | 50 | 20 |
| 3 | C | 20 | 30 | 10 |

| Motor | Colocadas | Tableros | Disponible cm² | Ocupada cm² | No usada cm² | Uso % |
| --- | --- | --- | --- | --- | --- | --- |
| FFD | 50 | 3 | 89.304 | 70.000 | 19.304 | 78,38 |
| CutLess | 50 | 3 | 89.304 | 70.000 | 19.304 | 78,38 |


**FFD, por tablero (número: piezas / uso).** 1: 15 / 96,08 %, 2: 22 / 96,75 %, 3: 13 / 42,33 %

**CutLess, por tablero (número: piezas / uso).** 1: 15 / 96,08 %, 2: 22 / 96,75 %, 3: 13 / 42,33 %

[Plano de la campaña original](../evidencias/RNF03-R1.png)

## P050-45-R0

Trabajo **P050-45-R0**. OSB 122 × 244 cm, sierra 3 mm, giro desactivado. Precio ilustrativo 25.000 CLP. Total 50 piezas.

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

| Motor | Colocadas | Tableros | Disponible cm² | Ocupada cm² | No usada cm² | Uso % |
| --- | --- | --- | --- | --- | --- | --- |
| FFD | 50 | 8 | 238.144 | 114.594 | 123.550 | 48,12 |
| CutLess | 50 | 7 | 208.376 | 114.594 | 93.782 | 54,99 |


**FFD, por tablero (número: piezas / uso).** 1: 5 / 74,05 %, 2: 6 / 61,56 %, 3: 5 / 36,21 %, 4: 8 / 70,02 %, 5: 6 / 33,06 %, 6: 7 / 40,12 %, 7: 9 / 52,53 %, 8: 4 / 17,39 %

**CutLess, por tablero (número: piezas / uso).** 1: 5 / 74,05 %, 2: 6 / 61,56 %, 3: 7 / 55,84 %, 4: 8 / 65,96 %, 5: 7 / 42,78 %, 6: 10 / 56,49 %, 7: 7 / 28,28 %

[Plano de la campaña original](../evidencias/P050-45-R0.png)

## P300-53-R1

Trabajo **P300-53-R1**. OSB 122 × 244 cm, sierra 3 mm, giro activado. Precio ilustrativo 25.000 CLP. Total 300 piezas.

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

| Motor | Colocadas | Tableros | Disponible cm² | Ocupada cm² | No usada cm² | Uso % |
| --- | --- | --- | --- | --- | --- | --- |
| FFD | 300 | 105 | 3.125.640 | 2.734.928 | 390.712 | 87,50 |
| CutLess | 300 | 107 | 3.185.176 | 2.734.928 | 450.248 | 85,86 |


**FFD, por tablero (número: piezas / uso).** 1: 2 / 89,99 %, 2: 2 / 89,99 %, 3: 2 / 89,99 %, 4: 2 / 89,99 %, 5: 2 / 89,99 %, 6: 2 / 89,99 %, 7: 2 / 89,99 %, 8: 2 / 89,99 %, 9: 2 / 89,99 %, 10: 2 / 89,99 %, 11: 2 / 89,99 %, 12: 2 / 89,99 %, 13: 2 / 89,99 %, 14: 2 / 89,99 %, 15: 2 / 89,99 %, 16: 2 / 89,99 %, 17: 2 / 89,99 %, 18: 2 / 89,99 %, 19: 2 / 89,99 %, 20: 2 / 89,99 %, 21: 2 / 89,99 %, 22: 3 / 92,48 %, 23: 3 / 92,48 %, 24: 2 / 88,11 %, 25: 2 / 88,11 %, 26: 2 / 88,11 %, 27: 2 / 88,11 %, 28: 2 / 88,11 %, 29: 2 / 88,11 %, 30: 2 / 88,11 %, 31: 2 / 88,11 %, 32: 2 / 88,11 %, 33: 2 / 88,11 %, 34: 2 / 88,11 %, 35: 2 / 88,11 %, 36: 2 / 88,11 %, 37: 2 / 88,11 %, 38: 2 / 88,11 %, 39: 2 / 88,11 %, 40: 2 / 88,11 %, 41: 2 / 88,11 %, 42: 2 / 88,11 %, 43: 2 / 88,11 %, 44: 2 / 88,11 %, 45: 2 / 88,11 %, 46: 2 / 88,11 %, 47: 2 / 88,11 %, 48: 2 / 88,11 %, 49: 2 / 88,11 %, 50: 2 / 88,11 %, 51: 4 / 85,40 %, 52: 4 / 85,40 %, 53: 4 / 85,40 %, 54: 4 / 85,40 %, 55: 4 / 85,40 %, 56: 4 / 85,40 %, 57: 4 / 85,40 %, 58: 4 / 85,40 %, 59: 4 / 85,40 %, 60: 4 / 85,40 %, 61: 4 / 85,40 %, 62: 4 / 85,40 %, 63: 4 / 85,40 %, 64: 4 / 85,40 %, 65: 4 / 85,40 %, 66: 4 / 85,40 %, 67: 4 / 85,40 %, 68: 4 / 85,40 %, 69: 4 / 85,40 %, 70: 4 / 85,40 %, 71: 4 / 85,40 %, 72: 4 / 85,40 %, 73: 4 / 85,40 %, 74: 4 / 85,40 %, 75: 3 / 75,95 %, 76: 3 / 92,01 %, 77: 3 / 92,01 %, 78: 3 / 92,01 %, 79: 2 / 84,93 %, 80: 2 / 84,93 %, 81: 2 / 84,93 %, 82: 2 / 84,93 %, 83: 2 / 84,93 %, 84: 2 / 84,93 %, 85: 2 / 84,93 %, 86: 2 / 84,93 %, 87: 2 / 84,93 %, 88: 2 / 84,93 %, 89: 2 / 84,93 %, 90: 2 / 84,93 %, 91: 2 / 84,93 %, 92: 2 / 84,93 %, 93: 2 / 84,93 %, 94: 2 / 84,93 %, 95: 2 / 84,93 %, 96: 4 / 90,18 %, 97: 4 / 90,18 %, 98: 4 / 90,18 %, 99: 4 / 90,18 %, 100: 4 / 85,06 %, 101: 7 / 92,82 %, 102: 7 / 92,82 %, 103: 7 / 92,82 %, 104: 7 / 92,82 %, 105: 8 / 71,35 %

**CutLess, por tablero (número: piezas / uso).** 1: 2 / 89,99 %, 2: 2 / 89,99 %, 3: 2 / 89,99 %, 4: 2 / 89,99 %, 5: 2 / 89,99 %, 6: 2 / 89,99 %, 7: 2 / 89,99 %, 8: 2 / 89,99 %, 9: 2 / 89,99 %, 10: 2 / 89,99 %, 11: 2 / 89,99 %, 12: 2 / 89,99 %, 13: 2 / 89,99 %, 14: 2 / 89,99 %, 15: 2 / 89,99 %, 16: 2 / 89,99 %, 17: 2 / 89,99 %, 18: 2 / 89,99 %, 19: 2 / 89,99 %, 20: 2 / 89,99 %, 21: 3 / 92,48 %, 22: 3 / 92,48 %, 23: 3 / 92,48 %, 24: 2 / 88,11 %, 25: 2 / 88,11 %, 26: 2 / 88,11 %, 27: 2 / 88,11 %, 28: 2 / 88,11 %, 29: 2 / 88,11 %, 30: 2 / 88,11 %, 31: 2 / 88,11 %, 32: 2 / 88,11 %, 33: 2 / 88,11 %, 34: 2 / 88,11 %, 35: 2 / 88,11 %, 36: 2 / 88,11 %, 37: 2 / 88,11 %, 38: 2 / 88,11 %, 39: 2 / 88,11 %, 40: 2 / 88,11 %, 41: 2 / 88,11 %, 42: 2 / 88,11 %, 43: 2 / 88,11 %, 44: 2 / 88,11 %, 45: 2 / 88,11 %, 46: 2 / 88,11 %, 47: 2 / 88,11 %, 48: 2 / 88,11 %, 49: 2 / 88,11 %, 50: 2 / 88,11 %, 51: 4 / 85,40 %, 52: 4 / 85,40 %, 53: 4 / 85,40 %, 54: 4 / 85,40 %, 55: 4 / 85,40 %, 56: 4 / 85,40 %, 57: 4 / 85,40 %, 58: 4 / 85,40 %, 59: 3 / 78,32 %, 60: 3 / 78,32 %, 61: 3 / 78,32 %, 62: 3 / 78,32 %, 63: 3 / 78,32 %, 64: 3 / 78,32 %, 65: 3 / 78,32 %, 66: 2 / 68,86 %, 67: 2 / 68,86 %, 68: 2 / 68,86 %, 69: 2 / 68,86 %, 70: 2 / 68,86 %, 71: 2 / 68,86 %, 72: 2 / 68,86 %, 73: 2 / 68,86 %, 74: 2 / 68,86 %, 75: 3 / 68,39 %, 76: 3 / 92,01 %, 77: 3 / 92,01 %, 78: 3 / 92,01 %, 79: 3 / 92,01 %, 80: 3 / 92,01 %, 81: 3 / 92,01 %, 82: 3 / 92,01 %, 83: 3 / 92,01 %, 84: 3 / 92,01 %, 85: 3 / 92,01 %, 86: 3 / 92,01 %, 87: 3 / 92,01 %, 88: 3 / 92,01 %, 89: 3 / 92,01 %, 90: 3 / 92,01 %, 91: 3 / 92,01 %, 92: 3 / 92,01 %, 93: 3 / 92,01 %, 94: 3 / 92,01 %, 95: 3 / 92,01 %, 96: 3 / 81,79 %, 97: 3 / 81,79 %, 98: 3 / 81,79 %, 99: 3 / 81,79 %, 100: 3 / 92,50 %, 101: 6 / 84,43 %, 102: 6 / 84,43 %, 103: 6 / 84,43 %, 104: 6 / 84,43 %, 105: 10 / 89,19 %, 106: 10 / 89,19 %, 107: 4 / 35,68 %

[Plano de la campaña original](../evidencias/P300-53-R1.png)
