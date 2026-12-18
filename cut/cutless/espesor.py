from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

ESPESOR_DIGITOS = 7
ESPESOR_DECIMALES = 3
ESPESOR_MIN_MM = Decimal('0.001')
ESPESOR_MAX_MM = Decimal('9999.999')
ESPESOR_ETIQUETA = 'Espesor (mm)'
ESPESOR_AYUDA = 'Opcional. Usa coma o punto y hasta tres decimales.'


def campo_espesor_mm():
    return models.DecimalField(
        ESPESOR_ETIQUETA, max_digits=ESPESOR_DIGITOS, decimal_places=ESPESOR_DECIMALES,
        null=True, blank=True, validators=[MinValueValidator(ESPESOR_MIN_MM)],
        help_text=ESPESOR_AYUDA,
    )


def espesor_para_entrada(valor):
    return format(valor.normalize(), 'f').replace('.', ',')


def espesor_valor(valor):
    if valor in (None, ''):
        return 'No especificado'
    return espesor_para_entrada(Decimal(valor))


def espesor_legible(valor):
    texto = espesor_valor(valor)
    return texto if valor in (None, '') else f'{texto} mm'
