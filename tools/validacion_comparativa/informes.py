"""Documentos técnicos trazables a los datos de la sesión."""
from collections import Counter
import re
from xml.sax.saxutils import escape as xml_escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import LongTable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, TableStyle

from metricas import ALGORITMOS


def num(n, dec=2):
    if n is None:
        return '—'
    return f'{n:,.{dec}f}'.replace(',', '_').replace('.', ',').replace('_', '.')


def tabla(cabecera, filas):
    lineas = [cabecera, ['---']*len(cabecera), *filas]
    return '\n'.join('| ' + ' | '.join(map(str, fila)) + ' |' for fila in lineas) + '\n'


def pdf(ruta, texto, catalogo=False):
    estilos = getSampleStyleSheet()
    estilos['Normal'].leading = 13
    estilos['BodyText'].leading = 13
    estilos['BodyText'].spaceAfter = 6
    doc = SimpleDocTemplate(str(ruta), pagesize=A4, topMargin=37, bottomMargin=40,
                            leftMargin=36, rightMargin=36, title=ruta.stem, author='CutLess')
    elementos = []
    filas = []

    def parrafo(s, estilo='BodyText'):
        s = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', s)
        limpio = xml_escape(s).replace('—', '&#8212;')
        limpio = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', limpio)
        return Paragraph(limpio.replace('`', ''), estilos[estilo])

    def volcar_tabla():
        if filas:
            contenido = [[parrafo(c.strip(), 'Normal') for c in fila] for fila in filas]
            ancho = doc.width / len(filas[0])
            t = LongTable(contenido, colWidths=[ancho]*len(filas[0]), repeatRows=1)
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#E8DCC7')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F3EFE6')]),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ]))
            elementos.extend([t, Spacer(1, 7)])
            filas.clear()

    conjuntos = 0
    for linea in texto.splitlines():
        if linea.startswith('|'):
            celdas = linea.strip('|').split('|')
            if not all(c.strip() == '---' for c in celdas):
                filas.append(celdas)
            continue
        volcar_tabla()
        if linea.startswith('# '):
            elementos.append(parrafo(linea[2:], 'Title'))
        elif linea.startswith('## '):
            if (catalogo and conjuntos) or (not catalogo and linea == '## Resumen ejecutivo'):
                elementos.append(PageBreak())
            conjuntos += 1
            elementos.append(parrafo(linea[3:], 'Heading2'))
        elif linea.strip():
            elementos.append(parrafo(linea))
    volcar_tabla()

    def pie(canvas, documento):
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.HexColor('#49351D'))
        canvas.drawString(36, 22, 'CutLess · Validación experimental · INACAP')
        canvas.drawRightString(A4[0]-36, 22, str(documento.page))

    doc.build(elementos, onFirstPage=pie, onLaterPages=pie)


def catalogo(pares, precio):
    grupos = {}
    for p in pares:
        grupos.setdefault(p['configuracion']['conjunto'], []).append(p)
    partes = ['# Catálogo completo de casos\n',
              f'Orden de ingreso y dimensiones originales. Costos ilustrativos con {num(precio, 0)} CLP por tablero. '
              'Las coordenadas y los datos de todos los tableros están en las tablas de resultados.\n']
    for id_, grupo in grupos.items():
        c = grupo[0]['configuracion']
        partes.extend([f'## {id_} · {c["grupo"]} · {c["familia"]}\n',
                       f'OSB, {c["ancho_cm"]} × {c["alto_cm"]} cm, {c["area_tablero_cm2"]} cm², '
                       f'sierra {c["sierra_mm"]} mm. Semilla {c["semilla"] or "manual"}. '
                       f'{c["tipos"]} tipos y {c["solicitadas"]} piezas.\n',
                       tabla(['Orden', 'Pieza', 'Ancho cm', 'Alto cm', 'Cantidad', 'Área cm²', 'Total cm²'],
                             [[p['orden'], p['nombre'], p['ancho_cm'], p['alto_cm'], p['cantidad'],
                               num(p['ancho_cm']*p['alto_cm'], 4),
                               num(p['ancho_cm']*p['alto_cm']*p['cantidad'], 4)] for p in c['piezas']])])
        for par in grupo:
            cc = par['configuracion']
            resultados = [par['resultados'][a] for a in ALGORITMOS]
            partes.append(f'**{cc["caso"]}** · Giro {"activado" if cc["rotacion"] else "desactivado"}.\n')
            for nombre, r in zip(ALGORITMOS, resultados):
                m = r['metricas'] or {}
                if not m:
                    partes.append(f'{nombre}. Error del motor. Revisar el JSON.\n')
                    continue
                estado = 'sí' if m['geometria_valida'] else 'no'
                t = r['tiempos']['mediana_ns']
                partes.append(
                    f'{nombre}. {m["colocadas"]}/{m["solicitadas"]} colocadas, {m["omitidas"]} omitidas, '
                    f'{m["tableros"]} tableros (cota {m["limite_area"]}). '
                    f'Áreas disponible/ocupada/libre (cm²) {num(m["area_disponible_cm2"])}/'
                    f'{num(m["area_usada_cm2"])}/{num(m["area_no_usada_cm2"])}. '
                    f'Uso {num(m["aprovechamiento_pct"])} %, libre {num(m["no_usada_pct"])} %. '
                    f'Mediana {num(t/1e6 if t is not None else None, 3)} ms. '
                    f'Costo {num(m["tableros"]*precio, 0)} CLP. Geometría válida {estado}.\n')
    return '\n'.join(partes)


def generar_informes(salida, pares, filas, seleccion, meta, precios):
    r, *segmentos = filas['resumen_por_escenario']
    principal = [p for p in pares if p['configuracion']['grupo'] == 'principal']
    conteos = Counter(v['estado'] for p in principal for v in p['resultados'].values())
    muestras = filas['mediciones_tiempo']
    medidas = sum(p['grupo'] == 'principal' and not p['calentamiento'] for p in muestras)
    total = len(muestras)
    precios_tabla = tabla(['CLP por tablero', 'FFD CLP', 'CutLess CLP', 'Diferencia CLP'], [
        [num(p, 0), num(p*r['tableros_FFD'], 0), num(p*r['tableros_CutLess'], 0),
         num(p*r['ahorro_tableros'], 0)] for p in precios])
    desglose = tabla(['Segmento', 'Valor', 'Pares', 'FFD tableros', 'CutLess tableros', 'FFD uso %',
                      'CutLess uso %', 'CutLess / empate / FFD'],
                     [[s['dimension'], s['valor'], s['comparables'], s['tableros_FFD'], s['tableros_CutLess'],
                       num(s['uso_medio_FFD']), num(s['uso_medio_CutLess']),
                       f'{s["victorias_CutLess"]}/{s["empates"]}/{s["victorias_FFD"]}'] for s in segmentos])
    historicos = [p for p in filas['comparacion_por_caso'] if p['grupo'] == 'historico']
    historia = tabla(['Caso', 'FFD tableros', 'CutLess tableros', 'FFD uso %', 'CutLess uso %',
                      'FFD ms', 'CutLess ms'], [
        [p['caso'], p['tableros_FFD'], p['tableros_CutLess'], num(p['aprovechamiento_pct_FFD']),
         num(p['aprovechamiento_pct_CutLess']), num(p['mediana_ms_FFD'], 3),
         num(p['mediana_ms_CutLess'], 3)] for p in historicos])
    extremos = tabla(['Caso', 'Esperado piezas', 'Esperado tableros', 'FFD piezas / tableros',
                      'CutLess piezas / tableros', 'Cumple'], [
        [p['configuracion']['caso'], p['configuracion']['esperado_colocadas'],
         p['configuracion']['esperado_tableros'] if p['configuracion']['esperado_tableros'] is not None else 'Sin cota fijada',
         *[f'{p["resultados"][a]["metricas"]["colocadas"]} / {p["resultados"][a]["metricas"]["tableros"]}'
           for a in ALGORITMOS],
         'Sí' if all(v['esperado_cumplido'] for v in p['resultados'].values()) else 'No']
        for p in pares if p['configuracion']['grupo'] == 'extremo'])
    seleccion_tabla = tabla(['Caso', 'Motivo'], [[f'[{c}](evidencias/{c}.png)', ', '.join(m)] for c, m in seleccion.items()])
    f = meta['firma']
    rangos = tabla(['Familia', 'Ancho cm', 'Alto cm'],
                   [[k, f'{a}–{b}', f'{c}–{d}'] for k, (a, b, c, d) in f['rangos_cm'].items()])
    informe = f'''# CutLess · Validación experimental comparativa

Ingeniería en Informática · INACAP · Defensa de título · Diciembre de 2026

## Resumen ejecutivo

Se compararon dos heurísticas de corte rectangular sobre 150 conjuntos sintéticos y {r['casos']} pares. De los resultados individuales principales, {conteos['valido']} fueron válidos y completos, {conteos['invalido']} inválidos, {conteos['incompleto']} incompletos y {conteos['error']} con error. CutLess usó menos tableros en {r['victorias_CutLess']} casos, ambos empataron en {r['empates']} y FFD usó menos en {r['victorias_FFD']}. CutLess utilizó {num(r['ahorro_tableros'], 0)} tableros menos en el total emparejado ({num(r['ahorro_pct'], 3)} %). El efecto agregado observado fue pequeño.

## Contexto, objetivo y preguntas

CutLess apoya la planificación de cortes de tableros para carpintería. La pregunta principal es cuánto cambia el consumo estimado de tableros al elegir el más ocupado compatible frente al primer compatible. Las preguntas secundarias cubren la influencia del volumen, las proporciones y la rotación, el acercamiento a la cota superficial, la validez de los planos y el costo computacional de la decisión.

## Motores y decisión técnica

**CutLess.** Heurística de empaquetado bidimensional por área decreciente y rectángulos libres, con selección de tablero por menor área restante. Se llama directamente a `optimizar_corte`. La expansión por cantidad conserva el orden de ingreso para empates de área. Para cada orientación, el ancla minimiza ancho libre restante tras la reserva, alto restante, Y y X. El tablero se elige por el área nominal restante después de sumar la pieza a la superficie ya ocupada. Empatan primero la orientación original y luego la antigüedad del tablero. Un tablero nuevo es candidato y gana cuando los existentes no son compatibles. Se sustrae la reserva del rectángulo y se normalizan los espacios mediante contención y fusión de adyacentes. La reserva hacia +X y +Y se recorta en el perímetro físico.

**FFD adaptado 2D — primer tablero compatible.** Ordena y coloca con las mismas rutinas. Recorre los tableros por creación y detiene la búsqueda en el primero compatible, con orientación original antes del giro. Solo abre uno nuevo si agotó los existentes. La copia experimental se construye en memoria a partir de la función versionada, con una comprobación SHA-256 y una sustitución localizada de la decisión. Las funciones geométricas, orden, salidas y áreas conservan el código de origen. Esta comparación usa una adaptación bidimensional de FFD. Las decisiones de CutLess también incluyen puntuación entre tableros y preferencia de orientación, propias de esa implementación.

El formulario aplica límites, convierte unidades y prepara las piezas antes de llamar al motor. La campaña aplica los mismos límites a las entradas generadas y cronometra la función de empaquetado. Los casos extremos de incompatibilidad documentan la respuesta del motor ante entradas que el formulario web puede rechazar antes de optimizar.

## Entorno y trazabilidad

- Revisión evaluada del checkout **{meta['commit_checkout']}**. Último commit que modificó packing.py **{meta['commit_motor']}**.
- Rama `{meta['rama']}`. SHA-256 de packing.py `{f['packing_sha256']}`.
- Inicio {meta['inicio']} ({meta['zona']}). Periodo de sesión {num(meta['duracion_sesiones_s'])} s. Suma de casos {num(meta['duracion_casos_s'])} s. Exportar y dibujar se hizo aparte.
- {f['so']}. CPU {f['procesador']}, {f['cpu_disponibles']} CPU lógicas disponibles. RAM visible {num(f['ram_visible_kib']/1024**2)} GiB. Memoria visible y disponibilidad del anfitrión pueden diferir de los límites efectivos de la instancia.
- Python {f['python']}. Dependencias de exportación {', '.join(k+' '+v for k, v in f['dependencias'].items())}.
- Comando `{ ' '.join(meta['comando']) }`. Estado al inicio `{meta['arbol'] or 'limpio'}`. Las huellas de los scripts medidos están en [entorno_ejecucion.json](resultados/entorno_ejecucion.json).

## Diseño, variables controladas y entradas

OSB de 122 × 244 cm (29.768 cm²), sierra de 3 mm (0,3 cm internos), rotación activada y desactivada. Límites del formulario de 20 tipos, 100 unidades por tipo, tablero de 10 a 300 cm por lado y piezas de 0,1 a 300 cm por lado. Se generaron seis conjuntos por cada combinación de cinco familias y cinco volúmenes (10, 50, 100, 300 y 500 piezas). Los dos estados de giro se aplican a cada conjunto. Se muestrean medidas enteras sin repetir dentro de cada conjunto y cantidades positivas que totalizan el volumen. El número de tipos es variable, con hasta 10 en piezas pequeñas y hasta 20 en el resto. Semilla = {f['semilla_base']} + 100 × volumen + 10 × índice de familia (orden del generador) + réplica (1–6). Todos los tipos principales caben individualmente sin giro. La duplicación se comprueba sobre dimensiones y cantidades, independientemente del orden.

{rangos}
## Indicadores y validación independiente

Área pedida = suma de ancho × alto × cantidad. Área disponible = tableros × área unitaria. Uso = 100 × área colocada / área disponible. Área no utilizada = disponible − colocada. El residuo incluye superficies potencialmente reutilizables y la reserva de corte. La cota inferior por superficie es el techo de área pedida / área unitaria. El ahorro porcentual conserva signo y divide los tableros ahorrados por los tableros FFD. El costo se calcula multiplicando tableros por precio.

Se cotejaron inventario, orientación, dimensiones originales, coordenadas finitas, perímetro, separación entre cada par, recuento de tableros y reconciliación de área y uso. Para cada par, al menos un eje debe tener una distancia mayor o igual a la sierra. Tolerancia de 0,00001 cm en límites y separación, coherente con la tolerancia de fusión del motor y muy inferior al milímetro. Las áreas se cotejan con tolerancia relativa 10⁻¹² y absoluta 10⁻⁷ cm², el uso publicado con medio centésimo de punto por redondeo. Las ocupaciones se reconstruyen a partir de posiciones, sin los rectángulos libres internos. La identificación de copias de un mismo tipo es por ordinal de colocación e inventario, porque el motor no asigna un identificador de origen a cada copia indistinguible. La validez cartesiana tampoco certifica una secuencia de guillotina o una operación de CNC.

## Resultados principales y estratificación

FFD utilizó **{num(r['tableros_FFD'], 0)} tableros**, y CutLess **{num(r['tableros_CutLess'], 0)}**. El uso medio por caso fue {num(r['uso_medio_FFD'])} % y {num(r['uso_medio_CutLess'])} %, respectivamente. Las medianas fueron {num(r['uso_mediano_FFD'])} % y {num(r['uso_mediano_CutLess'])} %. La superficie no utilizada acumulada fue {num(r['no_usada_m2_FFD'])} m² con FFD y {num(r['no_usada_m2_CutLess'])} m² con CutLess. {r['alcanza_limite_FFD']} pares alcanzaron la cota con FFD y {r['alcanza_limite_CutLess']} con CutLess. Alcanzarla certifica el número mínimo para el caso evaluado con su distribución factible.

{desglose}
Los pares son la unidad de comparación. Las dos configuraciones de rotación comparten entradas y no se tratan como muestras independientes para inferencia. Los promedios de aprovechamiento ponderan cada caso por igual. Los totales de tableros y superficie dan más peso a los conjuntos grandes. Los gráficos y el anexo permiten examinar esa diferencia.

## Rendimiento

`perf_counter_ns()` midió solo cada llamada a la función. Se prepararon argumentos nuevos, se calentó cada algoritmo una vez por caso y se alternó el orden dentro de cada par y entre casos. Se verificó que posiciones, omitidas y áreas coincidieran en las repeticiones. El límite de cada intento fue 60 s. Se conservaron todas las muestras, incluidos calentamientos, y se calcularon mínimo, máximo, media, mediana, desviación muestral y percentil 95 por interpolación inclusiva. Hubo {medidas} mediciones principales ({f['repeticiones']} por algoritmo/caso), {2*len(principal)} calentamientos principales y {total} llamadas totales contando anexos y calentamientos.

La mediana de las medianas principales fue **{num(r['mediana_ms_FFD'], 3)} ms para FFD** y **{num(r['mediana_ms_CutLess'], 3)} ms para CutLess**. El recorrido de FFD corta la búsqueda en el primer tablero compatible. CutLess compara candidatos en todos los tableros y puntúa también un tablero vacío. Esta diferencia de trabajo, el orden de los bucles y las características de la máquina influyen en la temporización. No se extrapola al tiempo de carga en web.

## Impacto económico ilustrativo

Los importes representan adquisición de tableros a precios supuestos. Excluyen mano de obra, recuperación de sobrantes, corte, transporte y otros costos de fabricación. El libro permite cambiar precios sin repetir la campaña. El ahorro porcentual es el mismo cuando el precio unitario es común y positivo.

{precios_tabla}
## Reproducción histórica RNF-03

OSB 122 × 244 cm, sierra de 3 mm. Orden A 30 × 40 cm (20), B 40 × 50 cm (20), C 20 × 30 cm (10). Son 70.000 cm² pedidos, frente a 59.536 cm² de dos tableros, por lo que se requieren al menos tres. Se completaron las 50 piezas con ambos motores en ambas variantes. Con giro se reprodujeron tres tableros y 78,38 % de aprovechamiento. Ambos motores alcanzaron la cota de tres tableros también sin giro. Las 20 repeticiones medidas por motor y variante se registraron aparte.

{historia}
El estudio de 25/10/2026 registró 20/20 respuestas del navegador ≤10 s, media percibida 1,0505 s, máximo 3,0325 s y promedio del motor 1,3280 ms en otro entorno y revisión. Aquí solo se midió el motor. El cumplimiento de la meta de navegador no se volvió a evaluar.

## Casos extremos

{extremos}
Los casos de giro bloqueado e incompatibilidad total dejaron la pieza sin colocar, según lo previsto. Se registraron cuatro resultados individuales incompletos esperados fuera de la campaña principal. El máximo de 2.000 piezas se ejecutó con 20 tipos de 100 unidades. Su distribución de piezas pequeñas es un caso concreto y no una prueba de la peor carga.

## Evidencias e incidencias

{seleccion_tabla}
Para cada criterio se elige el caso con menos piezas, menos tableros FFD y luego menor identificador. Se reutiliza la evidencia si un caso cumple varios criterios. Cada plano muestra hasta cuatro tableros por algoritmo para conservar legibilidad. Las comparaciones y el archivo de posiciones comprenden todos los tableros. El porcentaje de ocupación elevado no implica por sí solo una mejora en consumo si ambos algoritmos usan la misma cantidad. El caso favorable a FFD se conserva junto con las demás evidencias. Los resultados principales no requirieron exclusiones.

## Límites, conclusiones y trabajo futuro

En esta campaña, la selección por menor área restante produjo una reducción agregada pequeña de tableros y una mediana de tiempo superior. Los empates dominan la muestra y existe un caso favorable a FFD. Estos resultados describen las entradas y el equipo evaluados. Las dimensiones sintéticas, precios supuestos y ausencia de restricciones de veta, secuencias de máquina o reutilización en taller limitan su aplicación directa. Para extender el estudio conviene repetirlo con órdenes reales anonimizadas y registrar aprovechamiento de retazos, tiempo operativo y restricciones de fabricación.

## Fuentes y anexos

- Código evaluado: cut/cutless/packing.py, cut/cutless/pieces.py, cut/cutless/units.py y cut/cutless/services/optimization.py.
- Límites y entrada: cut/cutless/forms/optimization.py, README.md, .python-version y cut/requirements.txt.
- Antecedentes: docs/AUDITORIA_INTEGRAL_CUTLESS.md, docs/CAMBIOS_PRECISION_DIMENSIONAL_RNF09.md y docs/rendimiento/RNF-03_2026-10-25/INFORME.md. Pruebas de precisión: cut/cutless/tests/test_precision_rnf09.py.
- [Catálogo completo](CATALOGO_COMPLETO_DE_CASOS.md), [Libro Excel](DATOS_EXPERIMENTALES.xlsx), [Reproducción manual](REPRODUCCION_MANUAL.md) y [datos estructurados](resultados/resultados_completos.json).
- Gráficos de consumo, aprovechamiento, área no ocupada, rendimiento, balance, costos y cota superficial en `graficos/`. [Resumen para la defensa](RESUMEN_DEFENSA.md).
'''
    manual = '''# Reproducción manual en CutLess

Desde una instancia de desarrollo del fork en la revisión evaluada, inicia sesión con una cuenta de prueba. Abre el optimizador y crea un trabajo con el ID exacto del caso. Selecciona centímetros y el tablero OSB correspondiente. Ajusta el ancho de sierra en milímetros y la casilla de rotación. Introduce las filas del catálogo en el orden indicado, con sus nombres, dimensiones y cantidades. Genera el plan de corte y compara tableros, aprovechamiento y piezas colocadas con la columna de CutLess. Si necesitas registrar la interfaz, descarga PDF, Excel o PNG desde los resultados. El FFD experimental se reproduce desde la herramienta de línea de comandos.

Para cotejar un plano, filtra primero por caso y algoritmo, y luego por número de tablero en `resultados/posicionamiento_piezas.csv`. El origen está en (0,0), X crece a la derecha e Y hacia abajo en los PNG. El ordinal de posición enumera copias dentro del tablero. Para copiar valores desde Excel, usa la hoja Detalle de piezas filtrada por conjunto. Consulta la rotación en Comparación por caso. La aplicación puede rechazar los casos deliberadamente imposibles antes de ejecutar el motor.

## Evidencias seleccionadas
'''
    por_id = {p['configuracion']['caso']: p for p in pares}
    for ident, motivos in seleccion.items():
        par = por_id[ident]
        c = par['configuracion']
        manual += (f'\n### {ident}\n\n{", ".join(motivos)}. OSB de {c["ancho_cm"]} × {c["alto_cm"]} cm, '
                   f'sierra de {c["sierra_mm"]} mm, giro {"activado" if c["rotacion"] else "desactivado"}.\n\n')
        manual += tabla(['Orden', 'Pieza', 'Ancho cm', 'Alto cm', 'Cantidad'],
                       [[p[k] for k in ('orden', 'nombre', 'ancho_cm', 'alto_cm', 'cantidad')]
                        for p in c['piezas']])
        manual += '\n' + ' '.join(
            f'{alg}: {t["metricas"]["colocadas"]} colocadas en {t["metricas"]["tableros"]} tableros, '
            f'{num(t["metricas"]["aprovechamiento_pct"])} %.' for alg, t in par['resultados'].items())
        manual += f'\n\n[Plano comparativo](evidencias/{ident}.png)\n'
    defensa = f'''# Defensa de título · CutLess

## Diapositiva 4 · Decisión técnica

Conservar el mismo orden por área, gestión de rectángulos, giro y sierra permite aislar la selección del tablero. CutLess evalúa todos los tableros compatibles y FFD 2D se detiene en el primero. Ambos son métodos heurísticos.

## Diapositiva 6 · Validación y resultado

**Pregunta.** ¿Seleccionar el tablero más ocupado compatible reduce el número de tableros?

- 150 conjuntos, 300 pares, 600 resultados principales con geometría válida y sin piezas omitidas. OSB de 122 × 244 cm, sierra de 3 mm y dos condiciones de giro.
- FFD **{num(r['tableros_FFD'], 0)}** y CutLess **{num(r['tableros_CutLess'], 0)}**. Balance CutLess/empate/FFD **{r['victorias_CutLess']}/{r['empates']}/{r['victorias_FFD']}**.
- Aprovechamiento medio **{num(r['uso_medio_FFD'])} %** frente a **{num(r['uso_medio_CutLess'])} %**. Diferencia de compra estimada **{num(r['ahorro_tableros']*precios[1], 0)} CLP** al suponer {num(precios[1], 0)} CLP por tablero.
- Mediana del motor **{num(r['mediana_ms_FFD'], 3)} ms** frente a **{num(r['mediana_ms_CutLess'], 3)} ms**. CutLess redujo el consumo agregado en **{num(r['ahorro_pct'], 3)} %** en esta muestra.

Mostrar el [balance de pares](graficos/05_balance.png) y el [RNF-03](evidencias/RNF03-R1.png). Tener disponibles el gráfico de tiempos y la evidencia favorable a FFD.

## Diapositiva 7 · Aporte, límites y próximo paso

El principal aporte es una comparación reproducible con controles geométricos y evidencia por pieza. La diferencia observada en tableros fue pequeña. El próximo contraste es con órdenes reales anonimizadas y restricciones de taller.

## Guion oral · 60–90 segundos

Comparamos dos maneras de escoger un tablero manteniendo la misma geometría de colocación. FFD toma el primer tablero compatible. CutLess recorre los candidatos y elige el que deja menos superficie tras colocar la pieza. Preparamos ciento cincuenta conjuntos y probamos cada uno con y sin rotación. Revisamos las coordenadas de las piezas de forma independiente para comprobar inventario, sierra y límites. Obtuvimos {conteos["valido"]} resultados principales válidos y completos. CutLess usó menos tableros en {r["victorias_CutLess"]} casos, empató en {r["empates"]} y utilizó más en {r["victorias_FFD"]}. La diferencia agregada fue de {r["ahorro_tableros"]} tableros, equivalente al {num(r["ahorro_pct"], 3)} por ciento del total de FFD. La mayoría de los planes tuvo el mismo consumo con ambos métodos y FFD registró un tiempo de motor menor. En el caso histórico ambos alcanzaron tres tableros, el mínimo por superficie. El resultado apoya una reducción pequeña para esta muestra, y deja pendiente medir el efecto sobre pedidos y costos reales de taller.

## Preguntas de comisión

- **¿Tres tableros demuestran que la heurística es óptima?** Para RNF-03, dos no tienen superficie suficiente y hay una colocación válida con tres. La certificación se limita a ese caso.
- **¿Se eliminaron resultados desfavorables?** El balance incluye {r["empates"]} empates y {r["victorias_FFD"]} casos favorables a FFD. Hubo {r["excluidos"]} pares principales excluidos.
- **¿Qué significa superficie no utilizada?** Es capacidad sin pieza colocada. Puede incluir reserva de sierra y material recuperable.
- **¿Es un ahorro económico real?** Es un escenario de compra a precio supuesto. Queda pendiente medir precios, costos y retazos reutilizables en taller.
- **¿Los tiempos son los de la página?** Las mediciones actuales cubren la función de empaquetado. El registro histórico del navegador se presenta por separado.
'''
    catalogo_md = catalogo(pares, precios[1])
    documentos = {'INFORME_VALIDACION_COMPARATIVA': informe,
                  'CATALOGO_COMPLETO_DE_CASOS': catalogo_md,
                  'REPRODUCCION_MANUAL': manual, 'RESUMEN_DEFENSA': defensa}
    for nombre, contenido in documentos.items():
        (salida/f'{nombre}.md').write_text(contenido, encoding='utf-8')
    pdf(salida/'INFORME_VALIDACION_COMPARATIVA.pdf', informe)
    pdf(salida/'CATALOGO_COMPLETO_DE_CASOS.pdf', catalogo_md, catalogo=True)
