"""Pruebas originales con esquema SQLite en memoria y sin ejecutar migraciones."""
import os
import sys
import tempfile
import unittest

from campanas import RAIZ
from django.apps import apps
from django.conf import settings
from django.contrib.auth.management import create_permissions
from django.db import connection
from django.test.runner import DiscoverRunner
import django

EXCLUIDAS = ('MigracionDireccionesClientesTests', 'MigracionEstadoEmitidoTests',
             'MigracionCorrelativosTests')


def pruebas(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from pruebas(item)
        else:
            yield item


class SQLiteEnMemoria(DiscoverRunner):
    def build_suite(self, *args, **kwargs):
        suite = super().build_suite(*args, **kwargs)
        permitidas = []
        for prueba in pruebas(suite):
            if type(prueba).__name__ in EXCLUIDAS:
                print('Excluida por migraciones:', prueba.id(), flush=True)
            else:
                permitidas.append(prueba)
        return self.test_suite(permitidas)

    def setup_databases(self, **kwargs):
        if connection.vendor != 'sqlite' or connection.settings_dict['NAME'] != ':memory:':
            raise RuntimeError('La suite requiere SQLite en memoria')
        with connection.schema_editor() as schema:
            for modelo in apps.get_models():
                if modelo._meta.managed and not modelo._meta.proxy:
                    schema.create_model(modelo)
        for app in apps.get_app_configs():
            create_permissions(app, verbosity=0)
        return []

    def teardown_databases(self, old_config, **kwargs):
        # La base en memoria desaparece al terminar el intérprete.
        pass


def main():
    with tempfile.TemporaryDirectory(prefix='cutless-opt01-test-') as media:
        os.environ.update(DJANGO_SETTINGS_MODULE='cutless_project.settings', CUTLESS_ENV='development',
                          CUTLESS_SECRET_KEY='opt01-clave-descartable', CUTLESS_DB_ENGINE='sqlite',
                          CUTLESS_DB_PATH=':memory:', CUTLESS_MEDIA_ROOT=media,
                          CUTLESS_BREVO_RECOVERY_ENABLED='false')
        # El proyecto devuelve Path para SQLite. Django distingue ':memory:' como str.
        settings.DATABASES['default']['NAME'] = ':memory:'
        django.setup()
        os.chdir(RAIZ / 'cut')
        etiquetas = sys.argv[1:] or ['cutless.tests', 'usuarios']
        fallos = SQLiteEnMemoria(verbosity=2, interactive=False).run_tests(etiquetas)
        return bool(fallos)


if __name__ == '__main__':
    raise SystemExit(main())
