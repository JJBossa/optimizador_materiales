import re
from decimal import Decimal

from django import forms

from ..espesor import (
    ESPESOR_AYUDA, ESPESOR_DECIMALES, ESPESOR_DIGITOS, ESPESOR_ETIQUETA, ESPESOR_MIN_MM, espesor_para_entrada,
)
from ..formatos_numericos import AYUDA_DECIMAL, FORMATO_DECIMAL, FORMATO_ENTERO, preparar_decimal, preparar_importe


class EntradaDecimal:
    widget = forms.TextInput
    formato = FORMATO_DECIMAL
    default_error_messages = {'invalid': f'Escribe un número válido. {AYUDA_DECIMAL}'}

    def widget_attrs(self, widget):
        return {**super().widget_attrs(widget), 'inputmode': 'decimal', 'pattern': self.formato}

    def prepare_value(self, value):
        return super().prepare_value(preparar_decimal(value))

    def to_python(self, value):
        if value in self.empty_values:
            return None
        texto = str(preparar_decimal(value))
        if not re.fullmatch(self.formato, texto):
            raise forms.ValidationError(self.error_messages['invalid'], code='invalid')
        return super().to_python(texto.replace(',', '.'))


class DecimalEntradaField(EntradaDecimal, forms.DecimalField):
    pass


class EspesorEntradaField(DecimalEntradaField):
    formato = r'[+]?(?:[0-9]+(?:[.,][0-9]{1,3})?|[.,][0-9]{1,3})'
    default_error_messages = {
        'invalid': 'Ingresa un espesor positivo en mm con hasta tres decimales.',
    }

    def __init__(self, **kwargs):
        opciones = {
            'label': ESPESOR_ETIQUETA, 'required': False, 'help_text': ESPESOR_AYUDA,
            'min_value': ESPESOR_MIN_MM, 'max_digits': ESPESOR_DIGITOS, 'decimal_places': ESPESOR_DECIMALES,
        }
        super().__init__(**{**opciones, **kwargs})

    def prepare_value(self, value):
        if isinstance(value, Decimal):
            return espesor_para_entrada(value)
        return value

    def to_python(self, value):
        return super().to_python(self.prepare_value(value))


class PresentacionImporte:
    def prepare_value(self, value):
        return super().prepare_value(preparar_importe(value))


class ImporteDecimalField(PresentacionImporte, forms.DecimalField):
    pass


class ImporteEntradaField(PresentacionImporte, DecimalEntradaField):
    pass


class MedidaEntradaField(EntradaDecimal, forms.FloatField):
    pass


class CantidadEntradaField(forms.IntegerField):
    widget = forms.TextInput

    def widget_attrs(self, widget):
        return {**super().widget_attrs(widget), 'inputmode': 'numeric', 'pattern': FORMATO_ENTERO}

    def to_python(self, value):
        if value not in self.empty_values and not re.fullmatch(FORMATO_ENTERO, str(value)):
            raise forms.ValidationError(self.error_messages['invalid'], code='invalid')
        return super().to_python(value)
