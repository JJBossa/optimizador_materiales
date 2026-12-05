# Validación comparativa CutLess

La campaña ejecuta el motor de empaquetado directamente y mantiene una copia experimental para la política FFD. No necesita servidor, base de datos ni cuenta. Usa Python 3.13.12 y las dependencias declaradas en el repositorio. La referencia evaluada es `03f1a76ea01d1ea2fe3a046991ec1f857883fb51`.

## Ejecutar desde la raíz del fork

Con las dependencias ya instaladas en `.venv`, elige una sesión nueva para obtener nuevas mediciones.

```bash
sesion=$(mktemp -d /tmp/cutless-comparativa.XXXXXX)
printf 'Sesión: %s\n' "$sesion"
.venv/bin/python tools/validacion_comparativa/ejecutar_validacion.py --sesion "$sesion"
.venv/bin/python tools/validacion_comparativa/exportar.py --sesion "$sesion" --salida "$sesion/entrega"
.venv/bin/python -m unittest discover -s tools/validacion_comparativa/tests -v
```

Usa la misma ruta de sesión al reanudar una interrupción. Cada archivo de caso completo registra los dos algoritmos y se conserva al reanudar. Un caso interrumpido antes de escribir su archivo se mide de nuevo. Las mediciones pueden variar entre sesiones. Para recalcular los costos usa `exportar.py --precios 15000 25000 35000` sobre la misma sesión, o modifica las celdas B2:B4 de Configuración experimental en Excel.

## Inventario de evidencia

- [Informe técnico](../../docs/validacion_comparativa/INFORME_VALIDACION_COMPARATIVA.md) y [PDF](../../docs/validacion_comparativa/INFORME_VALIDACION_COMPARATIVA.pdf).
- [Catálogo de entradas y resultados](../../docs/validacion_comparativa/CATALOGO_COMPLETO_DE_CASOS.md) y [PDF](../../docs/validacion_comparativa/CATALOGO_COMPLETO_DE_CASOS.pdf).
- [Libro de datos](../../docs/validacion_comparativa/DATOS_EXPERIMENTALES.xlsx), [reproducción manual](../../docs/validacion_comparativa/REPRODUCCION_MANUAL.md) y [resumen de defensa](../../docs/validacion_comparativa/RESUMEN_DEFENSA.md).
- [Tablas CSV, resultados completos JSON, entorno y manifiesto](../../docs/validacion_comparativa/resultados/). Los CSV usan comas, UTF-8 con BOM y punto decimal.
- [Gráficos de campaña](../../docs/validacion_comparativa/graficos/) y [planos a escala](../../docs/validacion_comparativa/evidencias/) en PNG y SVG.

Los nombres `conjunto`, `caso`, `algoritmo` y `tablero` relacionan catálogo, configuraciones, comparaciones, resultados y coordenadas. El JSON conserva inventario y resultados completos. El archivo de tiempos separa la vuelta de calentamiento de las muestras estadísticas. Los informes usan valores redondeados para lectura y las tablas estructuradas conservan las cifras originales.
