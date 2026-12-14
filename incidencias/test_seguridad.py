
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from .models import Incidencia


class PruebasSeguridad(TestCase):

    @classmethod
    def setUpTestData(cls):

        Usuario = get_user_model()

        grupo = Group.objects.create(
            name="Solicitantes"
        )

        cls.solicitante = Usuario.objects.create_user(
            username="solicitante_seguridad"
        )

        cls.otro_solicitante = Usuario.objects.create_user(
            username="otro_solicitante_seguridad"
        )

        cls.solicitante.groups.add(grupo)
        cls.otro_solicitante.groups.add(grupo)

        cls.incidencia = Incidencia.objects.create(
            solicitante=cls.solicitante,
            titulo="Problema de acceso",
            descripcion="El usuario no puede acceder al sistema.",
        )

        cls.incidencia_ajena = Incidencia.objects.create(
            solicitante=cls.otro_solicitante,
            titulo="Problema de conectividad",
            descripcion="El equipo no puede acceder a internet.",
        )

    def setUp(self):

        self.client.force_login(self.solicitante)

        self.url_dashboard = reverse(
            "incidencias:dashboard"
        )

        self.url_detalle = reverse(
            "incidencias:detalle",
            args=[self.incidencia.pk],
        )

    # SEG-01
    def test_01_busqueda_con_entrada_sql(self):

        respuesta = self.client.get(
            self.url_dashboard,
            {"q": "' OR 1=1 --"},
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertEqual(
            len(respuesta.context["incidencias_recientes"]),
            0,
        )

        self.assertEqual(
            Incidencia.objects.count(),
            2,
        )

    # SEG-02
    def test_02_busqueda_no_expone_registros_ajenos(self):

        respuesta = self.client.get(
            self.url_dashboard,
            {"q": self.incidencia_ajena.titulo},
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertEqual(
            len(respuesta.context["incidencias_recientes"]),
            0,
        )

    # SEG-03
    def test_03_escape_xss_en_descripcion(self):

        contenido = "<script>alert('prueba')</script>"

        self.incidencia.descripcion = contenido
        self.incidencia.save(
            update_fields=["descripcion"]
        )

        respuesta = self.client.get(self.url_detalle)

        self.assertEqual(respuesta.status_code, 200)

        self.assertNotContains(
            respuesta,
            contenido,
        )

        self.assertContains(
            respuesta,
            "&lt;script&gt;",
        )

    # SEG-04
    def test_04_proteccion_clickjacking(self):

        respuesta = self.client.get(self.url_detalle)

        self.assertEqual(
            respuesta.headers.get("X-Frame-Options"),
            "DENY",
        )

    # SEG-05
    def test_05_proteccion_mime_sniffing(self):

        respuesta = self.client.get(self.url_detalle)

        self.assertEqual(
            respuesta.headers.get(
                "X-Content-Type-Options"
            ),
            "nosniff",
        )

    # SEG-06
    def test_06_politica_referencias(self):

        respuesta = self.client.get(self.url_detalle)

        self.assertEqual(
            respuesta.headers.get("Referrer-Policy"),
            "same-origin",
        )

    # SEG-07
    def test_07_configuracion_cookies(self):

        self.assertTrue(
            settings.SESSION_COOKIE_HTTPONLY
        )

        self.assertEqual(
            settings.SESSION_COOKIE_SAMESITE,
            "Lax",
        )

        self.assertEqual(
            settings.CSRF_COOKIE_SAMESITE,
            "Lax",
        )
