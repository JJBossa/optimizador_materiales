"""Identidad y metadatos de los retazos derivados del resultado guardado."""
from hashlib import sha256
from math import fsum

from ..board_presets import medida_valida
from ..espesor import espesor_valor
from ..units import obtener_factor_area_desde_cm2, obtener_simbolo_area, obtener_simbolo_unidad


SIN_GEOMETRIA = 'No es posible identificar los retazos con la geometría guardada.'
SIN_RETAZOS = 'Este tablero no tiene retazos identificables.'
USO_POTENCIAL = 'Retazos potencialmente reutilizables'


def datos_retazos(optimizacion):
    espesor = optimizacion.espesor_mm
    # El espesor puede corregirse sin volver a generar el plano (CL-01A).
    fecha = optimizacion.resultado_generado_en or optimizacion.fecha
    valor_espesor = espesor_valor(espesor)
    revision = sha256(f'{optimizacion.pk}|{fecha}|{valor_espesor}'.encode()).hexdigest()[:16].upper()
    unidad = obtener_simbolo_unidad(optimizacion.unidad_medida)
    extra = optimizacion.resultado_extra if isinstance(optimizacion.resultado_extra, dict) else {}
    material = extra.get('material_retazos')
    if not isinstance(material, str) or not material.strip():
        # Una ficha vinculada tiene precedencia, pero su nombre actual puede haber cambiado.
        medida = None if optimizacion.material_id else medida_valida(
            extra.get('medida_habitual'), optimizacion.ancho_tablero, optimizacion.alto_tablero,
        )
        material = medida['nombre'] if medida else 'No especificado'
    return {
        'codigo': optimizacion.codigo,
        'revision': revision,
        'material': material,
        'espesor': valor_espesor,
        'espesor_mm': espesor,
        'unidad': unidad,
        'simbolo_area': obtener_simbolo_area(unidad),
    }


def retazos_del_plano(plano, numero, datos):
    if plano is None:
        return None
    prefijo = f"{datos['codigo']}-V{datos['revision']}-T{numero:02d}"
    lista = [
        {**resto, 'identificador': f"{prefijo}-{resto['referencia']}"}
        for resto in plano['sobrantes']
    ]
    area = fsum(resto['ancho'] * resto['alto'] for resto in lista)
    return {
        'lista': lista, 'prefijo': prefijo,
        'superficie': float(f"{area * obtener_factor_area_desde_cm2(datos['unidad']):.9g}"),
    }
