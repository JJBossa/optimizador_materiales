from django import template

from ..espesor import espesor_legible, espesor_valor

register = template.Library()
register.filter('espesor_legible', espesor_legible)
register.filter('espesor_valor', espesor_valor)
