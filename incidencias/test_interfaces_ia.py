
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from .models import Categoria, Incidencia


class PruebasInterfacesIA(TestCase):

    @classmethod
    def setUpTestData(cls):

        usuario = get_user_model()

        grupo_solicitantes = Group.objects.create(
            name="Solicitantes"
        )

        grupo_soporte = Group.objects.create(
            name="Soporte"
        )

        cls.solicitante = usuario.objects.create_user(
            username="solicitante_ia"
        )

        cls.soporte = usuario.objects.create_user(
            username="soporte_ia"
        )

        cls.sin_perfil = usuario.objects.create_user(
            username="sin_perfil_ia"
        )

        cls.solicitante.groups.add(grupo_solicitantes)
        cls.soporte.groups.add(grupo_soporte)

        cls.categoria_activa = Categoria.objects.create(
            nombre="Redes y conectividad",
            activa=True,
        )

        cls.categoria_inactiva = Categoria.objects.create(
            nombre="Hardware",
            activa=False,
        )

        cls.incidencia = Incidencia.objects.create(
            solicitante=cls.solicitante,
            titulo="Problema de conectividad",
            descripcion="El equipo no puede acceder a internet.",
            categoria=cls.categoria_inactiva,
        )

    def setUp(self):

        self.url = reverse(
            "incidencias:detalle",
            args=[self.incidencia.pk],
        )

    def obtener_detalle_soporte(self):

        self.client.force_login(self.soporte)

        return self.client.get(self.url)

    def test_01_usuario_anonimo(self):

        respuesta = self.client.get(self.url)

        self.assertEqual(respuesta.status_code, 302)

    def test_02_usuario_sin_perfil(self):

        self.client.force_login(self.sin_perfil)

        respuesta = self.client.get(self.url)

        self.assertEqual(respuesta.status_code, 403)

    def test_03_solicitante_sin_asistente(self):

        self.client.force_login(self.solicitante)

        respuesta = self.client.get(self.url)

        self.assertEqual(respuesta.status_code, 200)

        self.assertNotContains(
            respuesta,
            'id="asistente-ia"',
        )

        self.assertNotContains(
            respuesta,
            "js/asistente_ia.js",
        )

    def test_04_soporte_con_asistente(self):

        respuesta = self.obtener_detalle_soporte()

        self.assertContains(
            respuesta,
            'id="asistente-ia"',
        )

        self.assertTemplateUsed(
            respuesta,
            "incidencias/componentes/asistente_ia.html",
        )

    def test_05_boton_generar_analisis(self):

        respuesta = self.obtener_detalle_soporte()

        self.assertContains(
            respuesta,
            'id="boton-generar-ia"',
        )

        self.assertContains(
            respuesta,
            "Generar análisis",
        )

    def test_06_boton_aplicar_sugerencias(self):

        respuesta = self.obtener_detalle_soporte()

        self.assertContains(
            respuesta,
            'id="boton-aplicar-ia"',
        )

    def test_07_resultados_e_historial(self):

        respuesta = self.obtener_detalle_soporte()

        for identificador in [
            "resultado-ia",
            "ia-categoria",
            "ia-prioridad",
            "ia-recomendaciones",
            "ia-listado-historial",
        ]:

            with self.subTest(
                identificador=identificador
            ):

                self.assertContains(
                    respuesta,
                    f'id="{identificador}"',
                )

    def test_08_aviso_revision_humana(self):

        respuesta = self.obtener_detalle_soporte()

        self.assertContains(
            respuesta,
            "No se aplican ni guardan automáticamente",
        )

    def test_09_rutas_api_inteligencia_artificial(self):

        respuesta = self.obtener_detalle_soporte()

        url_generar = reverse(
            "api_inteligencia_artificial:generar",
            args=[self.incidencia.pk],
        )

        url_historial = reverse(
            "api_inteligencia_artificial:historial",
            args=[self.incidencia.pk],
        )

        self.assertContains(
            respuesta,
            f'data-api-generar="{url_generar}"',
        )

        self.assertContains(
            respuesta,
            f'data-api-historial="{url_historial}"',
        )

    def test_10_javascript_y_token_csrf(self):

        respuesta = self.obtener_detalle_soporte()

        self.assertContains(
            respuesta,
            "js/asistente_ia.js",
        )

        self.assertContains(
            respuesta,
            'name="csrfmiddlewaretoken"',
        )

    def test_11_categoria_activa_disponible(self):

        respuesta = self.obtener_detalle_soporte()

        self.assertContains(
            respuesta,
            'data-categoria-nombre="Redes y conectividad"',
        )

    def test_12_categoria_inactiva_no_aplicable(self):

        respuesta = self.obtener_detalle_soporte()

        self.assertContains(
            respuesta,
            "Hardware (inactiva)",
        )

        self.assertNotContains(
            respuesta,
            'data-categoria-nombre="Hardware"',
        )
