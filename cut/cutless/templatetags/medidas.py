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
    if solo_impresion:
        # El CSS de impresión limita la altura del SVG a 115 mm.
        escala = min(510 / plano['vista_ancho'], (115 * 72 / 25.4) / plano['vista_alto'])
        return rotulo_retazo(retazo, escala=escala, minimo=7, maximo=9)
    # Referencia de 300 px para que el SVG sirva también en móviles y miniaturas.
    return rotulo_retazo(retazo, escala=300/plano['vista_ancho'], minimo=9, maximo=11)
