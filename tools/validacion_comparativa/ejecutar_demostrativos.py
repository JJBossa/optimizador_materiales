"""Ejecuta CD-01, sus sensibilidades y tres contrastes históricos."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import platform
import signal
import sys
from time import perf_counter_ns

from ejecutar_validacion import (MOTORES, PACKING_SHA, RAIZ, git, json_escribir,
                                  medir, reloj, resumen_tiempos, timeout)
from generador_casos import conjunto
from traza_demostrativa import trazar
from validador_geometrico import validar

BASE = 'cbf60cce16ef06d10d41f0fcec81e1f3540e5f1f'
MOTOR = '03f1a76ea01d1ea2fe3a046991ec1f857883fb51'
ANTERIOR = RAIZ/'docs/validacion_comparativa/resultados'
PIEZAS = [(80, 65, 3), (85, 45, 2), (30, 140, 1), (60, 185, 1), (45, 45, 2)]
CONTRASTES = ('RNF03-R1', 'P050-45-R0', 'P300-53-R1')


def casos_demostrativos():
    for sierra in (0, 1, 2, 3, 4, 5, 10):
        for rotacion in (False, True):
            ident = f'CD-01-R{int(rotacion)}' if sierra == 3 else f'CD-01-S{sierra}-R{int(rotacion)}'
            yield dict(conjunto('CD-01', 'sierra', 'base', PIEZAS, sierra=sierra),
                       caso=ident, rotacion=rotacion, esperado_colocadas=9, esperado_tableros=None)
    base = conjunto('CD-01', 'dimensional', 'variacion', PIEZAS)
    for p in base['piezas']:
        for eje in ('ancho', 'alto'):
            for cambio in (-2, -1, 1, 2):
                c = deepcopy(base)
                c['piezas'][p['orden']-1][eje+'_cm'] += cambio
                ident = f"CD-{p['nombre']}-{eje}-{cambio:+d}"
                for rotacion in (False, True):
                    yield dict(c, conjunto=ident, caso=f'{ident}-R{int(rotacion)}',
                               rotacion=rotacion, tipo_modificado=p['nombre'], eje=eje, delta_cm=cambio,
                               esperado_colocadas=9, esperado_tableros=None)
    historicos = json.loads((ANTERIOR/'resultados_completos.json').read_text())
    recuperados = {p['configuracion']['caso']: p for p in historicos}
    for ident in CONTRASTES:
        yield dict(recuperados[ident]['configuracion'], grupo='contraste',
                   tableros_publicados={k: v['metricas']['tableros']
                                        for k, v in recuperados[ident]['resultados'].items()})


def ejecutar(caso, indice):
    principal = caso['caso'] in ('CD-01-R0', 'CD-01-R1')
    calentamientos, medidas = (5, 30) if principal else (0, 1)
    muestras = {alg: [] for alg in MOTORES}
    referencias = {}
    deterministas = dict.fromkeys(MOTORES, True)
    for turno in range(calentamientos+medidas):
        orden = list(MOTORES)
        if (indice+turno) % 2:
            orden.reverse()
        for posicion, alg in enumerate(orden, 1):
            resultado, tiempo, error = medir(caso, MOTORES[alg])
            muestras[alg].append(dict(repeticion=turno+1, turno=posicion, calentamiento=turno<calentamientos,
                                      tiempo_ns=tiempo, error=error))
            if resultado is not None:
                deterministas[alg] &= resultado == referencias.setdefault(alg, resultado)
    resultados, trazas = {}, {}
    for alg, muestras_alg in muestras.items():
        fallos = [m['error'] for m in muestras_alg if m['error']]
        determinista = deterministas[alg]
        tiempos = resumen_tiempos([m['tiempo_ns'] for m in muestras_alg
                                   if not m['calentamiento'] and m['tiempo_ns'] is not None])
        estado = 'error'
        metricas, tableros, posiciones, omitidas = None, [], [], []
        if alg in referencias:
            metricas, tableros, posiciones, omitidas = validar(caso, *referencias[alg])
            if not fallos and determinista:
                estado = ('invalido' if not metricas['geometria_valida'] else
                          'valido' if metricas['completa'] else 'incompleto')
            if principal and estado == 'valido':
                trazas[alg] = trazar(caso, alg, MOTORES[alg], referencias[alg])
        esperado = (caso.get('tableros_publicados', {}).get(alg)
                    if caso['grupo'] == 'contraste' else
                    (3 if alg == 'FFD' else 2) if principal else None)
        cumple = (metricas is not None and metricas['colocadas'] == caso['solicitadas']
                  and esperado in (None, metricas['tableros']))
        resultados[alg] = dict(esperado_cumplido=cumple, estado=estado, metricas=metricas, tableros=tableros,
                               posiciones=posiciones, piezas_omitidas=omitidas, tiempos=tiempos,
                               fallos=fallos, mediciones=muestras_alg, determinista=determinista)
    return dict(configuracion=caso, resultados=resultados), trazas


def sha(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sesion', required=True, type=Path)
    args = parser.parse_args()
    args.sesion.mkdir(parents=True, exist_ok=False)
    motor = RAIZ/'cut/cutless/packing.py'
    if sha(motor) != PACKING_SHA:
        raise ValueError('La huella del motor difiere de la referencia')
    git('merge-base', '--is-ancestor', BASE, 'HEAD')
    signal.signal(signal.SIGALRM, timeout)
    inicio = perf_counter_ns()
    entorno = dict(inicio=reloj(), rama=git('branch', '--show-current'),
                   checkout=git('rev-parse', 'HEAD'), revision_motor=MOTOR, sha_motor=sha(motor),
                   sha_ffd=sha(Path(__file__).with_name('ffd_2d.py')), python=sys.version,
                   so=platform.platform(), comando=sys.argv, estado=git('status', '--short'),
                   sha_resultados_previos=sha(ANTERIOR/'resultados_completos.json'))
    pares, trazas = [], {}
    for indice, c in enumerate(casos_demostrativos()):
        par, traza = ejecutar(c, indice)
        pares.append(par)
        if traza:
            trazas[c['caso']] = traza
    entorno.update(fin=reloj(), duracion_s=(perf_counter_ns()-inicio)/1e9)
    for nombre, contenido in [('resultados_completos', pares), ('trazabilidad_decisiones', trazas),
                               ('entorno_ejecucion', entorno)]:
        json_escribir(args.sesion/(nombre+'.json'), contenido)
    print(f'{len(pares)} pares, {sum(len(p["resultados"]) for p in pares)} resultados')


if __name__ == '__main__':
    main()
