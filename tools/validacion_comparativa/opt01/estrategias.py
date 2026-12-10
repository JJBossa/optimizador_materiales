"""Políticas de orden y ajuste en copias en memoria del motor verificado."""
from dataclasses import dataclass
import inspect
from time import perf_counter_ns

from campanas import argumentos, cota
from cutless import packing
from ejecutar_validacion import MOTORES
from validador_geometrico import validar

ORDENES = {
    'lado_mayor': "max(x['ancho'], x['alto'])",
    'lado_menor': "min(x['ancho'], x['alto'])",
    'perimetro': "2 * (x['ancho'] + x['alto'])",
}
AJUSTES = {
    'BSSF': 'min(fw - bw, fh - bh), max(fw - bw, fh - bh), fy, fx',
    'BAF': 'fw * fh - bw * bh, min(fw - bw, fh - bh), fy, fx',
    'BLSF': 'max(fw - bw, fh - bh), min(fw - bw, fh - bh), fy, fx',
}
M3 = ('CutLess', 'lado_mayor', 'perimetro')
M7 = (*M3, 'lado_menor', 'BSSF', 'BAF', 'BLSF')


def copia_motor(nombre):
    # FFD se carga con comprobación obligatoria de SHA-256 antes de copiar el motor.
    fuente = inspect.getsource(packing.optimizar_corte)
    if nombre in ORDENES:
        anterior = "key=lambda x: x['area']"
        nuevo = 'key=lambda x: ' + ORDENES[nombre]
    else:
        anterior = 'fw - bw, fh - bh, fy, fx'
        nuevo = AJUSTES[nombre]
    if fuente.count(anterior) != 1:
        raise RuntimeError(f'Bloque de sustitución ambiguo para {nombre}')
    espacio = vars(packing).copy()
    exec(compile(fuente.replace(anterior, nuevo), f'<CutLess experimental {nombre}>', 'exec'), espacio)
    return espacio['optimizar_corte']


MOTORES_EXPERIMENTO = {
    **MOTORES, **{nombre: copia_motor(nombre) for nombre in (*ORDENES, *AJUSTES)}
}


@dataclass(frozen=True)
class Solucion:
    origen: str
    resultado: tuple
    metrica: dict
    motor_ns: int
    validacion_ns: int
    total_ns: int

    @property
    def completa_valida(self):
        return self.metrica['geometria_valida'] and self.metrica['completa']

    @property
    def cantidad(self):
        return self.metrica['tableros']


def ejecutar_motor(caso, nombre):
    inicio = perf_counter_ns()
    resultado = MOTORES_EXPERIMENTO[nombre](*argumentos(caso))
    fin_motor = perf_counter_ns()
    metrica = validar(caso, *resultado)[0]
    fin = perf_counter_ns()
    return Solucion(nombre, resultado, metrica, fin_motor-inicio, fin-fin_motor, fin-inicio)


def multiestrategia(caso, nombres, anticipada, existentes=None):
    """Si ningún candidato es elegible, devuelve la línea base con su estado real."""
    inicio = perf_counter_ns()
    inferior = cota(caso)
    evaluadas = {}
    mejor = None
    for nombre in nombres:
        solucion = existentes[nombre] if existentes is not None else ejecutar_motor(caso, nombre)
        evaluadas[nombre] = solucion
        if solucion.completa_valida and (mejor is None or solucion.cantidad < mejor.cantidad):
            mejor = solucion
            if anticipada and mejor.cantidad == inferior:
                break
    fin = perf_counter_ns()
    ganadora = mejor if mejor is not None else evaluadas['CutLess']
    return ganadora, evaluadas, fin-inicio


def firma_solucion(solucion):
    return [t['posiciones'] for t in solucion.resultado[0]], solucion.resultado[2]['piezas_no_colocadas']
