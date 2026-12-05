"""Exporta tablas, libro, informes y gráficos desde una sesión completa."""
import argparse
import csv
import hashlib
import json
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from generador_casos import casos
from graficos import planos, series
from metricas import ALGORITMOS, PRECIOS, agrupar, comparar, economia
from informes import generar_informes


def celda(valor):
    return json.dumps(valor, ensure_ascii=False) if isinstance(valor, (dict, list)) else valor


def columnas(filas):
    return list(dict.fromkeys(k for fila in filas for k in fila))


def csv_guardar(ruta, filas):
    with ruta.open('w', newline='', encoding='utf-8-sig') as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=columnas(filas), lineterminator='\n')
        escritor.writeheader()
        escritor.writerows({k: celda(v) for k, v in f.items()} for f in filas)


def cargar(sesion):
    lista = []
    for caso in casos():
        ruta = sesion / (caso['caso']+'.json')
        if not ruta.exists():
            raise ValueError(f'Sesión incompleta, falta {ruta.name}')
        par = json.loads(ruta.read_text())
        if par['configuracion'] != caso:
            raise ValueError(f'Configuración distinta para {ruta.name}')
        lista.append(par)
    return lista, json.loads((sesion/'entorno.json').read_text())


def tablas(pares, precios):
    filas = {nombre: [] for nombre in (
        'catalogo_conjuntos', 'conjuntos_piezas', 'casos_configuracion', 'resultados_por_algoritmo',
        'comparacion_por_caso', 'resultados_por_tablero', 'posicionamiento_piezas',
        'mediciones_tiempo', 'validacion_geometrica')}
    conjuntos = set()
    for par in pares:
        c = par['configuracion']
        comun = dict(caso=c['caso'], conjunto=c['conjunto'], grupo=c['grupo'])
        filas['casos_configuracion'].append({k: v for k, v in c.items() if k != 'piezas'})
        if c['conjunto'] not in conjuntos:
            conjuntos.add(c['conjunto'])
            filas['catalogo_conjuntos'].append({k: v for k, v in c.items()
                                                if k not in ('piezas', 'caso', 'rotacion',
                                                             'esperado_colocadas', 'esperado_tableros')})
            for p in c['piezas']:
                area = p['ancho_cm']*p['alto_cm']
                filas['conjuntos_piezas'].append(dict(conjunto=c['conjunto'], grupo=c['grupo'], **p,
                                                      area_individual_cm2=area,
                                                      area_total_cm2=area*p['cantidad']))
        filas['comparacion_por_caso'].append(comparar(par))
        for alg, r in par['resultados'].items():
            claves = dict(comun, algoritmo=alg)
            m = r['metricas'] or {}
            filas['resultados_por_algoritmo'].append(dict(claves, estado=r['estado'],
                                                           esperado_cumplido=r['esperado_cumplido'],
                                                           determinista=r['determinista'], **m,
                                                           **r['tiempos'], fallos=r['fallos']))
            filas['validacion_geometrica'].append(dict(claves, estado=r['estado'],
                geometria_valida=m.get('geometria_valida'), completa=m.get('completa'),
                determinista=r['determinista'], esperado_cumplido=r['esperado_cumplido'],
                errores=m.get('errores'), fallos=r['fallos'], omitidas=r['piezas_omitidas']))
            for tabla, registro in (('resultados_por_tablero', 'tableros'),
                                    ('posicionamiento_piezas', 'posiciones'),
                                    ('mediciones_tiempo', 'mediciones')):
                filas[tabla].extend(dict(claves, **dato) for dato in r[registro])
    comparaciones = filas['comparacion_por_caso']
    filas['resumen_por_escenario'] = list(agrupar(comparaciones))
    filas['analisis_economico'] = list(economia(comparaciones, precios))
    return filas


def elegir(filas):
    principales = [p for p in filas if p['grupo'] == 'principal' and p['ganador'] != 'excluido']
    seleccion = {}

    def agregar(motivo, opciones):
        if opciones:
            fila = min(opciones, key=lambda p: (p['solicitadas'], p['tableros_FFD'], p['caso']))
            seleccion.setdefault(fila['caso'], []).append(motivo)

    for resultado in ('CutLess', 'empate', 'FFD'):
        agregar('Resultado '+resultado, [p for p in principales if p['ganador'] == resultado])
    agregar('RNF-03 con rotación', [p for p in filas if p['caso'] == 'RNF03-R1'])
    agregar('Volumen de 500 piezas', [p for p in principales if p['solicitadas'] == 500])
    for familia in sorted({p['familia'] for p in principales}):
        agregar('Familia '+familia, [p for p in principales if p['familia'] == familia])
    return seleccion


def hoja(libro, nombre, filas):
    h = libro.create_sheet(nombre)
    campos = columnas(filas)
    h.append(campos)
    for columna, campo in enumerate(campos, 1):
        c = h.cell(1, columna)
        c.font = Font(color='FFFFFF', bold=True)
        c.fill = PatternFill('solid', fgColor='49351D')
        h.column_dimensions[get_column_letter(columna)].width = min(40, max(15, len(campo)+3))
    for indice, fila in enumerate(filas, 2):
        h.append([celda(fila.get(k)) for k in campos])
        for columna, campo in enumerate(campos, 1):
            c = h.cell(indice, columna)
            if campo.endswith('_CLP'):
                c.number_format = '#,##0'
            elif campo.endswith('_pct'):
                c.number_format = '0.00'
            elif isinstance(c.value, float):
                c.number_format = '0.000000'
    h.auto_filter.ref = h.dimensions
    h.freeze_panes = 'A2'
    return h


def libro_excel(ruta, f, seleccion, meta, precios):
    libro = Workbook()
    libro.remove(libro.active)
    resumen = hoja(libro, 'Resumen general', f['resumen_por_escenario'])
    config = [dict(parametro=f'Precio {i} (CLP)', valor=p) for i, p in enumerate(precios, 1)]
    config.extend(dict(parametro=k, valor=v) for k, v in meta['firma'].items())
    hoja(libro, 'Configuración experimental', config)
    hoja(libro, 'Catálogo de conjuntos', f['catalogo_conjuntos'])
    hoja(libro, 'Detalle de piezas', f['conjuntos_piezas'])
    for alg in ALGORITMOS:
        hoja(libro, 'Resultados '+alg, [r for r in f['resultados_por_algoritmo'] if r['algoritmo'] == alg])
    hoja(libro, 'Comparación por caso', f['comparacion_por_caso'])
    hoja(libro, 'Resultados por tablero', f['resultados_por_tablero'])
    hoja(libro, 'Mediciones de rendimiento', f['mediciones_tiempo'])
    econ = hoja(libro, 'Análisis económico', f['analisis_economico'])
    for i, r in enumerate(f['analisis_economico'], 2):
        econ[f'D{i}'] = f"='Configuración experimental'!B{1+r['escenario_precio']}"
        econ[f'G{i}'] = f'=D{i}*E{i}'
        econ[f'H{i}'] = f'=D{i}*F{i}'
        econ[f'I{i}'] = f'=G{i}-H{i}'
        econ[f'J{i}'] = f'=IF(G{i}=0,"",100*I{i}/G{i})'
    ffd_col = get_column_letter(columnas(f['resumen_por_escenario']).index('tableros_FFD')+1)
    cut_col = get_column_letter(columnas(f['resumen_por_escenario']).index('tableros_CutLess')+1)
    resumen.append(['Escenario económico global', 'Precio CLP', 'FFD CLP', 'CutLess CLP',
                    'Ahorro CLP'])
    for i in range(2, 5):
        fila = resumen.max_row + 1
        resumen.append([f'Precio {i-1}', f"='Configuración experimental'!B{i}",
                        f'=B{fila}*{ffd_col}2', f'=B{fila}*{cut_col}2', f'=C{fila}-D{fila}'])
        for c in resumen[fila][1:]:
            c.number_format = '#,##0'
    hoja(libro, 'Validación geométrica', f['validacion_geometrica'])
    for grupo, nombre in [('historico', 'Caso RNF-03'), ('extremo', 'Casos extremos')]:
        hoja(libro, nombre, [r for r in f['comparacion_por_caso'] if r['grupo'] == grupo])
    hoja(libro, 'Reproducción manual', [dict(caso=c, criterio='; '.join(m)) for c, m in seleccion.items()])
    hoja(libro, 'Metodología y diccionario', [
        dict(campo='conjunto · caso · algoritmo', significado='Llaves de relación. Rotación R0/R1 en los casos emparejados.'),
        dict(campo='orden · posición', significado='Fila de entrada y ordinal de pieza dentro del tablero, respectivamente.'),
        dict(campo='cm · cm² · ns · pct · CLP', significado='Centímetros, centímetros cuadrados, nanosegundos, 0–100 y pesos chilenos.'),
        dict(campo='ahorro_pct', significado='100 × (FFD − CutLess) / FFD. Puede ser negativo.'),
        dict(campo='calentamiento', significado='Vuelta 0 fuera del resumen estadístico.'),
        dict(campo='límite por área', significado='Techo del cociente área pedida / área del tablero.'),
        dict(campo='precios', significado='Editar B2:B4 de Configuración experimental para recalcular costos.'),
        dict(campo='posiciones', significado='Detalle completo en resultados/posicionamiento_piezas.csv y JSON.'),
    ])
    libro.save(ruta)


def sha(ruta):
    with ruta.open('rb') as archivo:
        return hashlib.file_digest(archivo, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sesion', type=Path, required=True)
    parser.add_argument('--salida', type=Path, required=True)
    parser.add_argument('--precios', nargs=3, type=int, default=PRECIOS)
    args = parser.parse_args()
    if min(args.precios) <= 0:
        parser.error('Los precios deben ser positivos')
    pares, meta = cargar(args.sesion)
    salida = args.salida
    for carpeta in (salida/'resultados', salida/'evidencias', salida/'graficos'):
        carpeta.mkdir(parents=True, exist_ok=True)
    f = tablas(pares, args.precios)
    seleccion = elegir(f['comparacion_por_caso'])
    for nombre, filas in f.items():
        csv_guardar(salida/'resultados'/f'{nombre}.csv', filas)
    meta['duracion_casos_s'] = sum(p['duracion_ns'] for p in pares)/1e9
    meta['duracion_sesiones_s'] = sum((datetime.fromisoformat(s['fin']) -
        datetime.fromisoformat(s['inicio'])).total_seconds() for s in meta['sesiones'] if 'fin' in s)
    for nombre, datos in [('resultados_completos', pares), ('entorno_ejecucion', meta)]:
        (salida/'resultados'/f'{nombre}.json').write_text(
            json.dumps(datos, ensure_ascii=False, allow_nan=False, separators=(',', ':'))+'\n', encoding='utf-8')
    libro_excel(salida/'DATOS_EXPERIMENTALES.xlsx', f, seleccion, meta, args.precios)
    series(salida/'graficos', f['resumen_por_escenario'], args.precios)
    por_caso = {p['configuracion']['caso']: p for p in pares}
    for c in seleccion:
        planos(salida/'evidencias', por_caso[c])
    generar_informes(salida, pares, f, seleccion, meta, args.precios)
    manifiesto = salida/'resultados'/'manifiesto_integridad.json'
    raiz = Path(__file__).resolve().parents[2]
    rutas = sorted(p for p in salida.rglob('*') if p.is_file() and p != manifiesto)
    scripts = sorted(p for p in Path(__file__).parent.rglob('*')
                     if p.is_file() and p.suffix in ('.py', '.md'))
    local = {str(p.relative_to(salida)): sha(p) for p in rutas}
    externo = {str(p.relative_to(raiz)): sha(p) for p in scripts}
    manifiesto.write_text(json.dumps(dict(sha256=local, scripts_sha256=externo),
                                     indent=2, ensure_ascii=False)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
