from decimal import Decimal

from django import template
from django.utils.formats import number_format

from ..units import convertir_desde_cm

register = template.Library()
register.filter('desde_cm', convertir_desde_cm)


@register.filter
def medida_legible(valor):
    if valor in (None, ''):
        return ''
    return number_format(Decimal(str(valor)).normalize())
