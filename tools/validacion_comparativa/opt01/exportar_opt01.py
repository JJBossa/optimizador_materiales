"""Consolida mediciones, inventarios, trazas y evidencia gráfica de OPT-01."""
import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path
from statistics import mean, median

from campanas import huella
from ejecutar import REPETICIONES, resumen
from ejecutar_validacion import json_escribir
from exportar import csv_guardar, hoja
from graficos import planos, plt
from informes import num
from busqueda import Presupuesto, buscar
from estrategias import M3, M7, ejecutar_motor, firma_solucion, multiestrategia
from openpyxl import Workbook
from PIL import Image, ImageDraw, ImageFont

PRECIO = 25_000
ETIQUETAS = dict(principal='Campaña histórica principal', segunda='Segunda etapa histórica',
                 independiente='Evaluación independiente', escenarios='Escenarios históricos adicionales',
                 escala='Escalabilidad')
MEDIDAS = ('media_ns', 'mediana_ns', 'p95_ns', 'max_ns')


def cargar(ruta):
    return json.loads(ruta.read_text(encoding='utf-8'))


def jsonl(ruta, filas):
    with gzip.open(ruta, 'wt', encoding='utf-8') as salida:
        for fila in filas:
            salida.write(json.dumps(fila, ensure_ascii=False, allow_nan=False, separators=(',', ':')) + '\n')


def filas_caso(caso, resultados, memoria):
    base = resultados['CutLess']['metricas']
    ffd = resultados['FFD']['metricas']
    for nombre, r in resultados.items():
        m = r['metricas']
        valida = m['geometria_valida'] and m['completa']
        comparable = valida and base['completa'] and base['geometria_valida']
        comparable_ffd = valida and ffd['completa'] and ffd['geometria_valida']
        ahorro = base['tableros'] - m['tableros'] if comparable else None
        mejora_ffd = ffd['tableros'] - m['tableros'] if comparable_ffd else None
        adicional = None
        if '+' in nombre:
            semilla = resultados[nombre.split('+')[0]]['metricas']
            if valida and semilla['geometria_valida'] and semilla['completa']:
                adicional = semilla['tableros'] - m['tableros']
        traza = r['trazabilidad'] or {}
        yield dict(campana=caso['campana'], caso=caso['caso'], conjunto=caso['conjunto'],
                   familia=caso['familia'], subgrupo=caso['grupo'], rotacion=caso['rotacion'],
                   repetido_de=caso['repetido_de'], algoritmo=nombre, ganador=r['ganadora'],
                   variantes_evaluadas=len(r['evaluadas']), tableros=m['tableros'],
                   colocadas=m['colocadas'], solicitadas=m['solicitadas'], omitidas=m['omitidas'],
                   omision_esperada=m['colocadas'] == caso['esperado_colocadas'] and not m['completa'],
                   geometria_valida=m['geometria_valida'], completa=m['completa'], errores=m['errores'],
                   cota_nominal=caso['cota_nominal'], alcanza_cota=valida and m['tableros'] == caso['cota_nominal'],
                   area_disponible_cm2=m['area_disponible_cm2'], area_usada_cm2=m['area_usada_cm2'],
                   aprovechamiento_pct=m['aprovechamiento_pct'], ahorro_cutless=ahorro, ahorro_ffd=mejora_ffd,
                   reduccion_cutless_pct=100*ahorro/base['tableros'] if comparable and base['tableros'] else None,
                   adicional_BL=adicional, ahorro_ilustrativo_CLP=ahorro*PRECIO if ahorro is not None else None,
                   mediana_adicional_cutless_ns=(r['tiempos']['total_ns']['mediana_ns'] -
                                                 resultados['CutLess']['tiempos']['total_ns']['mediana_ns']),
                   determinista=r['determinista'], intentos=traza.get('intentos'),
                   aceptados=traza.get('aceptados'), rechazados=traza.get('rechazados'),
                   parada=traza.get('parada'), razones=traza.get('razones'),
                   paradas_tiempo_medidas=r.get('paradas_medidas', []).count('limite_tiempo'),
                   memoria_bytes=memoria.get((caso['campana'], caso['caso'], nombre)),
                   huella_solucion=r['huella_solucion'],
                   **{f'{k[:-3]}_{s}': v[s] for k, v in r['tiempos'].items() for s in MEDIDAS})


def balance(filas):
    validas = [f for f in filas if f['geometria_valida'] and f['completa']]
    comparable = [f for f in validas if f['ahorro_cutless'] is not None]
    comparable_ffd = [f for f in validas if f['ahorro_ffd'] is not None]
    tableros = sum(f['tableros'] for f in validas)
    ahorro = sum(f['ahorro_cutless'] for f in comparable)
    contra_ffd = sum(f['ahorro_ffd'] for f in comparable_ffd)
    base = sum(f['tableros'] + f['ahorro_cutless'] for f in comparable)
    ffd = sum(f['tableros'] + f['ahorro_ffd'] for f in comparable_ffd)
    disponible = sum(f['area_disponible_cm2'] for f in validas)
    tiempos = [f['total_mediana_ns'] for f in filas]
    memoria = [f['memoria_bytes'] for f in filas if f['memoria_bytes'] is not None]
    return dict(casos=len(filas), completas_validas=len(validas),
                invalidas=sum(not f['geometria_valida'] for f in filas),
                omisiones_esperadas=sum(f['omision_esperada'] and f['geometria_valida'] for f in filas),
                comparables_cutless=len(comparable), comparables_ffd=len(comparable_ffd),
                tableros=tableros, ahorro_cutless=ahorro, ahorro_ffd=contra_ffd,
                reduccion_cutless_pct=100*ahorro/base if base else None,
                reduccion_ffd_pct=100*contra_ffd/ffd if ffd else None,
                uso_medio_pct=mean(f['aprovechamiento_pct'] for f in validas) if validas else None,
                uso_ponderado_pct=100*sum(f['area_usada_cm2'] for f in validas)/disponible if disponible else None,
                mejorados=sum(f['ahorro_cutless'] > 0 for f in comparable),
                iguales=sum(f['ahorro_cutless'] == 0 for f in comparable),
                empeorados=sum(f['ahorro_cutless'] < 0 for f in comparable),
                mejorados_ffd=sum(f['ahorro_ffd'] > 0 for f in comparable_ffd),
                iguales_ffd=sum(f['ahorro_ffd'] == 0 for f in comparable_ffd),
                empeorados_ffd=sum(f['ahorro_ffd'] < 0 for f in comparable_ffd),
                cota=sum(f['alcanza_cota'] for f in validas),
                adicional_BL=sum(f['adicional_BL'] or 0 for f in validas),
                casos_adicional_BL=sum((f['adicional_BL'] or 0) > 0 for f in validas),
                casos_no_deterministas=sum(not f['determinista'] for f in filas),
                paradas_tiempo=sum(f['paradas_tiempo_medidas'] for f in filas),
                intentos=sum(f['intentos'] or 0 for f in filas), aceptados=sum(f['aceptados'] or 0 for f in filas),
                rechazados=sum(f['rechazados'] or 0 for f in filas),
                promedio_variantes=mean(f['variantes_evaluadas'] for f in filas),
                costo_ilustrativo_CLP=tableros*PRECIO, ahorro_ilustrativo_CLP=ahorro*PRECIO,
                ms_mediana=median(tiempos)/1e6,
                ms_adicional_mediana=median(f['mediana_adicional_cutless_ns'] for f in filas)/1e6,
                ms_muestral_acumulado=sum(tiempos)/1e6,
                memoria_n=len(memoria), memoria_mediana_bytes=median(memoria) if memoria else None,
                memoria_max_bytes=max(memoria) if memoria else None)


def resumir(filas, tiempos):
    grupos = defaultdict(list)
    for fila in filas:
        campos = fila['campana'], fila['algoritmo']
        grupos[(*campos, 'total', 'todos')].append(fila)
        grupos[(*campos, 'piezas', fila['solicitadas'])].append(fila)
        grupos[(*campos, 'familia', fila['familia'])].append(fila)
        grupos[(*campos, 'rotacion', str(fila['rotacion']).lower())].append(fila)
    salida = []
    for (campana, alg, corte, valor), subset in grupos.items():
        datos = dict(campana=campana, algoritmo=alg, corte=corte, valor=valor, **balance(subset))
        for campo in ('total_ns', 'motor_ns', 'busqueda_ns', 'validacion_ns', 'multiestrategia_ns', 'seleccion_ns'):
            ns = [r[campo] for f in subset for r in tiempos[f['campana'], f['caso'], alg]]
            datos.update({f'{campo[:-3]}_pooled_{k}': v for k, v in resumen(ns).items()})
        salida.append(datos)
    return salida


def graficos(salida, resumen_filas, destacados):
    destino = salida / 'graficos'
    destino.mkdir(exist_ok=True)
    colores = dict(zip(destacados, plt.get_cmap('tab10').colors))
    plt.rcParams.update({'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.titleweight': 'bold', 'axes.labelcolor': '#303E45'})
    totales = {r['algoritmo']: r for r in resumen_filas
               if r['campana'] == 'independiente' and r['corte'] == 'total'}
    for campo, titulo, eje, nombre in (
        ('tableros', 'Consumo de tableros', 'Tableros acumulados', 'tableros'),
        ('uso_ponderado_pct', 'Aprovechamiento ponderado', 'Área utilizada (%)', 'aprovechamiento'),
    ):
        fig, ax = plt.subplots(figsize=(9, 5), layout='constrained')
        valores = [totales[a][campo] for a in destacados]
        barras = ax.barh([a.replace('_', ' ').replace('+', ' + ') for a in destacados], valores,
                         color=[colores[a] for a in destacados])
        ax.bar_label(barras, labels=[num(x, 0 if campo == 'tableros' else 2) for x in valores], padding=5)
        ax.set(title=titulo + ' · evaluación independiente', xlabel=eje, xlim=(0, max(valores)*1.13))
        ax.invert_yaxis()
        fig.savefig(destino / f'{nombre}.png', dpi=180)
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 5), layout='constrained')
    for a in destacados:
        puntos = [r for r in resumen_filas if r['algoritmo'] == a and r['corte'] == 'piezas'
                  and r['campana'] in ('independiente', 'escala')]
        puntos.sort(key=lambda r: r['valor'])
        ax.plot([r['valor'] for r in puntos], [r['total_pooled_p95_ns']/1e6 for r in puntos],
                'o-', label=a.replace('_', ' ').replace('+', ' + '), color=colores[a])
    ax.axvspan(700, 2200, color='#BDC7D0', alpha=.2)
    ax.set(xscale='log', yscale='log', xlabel='Piezas por configuración', ylabel='Percentil 95 total (ms)',
           title='Rendimiento y escalabilidad del motor aislado')
    ax.set_xticks([10, 50, 100, 300, 500, 1000, 2000], [10, 50, 100, 300, 500, 1000, 2000])
    ax.legend(ncols=3, frameon=False)
    ax.grid(axis='y', alpha=.2)
    fig.savefig(destino / 'rendimiento_escalabilidad.png', dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 5), layout='constrained')
    for a in destacados:
        r = totales[a]
        ax.scatter(r['ms_muestral_acumulado']/1000, r['ahorro_cutless'], s=75, color=colores[a],
                   label=a.replace('_', ' ').replace('+', ' + '))
    ax.axhline(0, color='#6D7D86', linewidth=.8)
    ax.set(xlabel='Suma de medianas por caso (s)', ylabel='Tableros ahorrados frente a CutLess',
           title='Equilibrio entre tiempo y ahorro · evaluación independiente')
    ax.legend(ncols=3, frameon=False)
    ax.grid(axis='y', alpha=.2)
    fig.savefig(destino / 'tiempo_ahorro.png', dpi=180)
    plt.close(fig)


def pares_demostrativos(salida, entradas, por_caso, filas, config):
    destino = salida / 'planos'
    destino.mkdir(exist_ok=True)
    combinada = config['combinada']
    elecciones = [
        ('CutLess', 'M3', 'multiestrategia'),
        ('CutLess', f'CutLess+{combinada}', 'busqueda_local'),
        ('M7', f'M7+{combinada}', 'incremento_combinado'),
    ]
    indice = {(f['campana'], f['caso'], f['algoritmo']): f for f in filas}
    demostraciones = []
    for antes, despues, etiqueta in elecciones:
        candidatas = []
        for f in filas:
            if (f['campana'] != 'independiente' or f['algoritmo'] != despues
                    or not f['geometria_valida'] or not f['completa']):
                continue
            inicial = indice[f['campana'], f['caso'], antes]
            ahorro = inicial['tableros'] - f['tableros']
            if ahorro > 0 and inicial['tableros'] <= 7:
                candidatas.append((ahorro, f, inicial))
        candidatas.sort(key=lambda t: (-t[0], t[1]['solicitadas'], t[1]['caso']))
        for ahorro, f, original in candidatas:
            c = entradas[f['campana'], f['caso']]
            registrados = por_caso[f['campana'], f['caso']]['resultados']
            if antes == 'CutLess':
                s0 = ejecutar_motor(c, 'CutLess')
            else:
                s0 = multiestrategia(c, M7, False)[0]
            if '+' in despues:
                tecnica = despues.split('+')[1]
                s1, traza = buscar(c, s0, tecnica, Presupuesto(**config['presupuestos'][tecnica]), trazar=True)
            else:
                s1 = multiestrategia(c, M3, False)[0]
                traza = None
            if any(huella(firma_solucion(s)) != registrados[n]['huella_solucion']
                   for n, s in ((antes, s0), (despues, s1))):
                continue
            from validador_geometrico import validar
            par = dict(configuracion=c, resultados={}, traza_nueva=traza)
            for n, s in ((antes, s0), (despues, s1)):
                metrica, tableros, posiciones, omitidas = validar(c, *s.resultado)
                par['resultados'][n] = dict(metricas=metrica, tableros=tableros,
                                            posiciones=posiciones, omitidas=omitidas)
            planos(destino, par, escala=s0.cantidad)
            stem = f'{etiqueta}_{c["caso"]}'
            for extension in ('.png', '.svg'):
                (destino / (c['caso'] + extension)).replace(destino / (stem + extension))
            json_escribir(destino / f'{stem}.json', par)
            if traza and not any(d['animacion'] for d in demostraciones):
                # Dos estados validados a igual escala, con pausa para comparar los planos.
                with Image.open(destino / f'{stem}.png') as plano:
                    de = plano.convert('RGB')
                w, h = de.size
                lienzos = []
                estados = ((0, h//2, f'Antes · {antes} · {s0.cantidad} tableros'),
                           (h//2, h, f'Después · {despues} · {s1.cantidad} tableros'))
                for desde, hasta, titulo in estados:
                    imagen = de.crop((0, desde, w, hasta))
                    imagen.thumbnail((900, 500))
                    fondo = Image.new('RGB', (900, 550), 'white')
                    fondo.paste(imagen, ((900-imagen.width)//2, 45+(500-imagen.height)//2))
                    dibujo = ImageDraw.Draw(fondo)
                    dibujo.rectangle((0, 0, 900, 45), fill='#303E45')
                    dibujo.text((450, 22), titulo, font=ImageFont.load_default(size=21),
                                anchor='mm', fill='white')
                    lienzos.append(fondo)
                lienzos[0].save(destino / f'{stem}.gif', save_all=True, append_images=lienzos[1:],
                                duration=[1800, 1800], loop=0)
                gif = f'planos/{stem}.gif'
            else:
                gif = None
            demostraciones.append(dict(caso=c['caso'], antes=antes, despues=despues,
                                       tableros_antes=original['tableros'], tableros_despues=f['tableros'],
                                       ahorro=ahorro, plano=f'planos/{stem}.png', animacion=gif))
            break
    return demostraciones


def exportar(salida, sesion):
    catalogo = cargar(salida / 'catalogo.json')
    config = cargar(salida / 'calibracion.json')
    memoria = cargar(salida / 'memoria.json')
    entradas = {(c['campana'], c['caso']): c for c in catalogo if c['campana'] != 'calibracion'}
    por_caso = {k: cargar(sesion / f'{k[0]}_{k[1]}.json') for k in entradas}
    tiempos = {(g, c, n): r['mediciones']
               for (g, c), par in por_caso.items() for n, r in par['resultados'].items()}
    memoria_individual = {(f['campana'], f['caso'], f['algoritmo']): f['bytes_pico'] for f in memoria}
    filas = [f for k, c in entradas.items() for f in filas_caso(c, por_caso[k]['resultados'], memoria_individual)]
    resumen_filas = resumir(filas, tiempos)
    origen = cargar(sesion / 'entorno.json')
    if origen['firma']['repeticiones'] != REPETICIONES or 'fin' not in origen:
        raise ValueError('No está completa la sesión de medición')
    json_escribir(salida / 'entorno.json', origen)
    csv_guardar(salida / 'resultados_individuales.csv', filas)
    json_escribir(salida / 'resultados_individuales.json', filas)
    csv_guardar(salida / 'indicadores.csv', resumen_filas)
    json_escribir(salida / 'indicadores.json', resumen_filas)
    jsonl(salida / 'mediciones_y_trazas.jsonl.gz', por_caso.values())
    configuraciones = [{k: v for k, v in c.items() if k != 'piezas'} for c in catalogo]
    inventario = [dict(campana=c['campana'], caso=c['caso'], **p) for c in catalogo for p in c['piezas']]
    csv_guardar(salida / 'catalogo_configuraciones.csv', configuraciones)
    csv_guardar(salida / 'catalogo_piezas.csv', inventario)
    libro = Workbook()
    libro.remove(libro.active)
    hoja(libro, 'Resumen', [f for f in resumen_filas if f['corte'] == 'total'])
    hoja(libro, 'Por volumen familia y giro', [f for f in resumen_filas if f['corte'] != 'total'])
    hoja(libro, 'Casos por algoritmo', filas)
    hoja(libro, 'Configuraciones', configuraciones)
    hoja(libro, 'Piezas solicitadas', inventario)
    hoja(libro, 'Memoria', memoria)
    hoja(libro, 'Calibración', [dict(f, **{f'limite_{k}': v for k, v in f['presupuesto'].items()})
                               for f in config['resumen']])
    hoja(libro, 'Mediciones', [dict(campana=g, caso=c, algoritmo=n, repeticion=i, **v)
                               for (g, c, n), serie in tiempos.items() for i, v in enumerate(serie, 1)])
    hoja(libro, 'Información', [dict(campo=k, valor=v) for k, v in origen['firma'].items()] +
          [dict(campo='Precio ilustrativo en CLP', valor=PRECIO)])
    libro.save(salida / 'datos_opt01.xlsx')
    elegida = config['combinada']
    destacados = ['FFD', 'CutLess', 'M3_anticipada', 'M7_anticipada',
                  f'CutLess+{elegida}', f'M3+{elegida}', f'M7+{elegida}']
    graficos(salida, resumen_filas, destacados)
    demostraciones = pares_demostrativos(salida, entradas, por_caso, filas, config)
    json_escribir(salida / 'demostraciones.json', demostraciones)
    print(f'{len(entradas)} configuraciones, {len(filas)} resultados, {len(demostraciones)} planos', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sesion', type=Path, required=True)
    parser.add_argument('--salida', type=Path, required=True)
    args = parser.parse_args()
    exportar(args.salida, args.sesion)
