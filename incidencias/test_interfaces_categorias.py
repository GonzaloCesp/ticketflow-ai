

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse
from django.utils.html import escape

from .models import Categoria


class PruebasInterfacesCategorias(TestCase):

    @classmethod
    def setUpTestData(cls):
        usuario = get_user_model()
        solicitantes = Group.objects.create(name="Solicitantes")
        soporte = Group.objects.create(name="Soporte")
        cls.solicitante = usuario.objects.create_user(
            username="solicitante_prueba")
        cls.soporte = usuario.objects.create_user(username="soporte_prueba")
        cls.sin_perfil = usuario.objects.create_user(
            username="sin_perfil_prueba")
        cls.solicitante.groups.add(solicitantes)
        cls.soporte.groups.add(soporte)
        cls.activa = Categoria.objects.create(nombre="Hardware", activa=True)
        cls.inactiva = Categoria.objects.create(
            nombre="Software", activa=False)

    def setUp(self):
        self.url = reverse("incidencias:categorias")

    def consultar_como_soporte(self):
        self.client.force_login(self.soporte)
        return self.client.get(self.url)

    def test_icat_01_acceso_anonimo(self):
        respuesta = self.client.get(self.url)
        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(respuesta.url.startswith(reverse("usuarios:login")))

    def test_icat_02_acceso_solicitante(self):
        self.client.force_login(self.solicitante)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_icat_03_usuario_sin_perfil(self):
        self.client.force_login(self.sin_perfil)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_icat_04_acceso_soporte(self):
        respuesta = self.consultar_como_soporte()
        self.assertEqual(respuesta.status_code, 200)
        self.assertTemplateUsed(respuesta, "incidencias/categorias.html")
        self.assertEqual(respuesta.context["perfil"], "soporte")

    def test_icat_05_menu_segun_perfil(self):
        enlace = f'href="{self.url}"'
        dashboard = reverse("incidencias:dashboard")
        self.client.force_login(self.soporte)
        self.assertContains(self.client.get(dashboard), enlace)
        self.client.force_login(self.solicitante)
        self.assertNotContains(self.client.get(dashboard), enlace)

    def test_icat_06_indicadores(self):
        respuesta = self.consultar_como_soporte()
        self.assertEqual(respuesta.context["indicadores"], {
            "total": 2, "activas": 1, "inactivas": 1,
        })

    def test_icat_07_listado_categorias(self):
        respuesta = self.consultar_como_soporte()
        self.assertCountEqual(respuesta.context["categorias"], [
                              self.activa, self.inactiva])
        for categoria in [self.activa, self.inactiva]:
            self.assertContains(respuesta, categoria.nombre)
        self.assertContains(
            respuesta, 'class="etiqueta categoria-activa"', count=1)
        self.assertContains(
            respuesta, 'class="etiqueta categoria-inactiva"', count=1)

    def test_icat_08_formulario_modal(self):
        respuesta = self.consultar_como_soporte()
        for fragmento in [
            'id="modal-categoria"', 'id="formulario-categoria"',
            'name="csrfmiddlewaretoken"', 'name="nombre"',
            'name="descripcion"', 'maxlength="100"', 'maxlength="500"',
            'id="guardar-categoria"', 'id="cancelar-categoria"',
        ]:
            with self.subTest(fragmento=fragmento):
                self.assertContains(respuesta, fragmento)

    def test_icat_09_rutas_api(self):
        respuesta = self.consultar_como_soporte()
        lista = reverse("api_categorias:lista_creacion")
        self.assertContains(respuesta, f'data-api-url="{lista}"', count=1)
        for categoria in [self.activa, self.inactiva]:
            detalle = reverse("api_categorias:detalle", args=[categoria.pk])
            self.assertContains(
                respuesta, f'data-api-url="{detalle}"', count=2)

    def test_icat_10_controles_estado(self):
        respuesta = self.consultar_como_soporte()
        for categoria, estado, accion in [
            (self.activa, "true", "Desactivar"),
            (self.inactiva, "false", "Reactivar"),
        ]:
            with self.subTest(categoria=categoria.nombre):
                detalle = reverse("api_categorias:detalle",
                                  args=[categoria.pk])
                boton = (
                    '<button type="button" class="boton boton-secundario boton-estado-categoria" '
                    f'data-categoria-id="{categoria.pk}" data-api-url="{detalle}" '
                    f'data-nombre="{categoria.nombre}" data-activa="{estado}" disabled>'
                    f'{accion}</button>'
                )
                self.assertContains(respuesta, boton, html=True)

    def test_icat_11_escapado_contenido_html(self):
        nombre = '\"><script>alert(1)</script>'
        descripcion = '<script>alert(2)</script>'
        Categoria.objects.create(nombre=nombre, descripcion=descripcion)
        respuesta = self.consultar_como_soporte()
        self.assertNotContains(respuesta, nombre)
        self.assertNotContains(respuesta, descripcion)
        self.assertContains(respuesta, escape(nombre))
        self.assertContains(respuesta, escape(descripcion))
        self.assertContains(respuesta, f'data-nombre="{escape(nombre)}"')

    def test_icat_12_listado_vacio(self):
        Categoria.objects.all().delete()
        respuesta = self.consultar_como_soporte()
        self.assertEqual(respuesta.context["indicadores"], {
            "total": 0, "activas": 0, "inactivas": 0,
        })
        self.assertContains(respuesta, "No hay categorías registradas")
        self.assertNotContains(respuesta, 'class="tabla tabla-categorias"')
