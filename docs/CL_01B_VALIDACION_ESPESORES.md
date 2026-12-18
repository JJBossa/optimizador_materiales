# CL-01B · Validación de entradas y catálogo compartido

## Configuración del tablero

En creación, edición y duplicación, los cuatro campos del tablero permiten escribir dígitos y usar una coma o un punto como separador decimal. Una edición incompatible se rechaza completa y conserva el valor y la selección anteriores. Se puede borrar, sustituir una selección y dejar el valor temporalmente vacío o con un separador mientras se escribe. Los teclados móviles conservan el modo decimal. Los rangos, la precisión y los campos obligatorios siguen validados en el formulario y en Django. El formulario conserva lo que devuelve el servidor para que el usuario pueda corregir el dato enviado.

El cambio reutiliza el formulario y la selección de medidas habituales de [CL-01A](CL_01A_CORRECCION_ESPESOR.md). El script se aplica a ancho, alto, espesor y sierra. Los campos de piezas y de catálogo conservan su comportamiento.

## Por qué puede aparecer «No especificado»

La migración `0012_espesor_materiales` agrega los campos de espesor. La `0013_espesores_materiales_predefinidos` completa nulos en fichas compartidas que ya coinciden por nombre y medidas internas en centímetros. Con el catálogo vacío, `0013` se registra como aplicada y quedan cero fichas. `build.sh` instala dependencias, comprueba la configuración y recopila estáticos. La inicialización del catálogo es un paso aparte.

El selector siempre ofrece seis opciones. Consulta la ficha compartida por coincidencia exacta y toma la de menor identificador si ya existen duplicados. Una ficha ausente o con espesor nulo se muestra como «No especificado», con o sin permiso de costos. Se confirmó el comportamiento con datos locales. El estado de la base en producción está pendiente de comprobar mediante las consultas de abajo.

Cuando las migraciones están aplicadas y faltan fichas o espesores que deban inicializarse, basta el comando existente `python cut/manage.py crear_materiales_predefinidos`. Crea únicamente las fichas canónicas faltantes, completa espesores nulos y conserva los espesores vigentes, los precios, las descripciones y los materiales personalizados. Tampoco escribe en optimizaciones, plantillas ni presupuestos. La ejecución en producción requiere autorización. Un espesor nulo elegido deliberadamente también se completaría, así que revisa con quien administra el catálogo antes de autorizar la carga. Las fichas renombradas o con otras dimensiones se conservan, y el comando crearía la ficha canónica si falta la coincidencia exacta.

## Diagnóstico de solo lectura en Supabase

Identifica el proyecto y el esquema que usa el servicio de CutLess en la configuración privada del entorno. Usa el SQL Editor de ese proyecto con acceso autorizado. Las consultas usan el esquema habitual `public`. Si el servicio usa otro esquema, sustituye `public` por el nombre verificado. Si el editor solo muestra el resultado de `ROLLBACK`, ejecuta la consulta `SELECT` o `WITH` del bloque por separado. Evita adjuntar credenciales o datos de usuarios al diagnóstico.

Primero comprueba que existan las tablas y la columna nueva.

```sql
BEGIN TRANSACTION READ ONLY;

SELECT to_regclass('public.django_migrations') AS tabla_migraciones,
       to_regclass('public.cutless_material') AS tabla_materiales,
       EXISTS (
           SELECT 1
           FROM information_schema.columns
           WHERE table_schema = 'public'
             AND table_name = 'cutless_material'
             AND column_name = 'espesor_mm'
       ) AS tiene_columna_espesor;

ROLLBACK;
```

Si existe `django_migrations`, comprueba las dos migraciones. Si falta alguna o la columna, confirma primero el proyecto y el esquema y revisa el estado del despliegue y de las migraciones.

```sql
BEGIN TRANSACTION READ ONLY;

SELECT name, applied
FROM public.django_migrations
WHERE app = 'cutless'
  AND name IN ('0012_espesor_materiales', '0013_espesores_materiales_predefinidos')
ORDER BY name;

ROLLBACK;
```

Si existe la columna, compara cada opción con la ficha que consulta CutLess. La consulta devuelve solo las seis claves del catálogo y sus espesores.

```sql
BEGIN TRANSACTION READ ONLY;

WITH esperadas(orden, nombre, ancho_cm, alto_cm, espesor_inicial_mm) AS (
    VALUES (1, 'OSB',            122, 244, 11.1::numeric),
           (2, 'MDF',            122, 244, 18::numeric),
           (3, 'MDF',            183, 244, 18::numeric),
           (4, 'Melamina',       183, 244, 18::numeric),
           (5, 'Contrachapado',  122, 244, 15::numeric),
           (6, 'Tablero',        152, 244, 18::numeric)
)
SELECT e.nombre, e.ancho_cm, e.alto_cm, e.espesor_inicial_mm,
       COALESCE(f.coincidencias, 0) AS fichas_coincidentes,
       f.espesor_mm AS espesor_vigente_mm,
       CASE
           WHEN f.coincidencias IS NULL THEN 'Ficha ausente'
           WHEN f.espesor_mm IS NULL THEN 'No especificado'
           WHEN f.espesor_mm = e.espesor_inicial_mm THEN 'Valor inicial'
           ELSE 'Valor vigente distinto del inicial'
       END AS estado
FROM esperadas e
LEFT JOIN LATERAL (
    SELECT m.espesor_mm, count(*) OVER () AS coincidencias
    FROM public.cutless_material m
    WHERE m.es_predefinido IS TRUE
      AND m.nombre = e.nombre AND m.ancho = e.ancho_cm AND m.alto = e.alto_cm
    ORDER BY m.id
    LIMIT 1
) f ON true
ORDER BY e.orden;

ROLLBACK;
```

- **Ficha ausente o espesor nulo.** El resultado explica «No especificado». Si corresponde inicializar esos valores, el comando existente cubre ese caso.
- **Más de una ficha coincidente.** La consulta refleja la que usa CutLess. Revisa las fichas compartidas antes de una carga autorizada. El comando conserva los duplicados que ya existan.
- **Espesor vigente presente.** Conserva ese valor aunque difiera del inicial. Si la interfaz aún muestra «No especificado», comprueba que el servicio usa la misma base y esquema, y que ejecuta la versión que incluye [CL-01A](CL_01A_CORRECCION_ESPESOR.md). Si el menú muestra el espesor correcto pero el campo no cambia al seleccionar, revisa la carga de `medidas-pred.js` en el navegador.

## Validación

- SQLite 3.50.4 y PostgreSQL 16.2 reprodujeron la aplicación de `0013` sobre un catálogo vacío. La inicialización creó las seis fichas y su repetición conservó las seis. Las pruebas de migraciones y catálogo también verificaron espesores editados, precios, materiales personalizados y registros históricos.
- Las consultas de diagnóstico se ejecutaron en PostgreSQL local antes y después de la inicialización. Mostraron seis fichas ausentes en la primera ejecución y los seis espesores iniciales en la segunda.
- SQLite ejecutó 592 pruebas, con 580 correctas y 12 omisiones previstas para ese motor. PostgreSQL pasó las 592. JavaScript pasó 83 pruebas y la suite de validación comparativa pasó 10.
- El [recorrido Chromium 156](../cut/cutless/tests/browser/espesor-habitual.cjs) usa dos cuentas sintéticas y verifica escritorio y emulación móvil de 390 × 844 píxeles. Comprueba las seis opciones con ambos permisos, entrada y pegado, edición de selecciones, borrado, recuperación tras errores de servidor, cambios de catálogo y conservación de un espesor histórico al editar y duplicar.
- SHA-256 de `cut/cutless/packing.py` en el `main` original de partida y en CL-01B: `042490d3ffec1a4edb23b90147f16afb74bf5a1cb898fb03c3566ae965145cea`.

Para repetir la regresión desde `cut/`, configura una base desechable por motor y ejecuta `python manage.py test cutless.tests usuarios --noinput`, `python manage.py check` y `python manage.py makemigrations --check --dry-run`.

Para Chromium, ejecuta estos comandos desde la raíz del repositorio con las dependencias de Django y Playwright instaladas y Chromium disponible en `/usr/bin/chromium`. La variable `CUTLESS_CHROMIUM` permite elegir otro ejecutable.

```bash
cl01b_tmp=$(mktemp -d)
export CUTLESS_ENV=development CUTLESS_DB_ENGINE=sqlite
export CUTLESS_DB_PATH="$cl01b_tmp/browser.sqlite3"
export CUTLESS_MEDIA_ROOT="$cl01b_tmp/media"
export CUTLESS_TEST_FIXTURE="$cl01b_tmp/fixture.json"
export CUTLESS_TEST_PASSWORD=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')
export CUTLESS_TEST_BASE=http://127.0.0.1:3011
python cut/manage.py migrate --noinput
python cut/manage.py shell < cut/cutless/tests/browser/fixtures-cl01a.py
python cut/manage.py runserver 127.0.0.1:3011 --noreload &
cl01b_server=$!
curl --retry 10 --retry-connrefused --retry-delay 1 --fail --silent \
  --output /dev/null "$CUTLESS_TEST_BASE/usuarios/login/"
node cut/cutless/tests/browser/espesor-habitual.cjs
kill "$cl01b_server"
```

El recorrido modifica dos fichas sintéticas. Usa una base desechable nueva para cada ejecución y elimina el directorio temporal tras revisar los resultados.
