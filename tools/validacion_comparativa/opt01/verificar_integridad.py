"""Revisa el árbol local y sus diferencias con la base histórica de OPT-01."""
import argparse
import hashlib
from pathlib import Path
import subprocess

from campanas import BASE, RAIZ
from ejecutar_validacion import json_escribir
from ffd_2d import PACKING_SHA

RAMA = 'experiment/cutless-multiestrategia-busqueda-local'
AUTORIZADAS = ('tools/validacion_comparativa/opt01/',
               'docs/validacion_comparativa/mejoras_experimentales/')
EVIDENCIA_HISTORICA = ('tools/validacion_comparativa/', 'docs/validacion_comparativa/')
FORK_MAIN = '03f1a76ea01d1ea2fe3a046991ec1f857883fb51'
ORIGEN_MAIN = '7c213d6e0b4373824dfbce1b2768dff992de4e4b'


def git(*args):
    return subprocess.check_output(['git', *args], cwd=RAIZ)


def huella(datos):
    return hashlib.sha256(datos).hexdigest()


def verificar():
    if git('branch', '--show-current').decode().strip() != RAMA:
        raise RuntimeError(f'La rama activa debe ser {RAMA}')
    originales = git('ls-tree', '-rz', '--name-only', BASE).decode().rstrip('\0').split('\0')
    producto = {}
    historicos = {}
    packing = 'cut/cutless/packing.py'
    for archivo in originales:
        if archivo.startswith(AUTORIZADAS):
            raise RuntimeError(f'La base ya contiene el archivo experimental {archivo}')
        actual = (RAIZ / archivo).read_bytes()
        anterior = git('show', f'{BASE}:{archivo}')
        if actual != anterior:
            raise RuntimeError(f'Archivo histórico o productivo modificado: {archivo}')
        grupo = historicos if archivo.startswith(EVIDENCIA_HISTORICA) else producto
        grupo[archivo] = huella(actual)
    if producto[packing] != PACKING_SHA:
        raise RuntimeError('Cambió la huella del empaquetador')
    bloques = git('diff', '--no-renames', '--name-status', '-z', BASE).decode().rstrip('\0').split('\0')
    cambios = dict(zip(bloques[1::2], bloques[::2], strict=True)) if bloques != [''] else {}
    nuevos = git('ls-files', '--others', '--exclude-standard', '-z').decode().rstrip('\0').split('\0')
    cambios.update({archivo: '?' for archivo in nuevos if archivo})
    for archivo, estado in cambios.items():
        if estado not in ('A', '?') or not archivo.startswith(AUTORIZADAS):
            raise RuntimeError(f'Cambio fuera del alcance: {estado} {archivo}')
    refs = git('for-each-ref', '--format=%(refname) %(objectname)').decode().splitlines()
    return dict(base=BASE, rama=RAMA, head_auditado=git('rev-parse', 'HEAD').decode().strip(),
                sha256_packing_inicial=PACKING_SHA, sha256_packing_final=producto[packing],
                fork_main_inicial=FORK_MAIN, original_main_inicial=ORIGEN_MAIN,
                archivos_producto=producto, evidencias_historicas=historicos,
                adiciones_experimentales=sorted(cambios), referencias_locales=refs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--salida', type=Path)
    args = parser.parse_args()
    verificacion = verificar()
    if args.salida:
        json_escribir(args.salida, verificacion)
    print(f'{len(verificacion["archivos_producto"])} archivos productivos y '
          f'{len(verificacion["evidencias_historicas"])} evidencias históricas idénticos a la base.')
