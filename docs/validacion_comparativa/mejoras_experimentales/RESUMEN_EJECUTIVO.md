# Resumen ejecutivo de OPT-01

**M7 + BL3 obtuvo el menor consumo en las 300 configuraciones independientes.** Utilizó 17.908 tableros, 192 menos que CutLess actual (1,06 %) y 194 menos que FFD. Mejoró 76 casos, empató en 224 y empeoró en 0. Sus 300 distribuciones fueron completas y geométricamente válidas.

La mediana pasó de **3,43 ms a 35,50 ms**. El aumento mediano emparejado fue de 32,75 ms. El p95 total de las muestras pasó de 64,06 ms a 458,28 ms.

BL3 agregó **5 tableros** de ahorro a M3 en 5 casos y **3** a M7 en 3 casos. Entre las búsquedas locales sobre CutLess, CutLess + BL3 registró el mayor ahorro, con 53 tableros en 46 casos.

BL1 ofreció el mejor equilibrio entre las búsquedas locales sobre CutLess. Ahorró 47 tableros con una mediana de 4,82 ms. CutLess + BL3 alcanzó 13,69 ms de mediana.

M3 anticipada ahorró 176 tableros con una mediana de 8,20 ms. M7 anticipada elevó el ahorro a 189 con una mediana de 17,88 ms. Para una evaluación posterior conviene probar M3 anticipada de extremo a extremo y usar M7 + BL3 como referencia de calidad. La integración productiva queda pendiente de confirmar el RNF-03 con la interacción completa y de evaluar pedidos reales.

Con un precio supuesto de **25.000 CLP por tablero**, el ahorro de 192 tableros equivale a **4.800.000 CLP** en estas entradas sintéticas.

[Informe técnico](INFORME_TECNICO.md) · [Indicadores](indicadores.csv) · [Integridad](INTEGRIDAD.md)
