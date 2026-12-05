"""Variante experimental construida fuera del módulo productivo."""
import hashlib
import inspect
import textwrap

from cutless import packing

PACKING_SHA = '042490d3ffec1a4edb23b90147f16afb74bf5a1cb898fb03c3566ae965145cea'


def construir_ffd():
    """Sustituye solo el bloque de decisión en una copia en memoria del motor."""
    ruta = inspect.getsourcefile(packing)
    with open(ruta, 'rb') as archivo:
        if hashlib.file_digest(archivo, 'sha256').hexdigest() != PACKING_SHA:
            raise RuntimeError('Revisar la equivalencia FFD para esta versión de packing.py')
    fuente = inspect.getsource(packing.optimizar_corte)
    inicio = fuente.index('        mejor = None\n')
    fin = fuente.index('        if mejor is None:\n', inicio)
    seleccion = textwrap.indent(textwrap.dedent('''
        mejor = None
        for tbi, tb in enumerate(tableros):
            for wg, hg, rot in orientaciones:
                ancla = _mejor_ancla(tb, wg, hg)
                if ancla is not None:
                    area = areas_por_tablero[tbi] + wg * hg
                    mejor = (None, (tbi, ancla, wg, hg, rot, area))
                    break
            if mejor is not None:
                break

        if mejor is None:
            nueva = _tb_vacio()
            for wg, hg, rot in orientaciones:
                ancla = _mejor_ancla(nueva, wg, hg)
                if ancla is not None:
                    mejor = (None, (len(tableros), ancla, wg, hg, rot, wg * hg))
                    break

    ''').lstrip('\n'), '        ')
    fuente = fuente[:inicio] + seleccion + fuente[fin:]
    espacio = vars(packing).copy()
    exec(compile(fuente, '<selección experimental FFD 2D>', 'exec'), espacio)
    return espacio['optimizar_corte']


ffd_2d = construir_ffd()
