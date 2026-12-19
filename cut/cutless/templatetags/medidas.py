from decimal import Decimal

from django import template
from django.utils.formats import number_format

from ..services.board_presentation import rotulo_retazo
from ..units import convertir_desde_cm

register = template.Library()
register.filter('desde_cm', convertir_desde_cm)


@register.filter
def medida_legible(valor):
    if valor in (None, ''):
        return ''
    return number_format(Decimal(str(valor)).normalize())


@register.simple_tag
def rotulo_plano(retazo, plano, solo_impresion=False):
    if not solo_impresion:
        # El navegador ajusta el rótulo a partir del tamaño renderizado.
        return dict(girar=retazo['girar_referencia'], referencia=retazo['texto_referencia'],
                    medidas=0, separacion=0)
    # El CSS de impresión limita la altura del SVG a 115 mm.
    escala = min(510 / plano['vista_ancho'], (115 * 72 / 25.4) / plano['vista_alto'])
    return rotulo_retazo(retazo, escala=escala, minimo=7, maximo=9)
