"""Informe, guía y apoyo para defensa generados desde la sesión."""
from collections import Counter
import shutil
import subprocess
from tempfile import TemporaryDirectory

from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen.canvas import Canvas

from informes import num, pdf, tabla


def detalle(p):
    c = p['configuracion']
    piezas = tabla(['Orden', 'Pieza', 'Ancho cm', 'Alto cm', 'Cantidad'], [
        [q[k] for k in ('orden', 'nombre', 'ancho_cm', 'alto_cm', 'cantidad')] for q in c['piezas']])
    resultados = tabla(['Motor', 'Colocadas', 'Tableros', 'Disponible cm²', 'Ocupada cm²',
                        'No usada cm²', 'Uso %'], [
        [a, m['colocadas'], m['tableros'], num(m['area_disponible_cm2'], 0),
         num(m['area_usada_cm2'], 0), num(m['area_no_usada_cm2'], 0), num(m['aprovechamiento_pct'])]
        for a, r in p['resultados'].items() for m in [r['metricas']]])
    return piezas, resultados


def documentos(salida, pares, entorno, trazas, comp, seleccion, traza):
    byid = {p['configuracion']['caso']: p for p in pares}
    piezas, r0 = detalle(byid['CD-01-R0'])
    _, r1 = detalle(byid['CD-01-R1'])
    pasos = tabla(['Paso', 'Pieza', 'FFD tablero', 'FFD x/y cm', 'CutLess tablero', 'CutLess x/y cm'], [
        [a['paso'], a['id'], a['tablero'], '/'.join(num(x, 1) for x in a['posicion'][:2]),
         b['tablero'], '/'.join(num(x, 1) for x in b['posicion'][:2])]
        for a,b in zip(trazas['CD-01-R0']['FFD'], trazas['CD-01-R0']['CutLess'])])
    totales = Counter(r['estado'] for p in pares for r in p['resultados'].values())
    sensibilidad = Counter((r['grupo'], r['ganador']) for r in comp)
    hist = tabla(['Caso', 'FFD publicado', 'CutLess publicado', 'FFD actual', 'CutLess actual'], [
        [r['caso'], *r['tableros_publicados'].values(), r['tableros_FFD'], r['tableros_CutLess']]
        for r in comp if r['grupo'] == 'contraste'])
    resumen_t = tabla(['Caso', 'Motor', 'Mín. µs', 'Máx. µs', 'Media µs', 'Mediana µs', 'Desv. µs', 'P95 µs'], [
        [caso, motor, *[num(r['tiempos'][k]/1000, 2) for k in
          ('min_ns','max_ns','media_ns','mediana_ns','desv_ns','p95_ns')]]
        for caso in trazas for motor, r in byid[caso]['resultados'].items()])
    informe = f'''# CutLess · Informe de casos demostrativos

Ingeniería en Informática · INACAP · Defensa de título · Diciembre de 2026

## Resumen ejecutivo

CD-01 reprodujo **tres tableros para FFD y dos para CutLess**, con y sin rotación. CutLess alcanzó el mínimo de dos para esta instancia. Los {len(pares)} pares de esta etapa se analizaron por separado de la campaña original.

## Objetivo y antecedentes

La campaña principal comparó 300 pares de 150 conjuntos y registró 600 resultados válidos. FFD usó 17.726 tableros y CutLess 17.711, una diferencia acumulada del 0,085 %. Hubo 6 casos favorables a CutLess, 293 empates y 1 favorable a FFD. El aprovechamiento medio fue 64,49 % frente a 64,55 %. CD-01 procede de una búsqueda dirigida de configuraciones favorables y no pertenece a esos 300 pares. Se utiliza para explicar una decisión geométrica concreta.

## Código evaluado y metodología

Revisión {entorno['revision_motor']}. Rama {entorno['rama']}. Motor SHA-256 {entorno['sha_motor']}. FFD SHA-256 {entorno['sha_ffd']}. Se invocaron ambas funciones existentes con los mismos argumentos, incluyendo orden estable por área, gestión de espacios libres, giro opcional y reserva de sierra. La instrumentación observó marcos Python mediante sys.settrace. Cada llamada real a la búsqueda de ancla conserva claves y posiciones compatibles. Las compatibilidades no visitadas se reconstruyeron posteriormente y se marcan como contrafactuales. Las dos funciones observadas devolvieron exactamente los mismos resultados que las ejecuciones sin instrumentación.

## Entradas y orden

OSB de 122 × 244 cm, área de 29.768 cm² por tablero. Sierra de 3 mm (0,3 cm) en los dos casos principales. Precio ilustrativo de 25.000 CLP.

{piezas}
El recorrido observado fue D1, A1, A2, A3, C1, B1, B2, E1, E2. Las áreas unitarias de los tipos en dicho orden fueron 11.100, 5.200, 4.200, 3.825 y 2.025 cm².

## Resultados de CD-01-R0 · Sin giro

{r0}
## Resultados de CD-01-R1 · Con giro

{r1}
El giro habilitó evaluaciones adicionales para piezas no cuadradas. Los tableros, posiciones y orientaciones elegidas coincidieron exactamente con R0. Ninguna pieza quedó girada.

## Trazabilidad y distribución

Coordenadas del vértice superior izquierdo. El eje X crece hacia la derecha e Y hacia abajo. Los dos casos principales comparten esta distribución.

{pasos}
## Decisión determinante y geometría

Antes de C1, el tablero 1 contiene D1 y tiene 11.100 cm² ocupados. El tablero 2 contiene A1, A2 y A3 y tiene 15.600 cm² ocupados. FFD visita el tablero 1, encuentra el ancla (60,3; 0) y se detiene. Su compatibilidad con el tablero 2 se comprobó después. CutLess compara ambos candidatos. En el tablero 1 quedarían 14.468 cm² nominales y en el 2 quedarían 9.968 cm². Elige colocar C1 en (80,3; 0) del tablero 2. La puntuación utiliza área nominal, no la superficie del rectángulo libre.

Después de C1, FFD coloca B1 en el tablero 1 y B2 en el 2. CutLess coloca B1 en el 2 y B2 en el 1. Tras B2, el tablero 1 de CutLess conserva junto a D1 un rectángulo de 61,7 × 185,3 cm, suficiente para E1 y E2 con sierra. En FFD, C1 fragmenta ese sector. Los espacios de ancho suficiente para E1 tienen alturas de 45,0 o 13,4 cm y la reserva interior requiere 45,3 cm de alto. A la derecha, los espacios restantes son demasiado estrechos. En el tablero 2 de FFD, el pasillo junto a las A mide 41,7 cm de ancho y la franja inferior mide 2,8 cm de alto. E1 abre el tercer tablero y E2 cabe en ese mismo tablero.

## Validez y mínimo de tableros

El validador independiente comprobó inventario, dimensiones, límites, separación, orientación, coordenadas y superficies. Hubo {totales['valido']} resultados válidos y completos, {totales['invalido']} inválidos, {totales['incompleto']} incompletos y {totales['error']} con error. Las 9 piezas suman 42.600 cm². El cociente con 29.768 cm² es aproximadamente 1,431. La cota es dos y CutLess presenta una colocación válida con dos tableros en ambas configuraciones. Esta certificación se limita a CD-01.

## Sensibilidad al ancho de sierra y al giro

En los 14 pares (0, 1, 2, 3, 4, 5 y 10 mm con y sin giro) se reprodujo la diferencia 3 frente a 2. Estos valores de sierra están dentro del rango del formulario. El CSV conserva el uso, área no ocupada y validez de cada par.

## Sensibilidad dimensional

Se ajustó de a un eje por vez, para un único tipo, en −2, −1, +1 o +2 cm. Hubo 40 conjuntos y 80 pares. CutLess usó menos tableros en {sensibilidad['dimensional','CutLess']}, empató en {sensibilidad['dimensional','empate']} y FFD usó menos en {sensibilidad['dimensional','FFD']}. El empate fue CD-A-alto-+2-R0, con A de 80 × 67 cm y giro desactivado. Ambos usaron tres tableros. Al habilitar el giro, esa misma entrada volvió a producir tres frente a dos. La sensibilidad es local a la configuración seleccionada.

## Contrastes históricos

{hist}
RNF03-R1 reprodujo también el 78,38 % de uso. Se utilizó el catálogo publicado para los tres contrastes, incluido el favorable a FFD. No se agregó una búsqueda sintética complementaria. Los contrastes y las variantes dirigidas se mantienen separados de los resultados históricos.

## Rendimiento del motor

Cinco calentamientos y treinta repeticiones medidas por algoritmo para R0 y R1. Entradas nuevas equivalentes, orden alternado, reloj perf_counter_ns y resultados deterministas. La observación de la traza, validación, escritura y dibujos quedan fuera del cronómetro. El percentil 95 usa interpolación inclusiva.

{resumen_t}
Entorno {entorno['so']}. Python {entorno['python'].split()[0]}. Ejecución {entorno['inicio']} a {entorno['fin']}, {num(entorno['duracion_s'], 3)} s para la etapa de cálculo. No se midió la respuesta web.

## Impacto económico ilustrativo

A 25.000 CLP por tablero, el costo de adquisición para CD-01 es 75.000 CLP con FFD y 50.000 CLP con CutLess. La diferencia es 25.000 CLP y 29.768 cm² de superficie no utilizada, con una mejora de 23,85 puntos porcentuales de aprovechamiento. El libro recalcula costos al editar el precio. La compra de tableros es un componente del costo de fabricación.

## Evidencias, alcance y conclusiones

- [Plano final R0](evidencias/CD-01-R0_final.png), [plano final R1](evidencias/CD-01-R1_final.png), [decisión C1](evidencias/CD-01-R0_decision_C1.png) y [secuencia animada](evidencias/CD-01-R0_secuencia.gif).
- [Traza completa](resultados/trazabilidad_decisiones.json), [planillas por caso](CASOS_DEMOSTRATIVOS.xlsx) y [guía de reproducción](GUIA_REPRODUCCION_CASOS_DEMOSTRATIVOS.md).

El ahorro de un tablero, 33,33 % para CD-01, ilustra el efecto que puede tener la elección de C1. La evidencia general sigue siendo la diferencia de 0,085 % en los 300 pares. Las posiciones son geométricamente válidas bajo el modelo digital de sierra. Establecer una secuencia física compatible con guillotina o CNC requiere otra evaluación.

## Referencias y reproducción

Código original: cut/cutless/packing.py. Comparador y validación: tools/validacion_comparativa/ffd_2d.py y validador_geometrico.py. Instrumentación: traza_demostrativa.py. Campaña general: [informe anterior](../INFORME_VALIDACION_COMPARATIVA.md). La [guía](GUIA_REPRODUCCION_CASOS_DEMOSTRATIVOS.md) incluye entradas exactas, imágenes de referencia y comandos.
'''
    guia = '''# Guía de reproducción · Casos demostrativos

En CutLess, inicia sesión y abre el optimizador. Configura OSB y centímetros. Usa el nombre de trabajo indicado, define el tablero y la sierra en milímetros, y activa el giro según el caso. Añade los tipos en el orden indicado y ejecuta Generar plan de corte. Contrasta exclusivamente la columna CutLess con la interfaz. Para FFD emplea la herramienta experimental. Todos los casos de esta guía están dentro de los límites dimensionales y de cantidad del formulario.

## Comandos desde la raíz del fork

```bash
sesion=$(mktemp -d /tmp/cutless-etapa2.XXXXXX)
.venv/bin/python tools/validacion_comparativa/ejecutar_demostrativos.py --sesion "$sesion/datos"
.venv/bin/python tools/validacion_comparativa/exportar_demostrativos.py --sesion "$sesion/datos" --salida "$sesion/entrega"
```
'''
    for p in seleccion:
        c = p['configuracion']
        ident = c['caso']
        nombre = 'Comparativa FFD 9 piezas · '+ident if ident in trazas else ident
        entradas, resultados = detalle(p)
        guia += f'''\n## {ident}

Trabajo **{nombre}**. OSB {c['ancho_cm']} × {c['alto_cm']} cm, sierra {c['sierra_mm']} mm, giro {'activado' if c['rotacion'] else 'desactivado'}. Precio ilustrativo 25.000 CLP. Total {c['solicitadas']} piezas.

{entradas}
{resultados}
'''
        for motor, r in p['resultados'].items():
            guia += f'\n**{motor}, por tablero (número: piezas / uso).** ' + ', '.join(
                f'{t["tablero"]}: {t["piezas"]} / {num(t["aprovechamiento_pct"])} %' for t in r['tableros'])+'\n'
        if ident in trazas:
            guia += f'\n![Plano {ident}](evidencias/{ident}_final.png)\n'
        elif c['grupo'] == 'contraste':
            guia += f'\n[Plano de la campaña original](../evidencias/{ident}.png)\n'
        else:
            guia += f'\n[Plano comparativo](evidencias/{ident}.png)\n'
    defensa = '''# Defensa de título · Casos demostrativos CutLess

## Diapositiva 6 · Validación y resultado

- **Campaña general.** 300 pares, 17.726 tableros FFD frente a 17.711 CutLess, diferencia 0,085 %. Balance 6 favorables a CutLess, 293 empates y 1 favorable a FFD. [Balance de la campaña](../graficos/05_balance.png).
- **Ejemplo dirigido CD-01.** 9 piezas válidas, 3 tableros FFD frente a 2 CutLess. Uso de 47,70 % frente a 71,55 %. Reducción del 33,33 % exclusivamente en este caso. [Planos finales](evidencias/CD-01-R0_final.png).

El tablero 2 admite C1 dejando 9.968 cm² frente a 14.468 cm² en el tablero 1. CutLess lo elige y conserva el espacio que necesitan E1 y E2. Con 42.600 cm² pedidos y 29.768 cm² por tablero, dos es el mínimo para este caso. A 25.000 CLP por tablero, se ilustra una diferencia de 25.000 CLP. [Decisión C1](evidencias/CD-01-R0_decision_C1.png).

## Guion oral · 60–90 segundos

En la campaña general comparamos trescientos pares con la misma geometría y distinta regla para escoger tablero. CutLess usó quince tableros menos en total, una diferencia del cero coma cero ochenta y cinco por ciento, y la gran mayoría de los pares empató. Para explicar una diferencia concreta usamos aparte un caso dirigido de nueve piezas. Al colocar la quinta pieza, C1, FFD se detiene en el primer tablero compatible. CutLess compara y la envía al segundo, donde queda menos superficie nominal restante. Así conserva junto a D1 el espacio que necesitan las dos piezas cuadradas del final. Ambos resultados pasan el control geométrico, pero FFD necesita un tercer tablero y CutLess termina con dos. El área pedida supera la de un tablero, lo que certifica ese mínimo para este caso. Este ejemplo muestra el mecanismo. La magnitud general sigue siendo la de los trescientos pares, y antes de extrapolar a costos reales hacen falta órdenes de taller y restricciones de máquina.

## Preguntas probables

- **¿Se eligió por ser favorable?** Sí. Es un caso dirigido y su resultado se presenta aparte de la campaña general.
- **¿Qué hace fallar a FFD al final?** El hueco de 45 cm de alto junto a C1 es inferior a los 45,3 cm de reserva necesaria para una E en ese espacio interior.
- **¿Qué cambia con rotación?** Se evaluaron orientaciones adicionales en CD-01-R1 y se conservaron las mismas colocaciones. Una variante dimensional con A de 80 × 67 cm empató sin giro y recuperó la diferencia al habilitarlo.
- **¿Qué ocurre cuando FFD gana?** P300-53-R1 volvió a usar 105 tableros con FFD y 107 con CutLess. Sigue en los resultados.
- **¿El mínimo certifica optimalidad general o corte realizable en una máquina?** Certifica dos tableros en esta entrada. La secuencia física exige condiciones adicionales.
'''
    for nombre, texto in [('INFORME_CASOS_DEMOSTRATIVOS', informe),
                          ('GUIA_REPRODUCCION_CASOS_DEMOSTRATIVOS', guia),
                          ('RESUMEN_DEFENSA_CASOS_DEMOSTRATIVOS', defensa)]:
        (salida/(nombre+'.md')).write_text(texto, encoding='utf-8')
        if not nombre.startswith('RESUMEN'):
            destino = salida/(nombre+'.pdf')
            pdf(destino, texto)
            if shutil.which('pdfunite'):
                incluir_planos(destino, salida)


def incluir_planos(destino, salida):
    """Agrega tres láminas al PDF, con planos publicados en alta resolución."""
    with TemporaryDirectory() as tmp:
        from pathlib import Path
        temporal = Path(tmp)
        anexo = temporal/'planos.pdf'
        ancho, alto = landscape(A4)
        canvas = Canvas(str(anexo), pagesize=(ancho, alto))
        for nombre in ('CD-01-R0_final', 'CD-01-R1_final', 'CD-01-R0_decision_C1'):
            canvas.setFont('Helvetica-Bold', 14)
            canvas.drawString(32, alto-35, 'CutLess / '+nombre)
            canvas.drawImage(str(salida/'evidencias'/(nombre+'.png')), 32, 30, ancho-64, alto-80,
                             preserveAspectRatio=True, anchor='c')
            canvas.showPage()
        canvas.save()
        combinado = temporal/'combinado.pdf'
        subprocess.run(['pdfunite', str(destino), str(anexo), str(combinado)], check=True)
        shutil.copyfile(combinado, destino)
