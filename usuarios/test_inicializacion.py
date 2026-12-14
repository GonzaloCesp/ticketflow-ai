from io import StringIO

from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase

from incidencias.models import Categoria


class PruebasInicializacion(TestCase):

    def test_creacion_grupos_funcionales(self):
        call_command("crear_grupos", stdout=StringIO())

        self.assertEqual(Group.objects.count(), 2)

        self.assertTrue(
            Group.objects.filter(name="Solicitantes").exists()
        )

        self.assertTrue(
            Group.objects.filter(name="Soporte").exists()
        )

    def test_creacion_grupos_idempotente(self):
        call_command("crear_grupos", stdout=StringIO())
        call_command("crear_grupos", stdout=StringIO())

        self.assertEqual(Group.objects.count(), 2)

    def test_carga_categorias_iniciales(self):
        call_command("cargar_categorias", stdout=StringIO())

        nombres_esperados = {
            "Hardware",
            "Software",
            "Redes y conectividad",
            "Acceso y autenticación",
            "Seguridad informática",
            "Otros",
        }

        nombres_obtenidos = set(
            Categoria.objects.values_list("nombre", flat=True)
        )

        self.assertEqual(nombres_obtenidos, nombres_esperados)
        self.assertEqual(
            Categoria.objects.filter(activa=True).count(), 6
        )

    def test_carga_categorias_idempotente(self):
        call_command("cargar_categorias", stdout=StringIO())
        call_command("cargar_categorias", stdout=StringIO())

        self.assertEqual(Categoria.objects.count(), 6)

    def test_carga_conserva_categoria_existente(self):
        categoria = Categoria.objects.create(
            nombre="hardware",
            descripcion="Descripción personalizada",
            activa=False,
        )

        call_command("cargar_categorias", stdout=StringIO())

        categoria.refresh_from_db()

        self.assertEqual(Categoria.objects.count(), 6)
        self.assertEqual(categoria.nombre, "hardware")
        self.assertEqual(
            categoria.descripcion, "Descripción personalizada"
        )
        self.assertFalse(categoria.activa)
