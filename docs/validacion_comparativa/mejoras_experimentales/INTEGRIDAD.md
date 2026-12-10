# Integridad del sistema productivo

La investigación conserva los 665 archivos productivos y los 134 archivos de evidencia comparativa histórica idénticos byte a byte al commit base. El motor productivo se verificó también contra el `main` del fork y el `main` del repositorio original consultados por lectura de Git.

| Comprobación | Resultado |
| --- | --- |
| Rama de trabajo inicial | `test/cutless-validacion-comparativa-algoritmos` |
| Estado inicial de Git | Limpio, incluidos archivos sin seguimiento |
| Commit base | `2f89c9a424ee57e2024f02743a96bb64ed00dae1` |
| Rama experimental local | `experiment/cutless-multiestrategia-busqueda-local` |
| Main del fork al iniciar | `03f1a76ea01d1ea2fe3a046991ec1f857883fb51` |
| Main del repositorio original al iniciar | `7c213d6e0b4373824dfbce1b2768dff992de4e4b` |
| Referencias remotas al cierre | Ambos `main` conservaron las huellas iniciales. La rama experimental existe localmente |
| SHA-256 inicial y final de `cut/cutless/packing.py` | `042490d3ffec1a4edb23b90147f16afb74bf5a1cb898fb03c3566ae965145cea` |
| Diferencia productiva entre base y main del fork | Vacía, descontando las carpetas históricas de validación |
| Diferencia frente al commit base | Solo adiciones en las dos carpetas autorizadas |
| SQLite local preexistente | Su huella SHA-256 se mantuvo idéntica |
| Aplicación web, servicios y dependencias | Se usaron el código productivo y el entorno local existentes para ejecutar pruebas aisladas |
| Cambios publicados | 0 |

Las comprobaciones de solo lectura al inicio fueron `git status --porcelain=v1 --untracked-files=all`, `git ls-remote --symref` para ambos repositorios y `sha256sum`. Los hashes individuales y las referencias locales de la auditoría están en `integridad_git.json`. El manifiesto de entrega cubre los resultados, los registros, los archivos de auditoría y los scripts nuevos. Su propia huella se puede verificar mediante el objeto Git que lo contiene.

## Pruebas originales y experimentales

| Batería | Resultado |
| --- | --- |
| Django original | 573 ejecutadas, 561 aprobadas y 12 omitidas, sin fallos |
| JavaScript y Worker originales | 83 aprobadas, sin fallos |
| Validación comparativa histórica | 10 aprobadas, sin fallos |
| Variantes nuevas | 10 aprobadas, sin fallos |
| Reejecución final de empaquetado y RNF-09 | 19 aprobadas, sin fallos |

SQLite en memoria se inicializó a partir del esquema de los modelos. El primer piloto mostró que la ruta de SQLite representada como `Path` impedía que el runner identificara correctamente la base en memoria al cerrar la conexión. Se estableció un nombre SQLite de tipo cadena únicamente en el runner experimental y la suite completa terminó correctamente.

Las 12 omisiones son las registradas por Django para características no disponibles en SQLite o requisitos de sus pruebas. Se excluyeron tres pruebas que ejecutan migraciones explícitas. La batería de navegador extremo a extremo queda fuera de esta ejecución. Las pruebas de los paquetes originales se ejecutaron con almacenamiento temporal y una configuración local explícita de desarrollo. `pruebas/` conserva las salidas detalladas. La comprobación funcional abarca la suite aislada ejecutada y la reproducción histórica.

Las consultas remotas se limitaron a leer las referencias y el empaquetador publicado. No se ejecutaron migraciones, operaciones de producción, cambios de infraestructura ni instalaciones. Los commits se guardaron en la rama experimental local.

[Repositorio original](https://github.com/gy0kuroo/optimizador_materiales) · [Fork de trabajo](https://github.com/JJBossa/optimizador_materiales)
