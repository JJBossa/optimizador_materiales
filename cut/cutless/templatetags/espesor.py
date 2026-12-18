from django import template

from ..espesor import espesor_legible

register = template.Library()
register.filter('espesor_legible', espesor_legible)
