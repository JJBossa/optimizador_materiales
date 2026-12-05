"""Ejecuta pares, conserva resultados por caso y reanuda sin volver a medirlos."""
import argparse
from datetime import datetime
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import signal
import statistics as stats
import subprocess
import sys
from time import perf_counter_ns
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / 'cut'))

from cutless.packing import optimizar_corte
from ffd_2d import PACKING_SHA, ffd_2d
from generador_casos import FAMILIAS, SEMILLA_BASE, casos
from validador_geometrico import validar

MOTORES = {'FFD': ffd_2d, 'CutLess': optimizar_corte}
SANTIAGO = ZoneInfo('America/Santiago')


def json_escribir(ruta, datos):
    temporal = ruta.with_suffix('.tmp')
    temporal.write_text(json.dumps(datos, ensure_ascii=False, allow_nan=False,
                                  separators=(',', ':')) + '\n', encoding='utf-8')
    temporal.replace(ruta)


def resumen_tiempos(muestras):
    if not muestras:
        return dict.fromkeys(('min_ns', 'max_ns', 'media_ns', 'mediana_ns', 'desv_ns', 'p95_ns'))
    p95 = stats.quantiles(muestras, n=100, method='inclusive')[94] if len(muestras) > 1 else muestras[0]
    return dict(min_ns=min(muestras), max_ns=max(muestras), media_ns=stats.mean(muestras),
                mediana_ns=stats.median(muestras), desv_ns=stats.stdev(muestras) if len(muestras) > 1 else 0,
                p95_ns=p95)


def medir(caso, motor):
    piezas = [(p['ancho_cm'], p['alto_cm'], p['cantidad']) for p in caso['piezas']]
    nombres = [p['nombre'] for p in caso['piezas']]
    signal.setitimer(signal.ITIMER_REAL, 60)
    inicio = perf_counter_ns()
    try:
        resultado = motor(piezas, caso['ancho_cm'], caso['alto_cm'],
                          caso['rotacion'], caso['sierra_cm'], nombres)
        return resultado, perf_counter_ns()-inicio, None
    except Exception as exc:
        return None, None, f'{type(exc).__name__}: {exc}'
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def ejecutar(caso, indice, repeticiones):
    registro = {alg: [] for alg in MOTORES}
    referencia = {}
    determinista = dict.fromkeys(MOTORES, True)
    for vuelta in range(repeticiones+1):
        orden = list(MOTORES)
        if (indice+vuelta) % 2:
            orden.reverse()
        for turno, alg in enumerate(orden, 1):
            resultado, ns, error = medir(caso, MOTORES[alg])
            registro[alg].append(dict(repeticion=vuelta, turno=turno, calentamiento=vuelta == 0,
                                      tiempo_ns=ns, error=error))
            if resultado is not None:
                firma = ([t['posiciones'] for t in resultado[0]], resultado[1], resultado[2])
                if alg not in referencia:
                    referencia[alg] = (firma, resultado)
                elif firma != referencia[alg][0]:
                    determinista[alg] = False

    resultados = {}
    for alg, series in registro.items():
        fallos = [f"Vuelta {m['repeticion']}: {m['error']}" for m in series if m['error']]
        tiempos = [m['tiempo_ns'] for m in series if not m['calentamiento'] and m['tiempo_ns'] is not None]
        datos = dict(mediciones=series, determinista=determinista[alg], fallos=fallos,
                     tiempos=resumen_tiempos(tiempos), tableros=[], posiciones=[], piezas_omitidas=[])
        if alg not in referencia:
            datos.update(estado='error', esperado_cumplido=False, metricas=None)
        else:
            metricas, tableros, posiciones, omitidas = validar(caso, *referencia[alg][1])
            esperado = (metricas['colocadas'] == caso['esperado_colocadas']
                        and caso['esperado_tableros'] in (None, metricas['tableros']))
            estado = 'valido' if metricas['completa'] else 'incompleto'
            if not metricas['geometria_valida']:
                estado = 'invalido'
            if fallos or not determinista[alg]:
                estado = 'error'
            datos.update(metricas=metricas, tableros=tableros, posiciones=posiciones,
                         piezas_omitidas=omitidas, estado=estado, esperado_cumplido=esperado)
        resultados[alg] = datos
    return dict(configuracion=caso, resultados=resultados)


def git(*args):
    return subprocess.check_output(['git', *args], cwd=RAIZ, text=True).strip()


def huellas():
    return {str(p.relative_to(RAIZ)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(__file__).parent.glob('*.py'))
            if p.name in {'ejecutar_validacion.py', 'generador_casos.py', 'ffd_2d.py',
                          'validador_geometrico.py'}}


def reloj():
    return datetime.now(SANTIAGO).isoformat()


def timeout(*_):
    raise TimeoutError('Límite por ejecución de 60 s')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sesion', type=Path, required=True, help='Carpeta de puntos de control')
    parser.add_argument('--repeticiones', type=int, default=7)
    args = parser.parse_args()
    if args.repeticiones < 7:
        parser.error('Se requieren al menos siete repeticiones medidas')
    signal.signal(signal.SIGALRM, timeout)
    directorio = args.sesion
    directorio.mkdir(parents=True, exist_ok=True)
    procesador = next(l.split(':', 1)[1].strip()
                      for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name'))
    firma = dict(packing_sha256=PACKING_SHA, scripts_sha256=huellas(), repeticiones=args.repeticiones,
                 semilla_base=SEMILLA_BASE, rangos_cm=FAMILIAS, python=platform.python_version(),
                 so=platform.platform(), procesador=procesador, cpu_disponibles=len(os.sched_getaffinity(0)),
                 ram_visible_kib=int(Path('/proc/meminfo').read_text().splitlines()[0].split()[1]),
                 dependencias={p: importlib.metadata.version(p)
                               for p in ('matplotlib', 'openpyxl', 'reportlab')})
    entorno = directorio/'entorno.json'
    if entorno.exists():
        meta = json.loads(entorno.read_text())
        if meta['firma'] != json.loads(json.dumps(firma)):
            parser.error('La sesión pertenece a otro entorno o versión de la campaña')
    else:
        meta = dict(firma=firma, inicio=reloj(), zona='America/Santiago',
                    commit_checkout=git('rev-parse', 'HEAD'),
                    commit_motor=git('log', '-1', '--format=%H', '--', 'cut/cutless/packing.py'),
                    rama=git('branch', '--show-current'), arbol=git('status', '--short'),
                    comando=[sys.executable, *sys.argv], sesiones=[])
    meta['sesiones'].append(dict(inicio=reloj()))
    json_escribir(entorno, meta)
    for indice, caso in enumerate(casos()):
        ruta = directorio / (caso['caso']+'.json')
        if ruta.exists():
            continue
        inicio = perf_counter_ns()
        par = ejecutar(caso, indice, 20 if caso['grupo'] == 'historico' else
                       args.repeticiones if caso['grupo'] == 'principal' else 1)
        par['duracion_ns'] = perf_counter_ns()-inicio
        json_escribir(ruta, par)
        if indice % 20 == 0:
            print(f'{indice+1}: {caso["caso"]}', flush=True)
    meta['sesiones'][-1]['fin'] = reloj()
    json_escribir(entorno, meta)


if __name__ == '__main__':
    main()
