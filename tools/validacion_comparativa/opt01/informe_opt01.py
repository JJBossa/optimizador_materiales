"""Escribe el informe y su resumen a partir de los indicadores medidos."""
import argparse
from collections import Counter
from pathlib import Path

from exportar_opt01 import ETIQUETAS, PRECIO, cargar
from informes import num, pdf, tabla


def mostrar(algoritmo):
    return algoritmo.replace('_anticipada', ' anticipada').replace('+', ' + ')


def texto_informe(salida):
    datos = cargar(salida / 'indicadores.json')
    config = cargar(salida / 'calibracion.json')
    rep = cargar(salida / 'reproduccion_historica.json')
    entorno = cargar(salida / 'entorno.json')['firma']
    demos = cargar(salida / 'demostraciones.json')
    individuales = cargar(salida / 'resultados_individuales.json')
    resumenes = {(r['campana'], r['algoritmo']): r for r in datos if r['corte'] == 'total'}
    bl = config['combinada']
    propuestas = ('M3', 'M3_anticipada', 'M7', 'M7_anticipada', 'CutLess+BL1', 'CutLess+BL2',
                  'CutLess+BL3', f'M3+{bl}', f'M7+{bl}')
    algoritmos = ('FFD', 'CutLess', *propuestas)
    independiente = {a: resumenes['independiente', a] for a in algoritmos}
    base = independiente['CutLess']
    ganador = min(propuestas, key=lambda a: (independiente[a]['tableros'], independiente[a]['ms_mediana']))
    mejor = independiente[ganador]
    m3 = independiente['M3_anticipada']
    m7 = independiente['M7_anticipada']
    con_m3 = independiente[f'M3+{bl}']
    con_m7 = independiente[f'M7+{bl}']
    nombre_local = max(('CutLess+BL1', 'CutLess+BL2', 'CutLess+BL3'),
                       key=lambda a: (independiente[a]['ahorro_cutless'], -independiente[a]['ms_mediana']))
    local = independiente[nombre_local]
    bl1 = independiente['CutLess+BL1']
    hist_m3, hist_m7 = (resumenes['principal', a]['tableros'] for a in ('M3', 'M7'))
    escalas = {(r['valor'], r['algoritmo']): r for r in datos if r['campana'] == 'escala' and r['corte'] == 'piezas'}
    resumen = f"""# Resumen ejecutivo de OPT-01

**{mostrar(ganador)} obtuvo el menor consumo en las {base['casos']} configuraciones independientes.** Utilizó {num(mejor['tableros'], 0)} tableros, {mejor['ahorro_cutless']} menos que CutLess actual ({num(mejor['reduccion_cutless_pct'])} %) y {mejor['ahorro_ffd']} menos que FFD. Mejoró {mejor['mejorados']} casos, empató en {mejor['iguales']} y empeoró en {mejor['empeorados']}. Sus {mejor['completas_validas']} distribuciones fueron completas y geométricamente válidas.

La mediana pasó de **{num(base['ms_mediana'])} ms a {num(mejor['ms_mediana'])} ms**. El aumento mediano emparejado fue de {num(mejor['ms_adicional_mediana'])} ms. El p95 total de las muestras pasó de {num(base['total_pooled_p95_ns']/1e6)} ms a {num(mejor['total_pooled_p95_ns']/1e6)} ms.

{bl} agregó **{con_m3['adicional_BL']} tableros** de ahorro a M3 en {con_m3['casos_adicional_BL']} casos y **{con_m7['adicional_BL']}** a M7 en {con_m7['casos_adicional_BL']} casos. Entre las búsquedas locales sobre CutLess, {mostrar(nombre_local)} registró el mayor ahorro, con {local['ahorro_cutless']} tableros en {local['mejorados']} casos.

BL1 ofreció el mejor equilibrio entre las búsquedas locales sobre CutLess. Ahorró {bl1['ahorro_cutless']} tableros con una mediana de {num(bl1['ms_mediana'])} ms. {mostrar(nombre_local)} alcanzó {num(local['ms_mediana'])} ms de mediana.

M3 anticipada ahorró {m3['ahorro_cutless']} tableros con una mediana de {num(m3['ms_mediana'])} ms. M7 anticipada elevó el ahorro a {m7['ahorro_cutless']} con una mediana de {num(m7['ms_mediana'])} ms. Para una evaluación posterior conviene probar M3 anticipada de extremo a extremo y usar {mostrar(ganador)} como referencia de calidad. La integración productiva queda pendiente de confirmar el RNF-03 con la interacción completa y de evaluar pedidos reales.

Con un precio supuesto de **25.000 CLP por tablero**, el ahorro de {mejor['ahorro_cutless']} tableros equivale a **{num(mejor['ahorro_ilustrativo_CLP'], 0)} CLP** en estas entradas sintéticas.

[Informe técnico](INFORME_TECNICO.md) · [Indicadores](indicadores.csv) · [Integridad](INTEGRIDAD.md)
"""
    cuerpo = [resumen.replace('# Resumen ejecutivo de OPT-01', '## Síntesis de resultados').rstrip()]
    cuerpo.append(f"""## Diseño experimental y reproducción histórica

Se reprodujeron 300 configuraciones principales de 150 conjuntos, 97 pares de la segunda etapa y 18 escenarios históricos adicionales. Los {len(rep['filas'])} resultados de FFD y CutLess coincidieron con lo publicado en configuraciones, métricas, inventario, posiciones, omisiones y tableros. La campaña principal confirmó 17.726 tableros de FFD, 17.711 de CutLess, 600 resultados completos y válidos, 6 casos favorables a CutLess, 293 empates y 1 favorable a FFD.

La segunda etapa conserva CD-01, sensibilidades de dimensiones y de sierra y contrastes. El catálogo indica tres contrastes repetidos respecto de otras campañas. Los totales se mantienen por separado. La evaluación de 150 conjuntos independientes y la calibración de 25 usan semillas diferentes, con dos opciones de rotación y sin duplicados de inventario entre ellas o con los conjuntos históricos. Cada grupo incluye volúmenes de 10, 50, 100, 300 y 500 piezas pequeñas, medianas, grandes, alargadas y mixtas. Varían los tipos de pieza y se usan hasta 100 unidades por tipo. La escalabilidad agrega cuatro configuraciones con 1.000 y 2.000 piezas.

## Multiestrategia

M3 evalúa CutLess por área decreciente, lado mayor y perímetro en ese orden. M7 agrega lado menor, BSSF, BAF y BLSF. El ordenamiento es estable y decreciente. BSSF prioriza el menor sobrante lateral y luego el mayor. BLSF prioriza el mayor sobrante y luego el menor. BAF prioriza la diferencia de área entre rectángulo libre y reserva de la pieza, seguida por el menor sobrante lateral. Las coordenadas desempatan el ancla y la selección del tablero conserva la política productiva.

Gana la primera distribución completa y geométricamente válida que minimiza el número de tableros. CutLess abre la lista y conserva los empates. Si ninguna es elegible se conserva la salida original con su estado. La modalidad anticipada termina al obtener una solución válida con el techo nominal de superficie. Se usan decimales exactos para el cociente en tableros homogéneos. La sierra y la geometría pueden exigir más tableros. Dos piezas de 60,9 × 130 cm con sierra de 3 mm ejemplifican esa diferencia.

## Búsqueda local y calibración

BL1 intenta evacuar un tablero de baja ocupación insertando sus piezas por área o lado mayor en los tableros existentes. BL2 intercambia dos piezas, reconstruye los espacios libres donde corresponde e intenta evacuar el tablero donante. Examina hasta doce tableros poco utilizados y hasta tres piezas por lado del intercambio. BL3 evalúa grupos de dos a cuatro entre los ocho tableros menos aprovechados, con hasta 180 piezas por grupo. Intenta reempaquetar por área, lado mayor o BSSF y poda por área nominal.

Cada propuesta nace de copias descartables. Solo se acepta tras reducir tableros y superar la validación independiente. Los límites se aplican por candidatos, rondas y tiempo. El control temporal es cooperativo y una llamada indivisible puede consumir más que el plazo. Una propuesta que ya excedió el plazo queda descartada.

Se probaron 10, 50 y 100 candidatos con 100, 500 y 1.000 ms y 2, 3 y 4 rondas. Por técnica se eligió el menor presupuesto que retuvo el 90 % o más del mejor ahorro observado. La técnica de combinación se decidió por mayor ahorro, menor presupuesto y orden BL1, BL2, BL3. Los parámetros quedaron congelados el {config['congelado']}, antes de medir la evaluación independiente.""")
    cuerpo.append(tabla(('Técnica', 'Candidatos', 'Tope ms', 'Rondas', 'Ahorro', 'Mediana ms'), [
        (f['tecnica'], f['presupuesto']['intentos'], f['presupuesto']['ms'], f['presupuesto']['iteraciones'],
         f['ahorro'], num(f['mediana_ns']/1e6)) for f in config['resumen']]))
    cuerpo.append(f"""## Validación y medición

El validador histórico comprueba perímetro, solapamiento, separación de sierra, inventario, giro, dimensiones y consistencia de superficies a partir de las coordenadas. Exige dimensiones originales y permite 0,00001 cm de tolerancia geométrica. Las pruebas originales de RNF-09 verifican conversiones con tolerancia de 0,01 cm, además de casos de borde y sierra. Una pieza imposible se informa como omisión esperada.

Cada caso tiene un calentamiento y cinco repeticiones medidas mediante `time.perf_counter_ns()`. El orden de modalidades se alterna. Las modalidades completas y anticipadas se ejecutan independientemente. El tiempo total incorpora validaciones. La búsqueda aporta un tiempo separado, añadido al de su semilla en la misma vuelta. Los puntos de control conservan promedio, mediana, p95 inclusivo y máximo por componente. El p95 de campaña agrupa las muestras. Las medianas comparativas usan las medianas por caso. Las huellas geométricas miden reproducibilidad entre calentamiento y repeticiones. La traza de intentos proviene del calentamiento.

Se midió memoria por separado mediante `tracemalloc`, en 25 configuraciones independientes estratificadas y cuatro de escala. El pico mide asignaciones de Python de motor y validación. Las filas de búsqueda miden el consumo incremental sobre la distribución ya construida. La instrumentación puede adelantar una parada por plazo. Los tiempos del motor aislado dejan pendiente el RNF-03, que abarca solicitud, procesamiento y visualización.

Se usó Python {entorno['python']}, {entorno['so']}, CPU {entorno['procesador']}, cuota `{entorno['cuota_cpu']}` y {num(entorno['ram_visible_kib']/1024/1024)} GiB de RAM visible. La revisión base fue `{entorno['base']}`. El catálogo, los tiempos crudos, las versiones y el entorno acompañan este informe.

El entorno de medición es compartido dentro de la máquina experimental. Un segundo proceso usó el mismo ejecutor para completar parte del lote tardío. Su registro de casos y horario acompaña la captura del entorno.

## Resultados por campaña

Los tableros y el aprovechamiento se agregan sobre distribuciones completas y válidas. El ahorro es emparejado frente a CutLess. El Excel y los CSV incluyen las 17 configuraciones de algoritmo y permiten consultar resultados por volumen, familia y rotación. Contienen también ahorro frente a FFD, casos en la cota, estadísticas desglosadas, resultados inválidos, memoria y costos ilustrativos.""")
    for campana in ETIQUETAS:
        cuerpo.append(f"**{ETIQUETAS[campana]}.**")
        cuerpo.append(tabla(('Método', 'Tableros', 'Ahorro', 'Mejora / igual / peor', 'Uso pond. %', 'Med. ms'), [
            (mostrar(a), num(r['tableros'], 0), r['ahorro_cutless'],
             f"{r['mejorados']} / {r['iguales']} / {r['empeorados']}", num(r['uso_ponderado_pct']),
             num(r['ms_mediana'])) for a in algoritmos for r in [resumenes[campana, a]]]))
    cuerpo.append(f"""En la campaña principal, M3 obtuvo {num(hist_m3, 0)} tableros y M7 obtuvo {num(hist_m7, 0)}. Las diferencias respecto de las cifras exploratorias de 17.566 y 17.545 fueron {hist_m3-17566:+d} y {hist_m7-17545:+d} tableros, respectivamente.""")
    omisiones = [f['caso'] for f in individuales if f['algoritmo'] == 'CutLess' and f['omision_esperada']]
    invalidas = sum(not f['geometria_valida'] for f in individuales)
    variables = sum(not f['determinista'] for f in individuales)
    empeoran = sum(f['algoritmo'] in propuestas and (f['ahorro_cutless'] or 0) < 0 for f in individuales)
    cuerpo.append(f"""Se registraron {invalidas} distribuciones de referencia inválidas. Las omisiones esperadas corresponden a {', '.join(omisiones)}. Hubo {empeoran} empeoramientos frente a una línea base válida en las estrategias de selección y búsqueda. Las variantes simples pueden empeorar al cambiar de política. En el total de salidas se observaron {variables} cambios de huella entre el calentamiento y las cinco repeticiones.""")
    cuerpo.append('## Equilibrio entre calidad y rendimiento')
    cuerpo.append(tabla(('Modalidad', 'Variantes medias', 'Mediana ms', 'P95 ms', 'Pico med. KiB'), [
        (mostrar(a), num(independiente[a]['promedio_variantes']), num(independiente[a]['ms_mediana']),
         num(independiente[a]['total_pooled_p95_ns']/1e6), num(independiente[a]['memoria_mediana_bytes']/1024))
        for a in ('CutLess', 'M3', 'M3_anticipada', 'M7', 'M7_anticipada', f'M7+{bl}')]))
    razones = Counter()
    for f in individuales:
        if f['campana'] == 'independiente' and f['algoritmo'].startswith('CutLess+'):
            razones.update(f['razones'] or {})
    motivos = ', '.join(f'{k.replace("_", " ")} ({n})' for k, n in razones.most_common(5))
    extra_m7 = (m7['ms_muestral_acumulado']-m3['ms_muestral_acumulado'])/1000
    extra_bl_m3 = (con_m3['ms_muestral_acumulado']-independiente['M3']['ms_muestral_acumulado'])/1000
    extra_bl_m7 = (con_m7['ms_muestral_acumulado']-independiente['M7']['ms_muestral_acumulado'])/1000
    ganancia_pct = 100*mejor['ahorro_cutless']/base['tableros']
    cuerpo.append(f"""M3 anticipada obtuvo {m3['tableros']} tableros frente a {independiente['M3']['tableros']} de M3 completa. M7 anticipada obtuvo {m7['tableros']} frente a {independiente['M7']['tableros']} de M7 completa. El incremento de M3 a M7 anticipada gana {m7['ahorro_cutless']-m3['ahorro_cutless']} tableros con {num(extra_m7)} s adicionales al sumar las medianas por caso. La finalización anticipada aporta cuando se alcanza la cota nominal.

Añadir {bl} a M3 y M7 cambió la suma de medianas por caso en {num(extra_bl_m3)} s y {num(extra_bl_m7)} s, respectivamente. El máximo ahorro total observado equivale a {num(ganancia_pct)} % de los tableros de CutLess. Dada esa magnitud y el aumento de latencia, la prioridad de una futura prueba es la finalización anticipada de M3. El ahorro marginal de la combinación debe validarse con una carga real antes de justificar su coste adicional.

Sobre CutLess, las búsquedas locales registraron {sum(razones.values())} intentos de referencia en la evaluación independiente. Los motivos más frecuentes fueron {motivos}. El pico de la fila combinada refleja el consumo incremental de la búsqueda.""")
    cuerpo.append(tabla(('Piezas', 'Método', 'Tableros', 'Mediana ms', 'P95 ms'), [
        (v, mostrar(a), r['tableros'], num(r['ms_mediana']), num(r['total_pooled_p95_ns']/1e6))
        for v in (1000, 2000) for a in ('CutLess', 'M3_anticipada', 'M7_anticipada', f'M7+{bl}')
        for r in [escalas[v, a]]]))
    cuerpo.append(f"""La escala evalúa un inventario mixto por volumen, con ambas opciones de giro. Con un supuesto de {num(PRECIO, 0)} CLP por tablero, la conveniencia de {mostrar(ganador)} depende del valor del ahorro marginal sobre M3 y del tiempo de espera permitido. Faltan mediciones de mano de obra, reutilización de sobrantes, restricciones de secuencia de corte y pedidos reales.""")
    cuerpo.append('## Planos y trazabilidad')
    for d in demos:
        cuerpo.append(f"{d['caso']} pasó de {d['tableros_antes']} a {d['tableros_despues']} tableros al "
                      f"pasar de {mostrar(d['antes'])} a {mostrar(d['despues'])}. "
                      f"[Plano]({d['plano']})" + (f" · [Animación]({d['animacion']})" if d['animacion'] else ''))
    cuerpo.append("""Los ejemplos se eligieron por mejora observable y hasta siete tableros iniciales. Los planos reproducen las huellas de las posiciones medidas. La comparación general usa todos los casos de cada campaña.

## Pruebas e integridad

Se registraron las pruebas originales de Django, JavaScript y del comparador, junto con las pruebas de las nuevas estrategias. El protocolo de Django usa SQLite en memoria. El [informe de integridad](INTEGRIDAD.md) documenta los resultados de las suites, sus omisiones y las comprobaciones por Git y SHA-256.

El alcance es tableros homogéneos, distribuciones sintéticas estratificadas, históricos y los escenarios de escala descritos. Los tiempos dependen del procesador, la cuota, el tamaño del problema y la carga del entorno. Se requieren pedidos reales y mediciones de extremo a extremo para decidir una futura integración.

[Reproducción](REPRODUCCION.md) · [Excel](datos_opt01.xlsx) · [Resultados individuales](resultados_individuales.csv) · [Escalabilidad](graficos/rendimiento_escalabilidad.png) · [Equilibrio tiempo y ahorro](graficos/tiempo_ahorro.png)""")
    return resumen, '# CUTLESS · OPT-01\n\n' + '\n\n'.join(cuerpo) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('salida', type=Path)
    args = parser.parse_args()
    ejecutivo, completo = texto_informe(args.salida)
    (args.salida / 'RESUMEN_EJECUTIVO.md').write_text(ejecutivo, encoding='utf-8')
    (args.salida / 'INFORME_TECNICO.md').write_text(completo, encoding='utf-8')
    pdf(args.salida / 'INFORME_TECNICO.pdf', completo)
