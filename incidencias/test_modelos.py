from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from incidencias.models import Categoria, Incidencia


class PruebasModelosIncidencias(TestCase):

    def test_categoria_nombre_vacio(self):
        categoria = Categoria(nombre="   ")

        with self.assertRaises(ValidationError) as contexto:
            categoria.clean()

        self.assertIn("nombre", contexto.exception.message_dict)

    def test_categoria_nombre_duplicado(self):
        Categoria.objects.create(nombre="Hardware")

        categoria = Categoria(nombre="hardware")

        with self.assertRaises(ValidationError) as contexto:
            categoria.clean()

        self.assertIn("nombre", contexto.exception.message_dict)

    def test_representacion_categoria(self):
        categoria = Categoria(nombre="Hardware")

        self.assertEqual(str(categoria), "Hardware")

    def test_incidencia_resuelta_sin_resolucion(self):
        incidencia = Incidencia(
            estado=Incidencia.Estado.RESUELTA,
            resolucion="   ",
            resuelta_en=timezone.now(),
        )

        with self.assertRaises(ValidationError) as contexto:
            incidencia.clean()

        self.assertIn(
            "resolucion", contexto.exception.message_dict
        )

    def test_incidencia_resuelta_sin_fecha(self):
        incidencia = Incidencia(
            estado=Incidencia.Estado.RESUELTA,
            resolucion="Problema solucionado.",
        )

        with self.assertRaises(ValidationError) as contexto:
            incidencia.clean()

        self.assertIn(
            "resuelta_en", contexto.exception.message_dict
        )

    def test_incidencia_pendiente_con_fecha_resolucion(self):
        incidencia = Incidencia(
            estado=Incidencia.Estado.PENDIENTE,
            resuelta_en=timezone.now(),
        )

        with self.assertRaises(ValidationError) as contexto:
            incidencia.clean()

        self.assertIn(
            "resuelta_en", contexto.exception.message_dict
        )

    def test_representacion_incidencia(self):
        incidencia = Incidencia(
            titulo="Problema de conectividad"
        )

        self.assertEqual(
            str(incidencia), "Problema de conectividad"
        )
