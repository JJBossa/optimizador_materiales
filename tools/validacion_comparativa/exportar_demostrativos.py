"""Exporta la etapa 2 a un directorio independiente."""
import argparse
import json
from pathlib import Path
import shutil

from ejecutar_demostrativos import RAIZ, sha
from exportar import csv_guardar, hoja, tablas, Workbook
from graficos_demostrativos import graficos
from graficos import planos
from informes_demostrativos import documentos

PRECIO = 25000


def filas_traza(trazas):
    return [dict(caso=caso, algoritmo=alg, paso=p['paso'], pieza=p['id'],
                 area_cm2=p['pieza']['area'], tablero=p['tablero'], apertura=p['apertura'],
                 motivo=p['motivo'], x_cm=p['posicion'][0], y_cm=p['posicion'][1],
                 ancho_cm=p['posicion'][2], alto_cm=p['posicion'][3], rotada=p['posicion'][4],
                 evaluaciones=len(p['consultas']),
                 compatibilidades=sum(len(c['compatibles']) for c in p['consultas']),
                 no_evaluadas=len(p['contrafactuales_no_evaluados']),
                 orientaciones=p['orientaciones'], antes=p['antes'], despues=p['despues'],
                 candidatos=p['consultas'], contrafactuales=p['contrafactuales_no_evaluados'])
            for caso, motores in trazas.items() for alg, pasos in motores.items() for p in pasos]


def excel(salida, f, traza, sierra, dimensiones, guia):
    libro = Workbook()
    libro.remove(libro.active)
    equivalencias = [
        ('Resumen', [dict(indicador='Precio editable por tablero (CLP)', valor=PRECIO),
                     dict(indicador='Pares ejecutados', valor=len(f['comparacion_por_caso']))]),
        ('Configuración de casos', f['configuracion_casos']),
        ('Medidas y cantidades', f['conjuntos_piezas']),
        ('Resultados FFD', [r for r in f['resultados_por_algoritmo'] if r['algoritmo'] == 'FFD']),
        ('Resultados CutLess', [r for r in f['resultados_por_algoritmo'] if r['algoritmo'] == 'CutLess']),
        ('Comparaciones', f['comparacion_por_caso']),
        ('Distribución por tablero', f['resultados_por_tablero']),
        ('Coordenadas de las piezas', f['posicionamiento_piezas']),
        ('Trazabilidad de decisiones', traza),
        ('Sensibilidad a la sierra', sierra),
        ('Sensibilidad dimensional', dimensiones),
        ('Rendimiento', f['mediciones_rendimiento']),
        ('Validación geométrica', f['validacion_geometrica']),
        ('Impacto económico', f['analisis_economico']),
        ('Reproducción manual', guia),
    ]
    for nombre, filas in equivalencias:
        h = hoja(libro, nombre, filas)
        if nombre == 'Impacto económico':
            for i in range(2, len(filas)+2):
                h[f'D{i}'] = '=Resumen!$B$2'
                h[f'G{i}'] = f'=D{i}*E{i}'
                h[f'H{i}'] = f'=D{i}*F{i}'
                h[f'I{i}'] = f'=G{i}-H{i}'
    libro.save(salida/'CASOS_DEMOSTRATIVOS.xlsx')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sesion', required=True, type=Path)
    parser.add_argument('--salida', required=True, type=Path)
    args = parser.parse_args()
    salida = args.salida
    for d in ('resultados', 'graficos', 'evidencias', 'trazabilidad'):
        (salida/d).mkdir(parents=True, exist_ok=True)
    for nombre in ('resultados_completos', 'entorno_ejecucion', 'trazabilidad_decisiones'):
        shutil.copyfile(args.sesion/(nombre+'.json'), salida/'resultados'/(nombre+'.json'))
    pares, entorno, trazas = [json.loads((args.sesion/(nombre+'.json')).read_text()) for nombre in
                              ('resultados_completos', 'entorno_ejecucion', 'trazabilidad_decisiones')]
    f = tablas(pares, [PRECIO])
    comp = f['comparacion_por_caso']
    for comparacion, p in zip(comp, pares):
        for alg, resultado in p['resultados'].items():
            metricas = resultado['metricas'] or {}
            for campo in ('colocadas', 'geometria_valida', 'completa'):
                comparacion[f'{campo}_{alg}'] = metricas.get(campo)
        a = comparacion['aprovechamiento_pct_CutLess']
        b = comparacion['aprovechamiento_pct_FFD']
        comparacion['diferencia_aprovechamiento_pp'] = a-b if a is not None and b is not None else None
    sierra = [r for r in comp if r['grupo'] == 'sierra']
    dimensiones = [r for r in comp if r['grupo'] == 'dimensional']
    traza = filas_traza(trazas)
    csv_guardar(salida/'trazabilidad'/'pasos_colocacion.csv', traza)
    f['sensibilidad_sierra'], f['sensibilidad_dimensional'] = sierra, dimensiones
    f['configuracion_casos'] = f.pop('casos_configuracion')
    f['mediciones_rendimiento'] = f.pop('mediciones_tiempo')
    del f['resumen_por_escenario']
    # La guía desarrolla los dos CD-01 y los tres contrastes, además del empate local.
    seleccion = [p for p in pares if p['configuracion']['caso'] in trazas
                 or p['configuracion']['grupo'] == 'contraste'
                 or (p['configuracion']['grupo'] == 'dimensional'
                     and next(r for r in dimensiones if r['caso'] == p['configuracion']['caso'])['ganador'] == 'empate')]
    for nombre, filas in f.items():
        csv_guardar(salida/'resultados'/(nombre+'.csv'), filas)
    guia = [dict(caso=p['configuracion']['caso'], conjunto=p['configuracion']['conjunto'],
                 sugerencia=f"Comparativa FFD 9 piezas · {p['configuracion']['caso']}"
                 if p['configuracion']['caso'] in trazas else p['configuracion']['caso'])
            for p in seleccion]
    excel(salida, f, traza, sierra, dimensiones, guia)
    graficos(salida, trazas, comp)
    for p in seleccion:
        if p['configuracion']['grupo'] == 'dimensional':
            planos(salida/'evidencias', p, escala=3)
    documentos(salida, pares, entorno, trazas, comp, seleccion, traza)
    manifiesto = salida/'resultados'/'manifiesto_integridad.json'
    scripts = sorted(Path(__file__).parent.rglob('*demostrativ*.py'))
    manifiesto.write_text(json.dumps(dict(
        sha256={str(p.relative_to(salida)): sha(p) for p in sorted(salida.rglob('*'))
                if p.is_file() and p != manifiesto},
        scripts_sha256={str(p.relative_to(RAIZ)): sha(p) for p in scripts}),
        indent=2, ensure_ascii=False)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
