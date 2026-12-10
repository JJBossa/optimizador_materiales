# Reproducción de OPT-01

El estudio parte de `2f89c9a424ee57e2024f02743a96bb64ed00dae1`. La copia experimental del motor se construye en memoria con el mismo SHA-256 que la evidencia histórica. La comparación importa el motor original directamente y usa el validador geométrico existente. Las campañas y la medición principal se ejecutan desde la raíz del fork con Python 3.13.12 y la instalación local que ya declara CutLess. En `entorno.json` están las versiones, la máquina y la revisión.

## Reejecución en una sesión nueva

```bash
export PYTHONDONTWRITEBYTECODE=1
python=.venv/bin/python
herramientas=tools/validacion_comparativa/opt01
evidencia=docs/validacion_comparativa/mejoras_experimentales
sesion=$(mktemp -d /tmp/cutless-opt01.XXXXXX)
mkdir "$sesion/salida"
export MPLCONFIGDIR="$sesion/matplotlib"
salida="$sesion/salida"

"$python" "$herramientas/campanas.py" reproducir "$salida/reproduccion_historica.json"
"$python" "$herramientas/campanas.py" catalogo "$salida/catalogo.json"
cp "$evidencia/calibracion.json" "$salida/calibracion.json"
"$python" "$herramientas/ejecutar.py" evaluar --config "$salida/calibracion.json" \
  --linea-base "$salida/reproduccion_historica.json" --salida "$sesion/mediciones"
"$python" "$herramientas/ejecutar.py" memoria --config "$salida/calibracion.json" \
  --salida "$salida/memoria.json"
"$python" "$herramientas/exportar_opt01.py" --sesion "$sesion/mediciones" --salida "$salida"
"$python" "$herramientas/informe_opt01.py" "$salida"
```

El evaluador guarda un punto de control por configuración. Puede reanudarse con la misma ruta y la misma revisión. Los presupuestos congelados verifican la huella del catálogo. Para repetir también la selección de parámetros, sustituir la copia de `calibracion.json` por `ejecutar.py calibrar --config "$salida/calibracion.json"` en un directorio de salida nuevo. Volver a calibrar puede escoger otro presupuesto si se alcanza un límite temporal. La comparación de interés usa la configuración congelada.

## Pruebas

```bash
"$python" -m unittest discover -s "$herramientas" -p 'test_*.py' -v
"$python" -m unittest discover -s tools/validacion_comparativa/tests -v
env -i PATH="$PATH" PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$MPLCONFIGDIR" \
  "$python" "$herramientas/pruebas_producto.py"
node --test cut/cutless/tests/*.test.cjs cut/cutless/tests/js/*.test.cjs \
  cut/usuarios/tests_js/*.test.cjs cloudflare/recuperacion/worker.test.mjs
"$python" "$herramientas/verificar_integridad.py"
```

La suite Django usa SQLite en memoria y crea las tablas a partir de los modelos. Excluye las tres pruebas que aplican migraciones. La suite registra sus propias omisiones por características de PostgreSQL. Para verificar los hashes entregados desde la raíz del checkout, ejecutar `sha256sum -c "$evidencia/manifiesto.sha256"`.

## Lectura de evidencia

- `catalogo.json` y los CSV de catálogo contienen signos de rotación, semillas, piezas, sierra, dimensiones, campaña y referencia a configuraciones repetidas.
- `resultados_individuales.csv` y `resultados_individuales.json` incluyen métricas por configuración, algoritmo, ganadora, huella geométrica, estado y agregados de tiempo. El Excel enlaza las hojas por campaña, caso y algoritmo.
- `indicadores.csv` y `indicadores.json` contienen los agregados por campaña, volumen, familia y rotación. La columna `corte=total` reúne cada campaña. Los casos válidos e incompletos aparecen por separado.
- `mediciones_y_trazas.jsonl.gz` contiene una línea JSON por par campaña/caso, con candidatos evaluados, calentamiento, cinco muestras, cambios y razones de rechazo. `zcat` permite leer el contenido sin descomprimirlo en el repositorio.
- `calibracion.json` conserva los 450 ensayos de calibración, sus intentos y la regla de selección. `memoria.json` conserva los picos por ejecución instrumentada.
- Los JSON de `planos/` contienen las coordenadas verificadas y la traza del caso cuando hubo búsqueda. Los planos tienen las piezas a escala y las animaciones alternan los estados antes y después.
