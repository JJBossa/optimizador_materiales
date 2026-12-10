"""Calibración, evaluación de campañas y medición separada de memoria."""
import argparse
from collections import defaultdict
import hashlib
import importlib.metadata as metadata
import json
from pathlib import Path
import platform
import statistics
import subprocess
import tracemalloc

from busqueda import PRESUPUESTOS, TECNICAS, Presupuesto, buscar
from campanas import BASE, catalogo, huella
from ejecutar_validacion import json_escribir, reloj, resumen_tiempos
from estrategias import M3, M7, ejecutar_motor, firma_solucion, multiestrategia

REPETICIONES = 5


def resumen(ns):
    return {k: v for k, v in resumen_tiempos(ns).items() if k in
            ('media_ns', 'mediana_ns', 'p95_ns', 'max_ns')}


def calibrar(entradas, destino):
    if destino.exists():
        raise ValueError(f'Ya existe {destino}')
    filas = []
    for caso in entradas:
        if caso['campana'] != 'calibracion':
            continue
        inicial = ejecutar_motor(caso, 'CutLess')
        for p in PRESUPUESTOS:
            for tecnica in TECNICAS:
                solucion, traza = buscar(caso, inicial, tecnica, p, trazar=True)
                filas.append(dict(caso=caso['caso'], tecnica=tecnica, ahorro=inicial.cantidad-solucion.cantidad,
                                  **traza))
    agregado = []
    for tecnica in TECNICAS:
        for p in PRESUPUESTOS:
            subset = [f for f in filas if f['tecnica'] == tecnica
                      and f['presupuesto']['intentos'] == p.intentos]
            agregado.append(dict(tecnica=tecnica, presupuesto=subset[0]['presupuesto'],
                                 ahorro=sum(f['ahorro'] for f in subset),
                                 casos_mejorados=sum(f['ahorro'] > 0 for f in subset),
                                 duracion_total_ns=sum(f['total_ns'] for f in subset),
                                 **resumen([f['total_ns'] for f in subset])))
    elegidos = {}
    for tecnica in TECNICAS:
        opciones = [f for f in agregado if f['tecnica'] == tecnica]
        maximo = max(f['ahorro'] for f in opciones)
        sin_perder_mas_del_diez_pct = [f for f in opciones if 10*f['ahorro'] >= 9*maximo]
        elegidos[tecnica] = min(sin_perder_mas_del_diez_pct,
                               key=lambda f: f['presupuesto']['intentos'])
    ganadora = min(elegidos.values(), key=lambda f: (-f['ahorro'], f['presupuesto']['intentos'],
                                                   TECNICAS.index(f['tecnica'])))
    json_escribir(destino, dict(catalogo_sha256=huella(entradas), congelado=reloj(),
                                regla='Menor presupuesto que retiene al menos 90 % del máximo ahorro por técnica. '
                                      'Para combinar: mayor ahorro, menor presupuesto y orden BL1, BL2, BL3.',
                                combinada=ganadora['tecnica'],
                                presupuestos={n: f['presupuesto'] for n, f in elegidos.items()},
                                resumen=agregado, filas=filas))
    print('Congelado', ganadora['tecnica'], {n: f['presupuesto'] for n, f in elegidos.items()},
          'ahorro calibración', {n: f['ahorro'] for n, f in elegidos.items()}, flush=True)


def tiempo_motor(solucion):
    return dict(motor_ns=solucion.motor_ns, validacion_ns=solucion.validacion_ns,
                multiestrategia_ns=0, busqueda_ns=0, seleccion_ns=0, total_ns=solucion.total_ns)


def tiempo_ensemble(candidatos, total):
    motor = sum(s.motor_ns for s in candidatos.values())
    validar = sum(s.validacion_ns for s in candidatos.values())
    return dict(motor_ns=motor, validacion_ns=validar, multiestrategia_ns=total,
                busqueda_ns=0, seleccion_ns=total-sum(s.total_ns for s in candidatos.values()),
                total_ns=total)


def evaluar_vuelta(caso, config, inversa=False, trazar=False):
    resultados = {}
    candidatos = {}

    def ejecutar_ensemble(nombre, variantes, anticipada):
        mejor, evaluados, total = multiestrategia(caso, variantes, anticipada)
        candidatos[nombre] = evaluados
        resultados[nombre] = (mejor, tiempo_ensemble(evaluados, total), list(evaluados), None)

    formatos = [('M3', M3, False), ('M7', M7, False),
                ('M3_anticipada', M3, True), ('M7_anticipada', M7, True)]
    if inversa:
        formatos.reverse()
    for nombre, variantes, anticipada in formatos:
        ejecutar_ensemble(nombre, variantes, anticipada)
    ffd = ejecutar_motor(caso, 'FFD')
    for n, s in {'FFD': ffd, **candidatos['M7']}.items():
        resultados[n] = (s, tiempo_motor(s), [n], None)
    tecnicas = [(f'CutLess+{n}', 'CutLess', n) for n in TECNICAS]
    combinada = config['combinada']
    tecnicas.extend((f'{n}+{combinada}', n, combinada) for n in ('M3', 'M7'))
    if inversa:
        tecnicas.reverse()
    for nombre, semilla, tecnica in tecnicas:
        inicial, tiempos, evaluadas, _ = resultados[semilla]
        p = Presupuesto(**config['presupuestos'][tecnica])
        solucion, traza = buscar(caso, inicial, tecnica, p, trazar)
        tiempo = dict(tiempos, busqueda_ns=traza['total_ns'],
                      total_ns=tiempos['total_ns'] + traza['total_ns'],
                      validacion_ns=tiempos['validacion_ns'] + traza['validacion_ns'])
        resultados[nombre] = (solucion, tiempo, evaluadas, traza)
    return resultados


def ejecutar_caso(caso, config, indice):
    filas = {}
    for vuelta in range(REPETICIONES + 1):
        resultados = evaluar_vuelta(caso, config, inversa=bool((indice+vuelta) % 2), trazar=vuelta == 0)
        for nombre, (s, tiempos, evaluadas, traza) in resultados.items():
            if vuelta == 0:
                filas[nombre] = dict(metricas=s.metrica, ganadora=s.origen, evaluadas=evaluadas,
                                     trazabilidad=traza, mediciones=[], determinista=True,
                                     huella_solucion=huella(firma_solucion(s)))
            fila = filas[nombre]
            if vuelta:
                fila['mediciones'].append(tiempos)
                fila['determinista'] &= fila['huella_solucion'] == huella(firma_solucion(s))
                if traza:
                    fila.setdefault('paradas_medidas', []).append(traza['parada'])
                    fila.setdefault('intentos_medidos', []).append(traza['intentos'])
                    fila.setdefault('tableros_medidos', []).append(s.cantidad)
            else:
                fila['calentamiento'] = tiempos
    for fila in filas.values():
        fila['tiempos'] = {k: resumen([m[k] for m in fila['mediciones']]) for k in fila['calentamiento']}
    return dict(caso=caso['caso'], campana=caso['campana'], resultados=filas)


def entorno(config):
    cpu = next(l.split(':', 1)[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines()
               if l.startswith('model name'))
    scripts = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
               for p in sorted(Path(__file__).parent.glob('*.py'))
               if p.name in {'campanas.py', 'estrategias.py', 'busqueda.py', 'ejecutar.py'}}
    cgroup = Path('/sys/fs/cgroup/cpu.max')
    return dict(base=BASE, checkout=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
                rama=subprocess.check_output(['git', 'branch', '--show-current'], text=True).strip(),
                fin_calibracion=config['congelado'], repeticiones=REPETICIONES, calentamientos=1,
                python=platform.python_version(), so=platform.platform(), procesador=cpu,
                cuota_cpu=cgroup.read_text().strip() if cgroup.exists() else None,
                ram_visible_kib=int(Path('/proc/meminfo').read_text().splitlines()[0].split()[1]),
                dependencias={n: metadata.version(n) for n in ('matplotlib', 'openpyxl', 'reportlab', 'pillow')},
                scripts_sha256=scripts)


def evaluar(entradas, config, sesion):
    sesion.mkdir(parents=True, exist_ok=True)
    meta = sesion / 'entorno.json'
    firma = entorno(config)
    if meta.exists():
        if json.loads(meta.read_text())['firma'] != firma:
            raise ValueError('La sesión corresponde a otra configuración o código')
    else:
        json_escribir(meta, dict(firma=firma, inicio=reloj()))
    seleccion = [c for c in entradas if c['campana'] != 'calibracion']
    for i, caso in enumerate(seleccion, 1):
        archivo = sesion / f"{caso['campana']}_{caso['caso']}.json"
        if not archivo.exists():
            resultado = ejecutar_caso(caso, config, i)
            json_escribir(archivo, resultado)
        if i % 20 == 0 or i == len(seleccion):
            print(f'{i}/{len(seleccion)} {caso["campana"]}/{caso["caso"]}', flush=True)
    json_escribir(meta, dict(json.loads(meta.read_text()), fin=reloj()))


def medir_memoria(entradas, config, salida):
    if salida.exists():
        raise ValueError(f'Ya existe {salida}')
    muestra = [c for c in entradas if c['campana'] == 'escala' or
               (c['campana'] == 'independiente' and c['conjunto'].endswith('1')
                and c['rotacion'] == (c['familia'] in ('medianas', 'alargadas')))]
    filas = []
    for caso in muestra:
        funciones = {n: lambda n=n: ejecutar_motor(caso, n) for n in ('FFD', *M7)}
        for nombre, variantes, anticipada in (('M3', M3, False), ('M7', M7, False),
                                              ('M3_anticipada', M3, True), ('M7_anticipada', M7, True)):
            funciones[nombre] = lambda v=variantes, a=anticipada: multiestrategia(caso, v, a)
        bases = {'CutLess': ejecutar_motor(caso, 'CutLess')}
        bases.update({n: multiestrategia(caso, v, False)[0] for n, v in (('M3', M3), ('M7', M7))})
        seleccion = config['combinada']
        for metodo, base in [(n, 'CutLess') for n in TECNICAS] + [(seleccion, n) for n in ('M3', 'M7')]:
            p = Presupuesto(**config['presupuestos'][metodo])
            funciones[f'{base}+{metodo}'] = (
                lambda b=base, m=metodo, p=p: buscar(caso, bases[b], m, p))
        for nombre, func in funciones.items():
            tracemalloc.start(1)
            try:
                valor = func()
                _, pico = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            estado = valor[1]['parada'] if '+' in nombre else None
            filas.append(dict(caso=caso['caso'], campana=caso['campana'], piezas=caso['solicitadas'],
                              algoritmo=nombre, bytes_pico=pico, parada_busqueda=estado,
                              alcance='incremental_busqueda' if '+' in nombre else 'motor_y_validacion'))
            del valor
        print('Memoria', caso['caso'], flush=True)
    json_escribir(salida, filas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('modo', choices=('calibrar', 'evaluar', 'memoria'))
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--salida', type=Path)
    parser.add_argument('--linea-base', type=Path)
    args = parser.parse_args()
    entradas = catalogo()
    if args.modo == 'calibrar':
        calibrar(entradas, args.config)
        return
    config = json.loads(args.config.read_text())
    if config['catalogo_sha256'] != huella(entradas):
        parser.error('No coincide el catálogo congelado')
    if args.salida is None:
        parser.error('Falta --salida')
    if args.modo == 'evaluar':
        if args.linea_base is None or json.loads(args.linea_base.read_text())['diferencias']:
            parser.error('Se requiere la reproducción histórica sin discrepancias')
        evaluar(entradas, config, args.salida)
    else:
        medir_memoria(entradas, config, args.salida)


if __name__ == '__main__':
    main()
