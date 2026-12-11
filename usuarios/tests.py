from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase
from django.urls import reverse


User = get_user_model()


class PruebasAutenticacion(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.contrasena = "ClaveTemporalPruebas123!"

        cls.grupo_solicitantes = Group.objects.create(
            name="Solicitantes"
        )

        cls.grupo_soporte = Group.objects.create(
            name="Soporte"
        )

        cls.solicitante = User.objects.create_user(
            username="solicitante_test",
            password=cls.contrasena,
        )
        cls.solicitante.groups.add(cls.grupo_solicitantes)

        cls.soporte = User.objects.create_user(
            username="soporte_test",
            password=cls.contrasena,
        )
        cls.soporte.groups.add(cls.grupo_soporte)

        cls.administrador = User.objects.create_superuser(
            username="admin_test",
            password=cls.contrasena,
        )

        cls.inactivo = User.objects.create_user(
            username="inactivo_test",
            password=cls.contrasena,
            is_active=False,
        )
        cls.inactivo.groups.add(cls.grupo_solicitantes)

        cls.sin_grupo = User.objects.create_user(
            username="sin_grupo_test",
            password=cls.contrasena,
        )

        cls.ambos_grupos = User.objects.create_user(
            username="ambos_grupos_test",
            password=cls.contrasena,
        )
        cls.ambos_grupos.groups.add(
            cls.grupo_solicitantes,
            cls.grupo_soporte,
        )

    def setUp(self):
        self.url_login = reverse("usuarios:login")
        self.url_logout = reverse("usuarios:logout")
        self.url_dashboard = reverse("incidencias:dashboard")

    def iniciar_sesion(self, usuario, contrasena=None):
        return self.client.post(
            self.url_login,
            {
                "username": usuario,
                "password": (
                    self.contrasena
                    if contrasena is None
                    else contrasena
                ),
            },
        )

    def comprobar_acceso_rechazado(self, respuesta):
        self.assertEqual(respuesta.status_code, 200)

        self.assertContains(
            respuesta,
            "No fue posible iniciar sesión con las credenciales proporcionadas.",
        )

        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )

    def test_aut_01_acceso_solicitante(self):
        respuesta = self.iniciar_sesion(
            self.solicitante.username
        )

        self.assertRedirects(
            respuesta,
            self.url_dashboard,
        )

        panel = self.client.get(self.url_dashboard)

        self.assertEqual(panel.status_code, 200)
        self.assertEqual(panel.context["perfil"], "solicitante")

    def test_aut_02_acceso_soporte(self):
        respuesta = self.iniciar_sesion(
            self.soporte.username
        )

        self.assertRedirects(
            respuesta,
            self.url_dashboard,
        )

        panel = self.client.get(self.url_dashboard)

        self.assertEqual(panel.status_code, 200)
        self.assertEqual(panel.context["perfil"], "soporte")

    def test_aut_03_contrasena_incorrecta(self):
        respuesta = self.iniciar_sesion(
            self.solicitante.username,
            "ContrasenaIncorrecta",
        )

        self.comprobar_acceso_rechazado(respuesta)

    def test_aut_04_usuario_inexistente(self):
        respuesta = self.iniciar_sesion(
            "usuario_inexistente"
        )

        self.comprobar_acceso_rechazado(respuesta)

    def test_aut_05_administrador_sin_perfil(self):
        respuesta = self.iniciar_sesion(
            self.administrador.username
        )

        self.comprobar_acceso_rechazado(respuesta)

    def test_aut_06_usuario_inactivo(self):
        respuesta = self.iniciar_sesion(
            self.inactivo.username
        )

        self.comprobar_acceso_rechazado(respuesta)

    def test_aut_07_usuario_sin_grupo(self):
        respuesta = self.iniciar_sesion(
            self.sin_grupo.username
        )

        self.comprobar_acceso_rechazado(respuesta)

    def test_aut_08_usuario_con_ambos_grupos(self):
        respuesta = self.iniciar_sesion(
            self.ambos_grupos.username
        )

        self.comprobar_acceso_rechazado(respuesta)

    def test_aut_09_panel_sin_autenticacion(self):
        respuesta = self.client.get(self.url_dashboard)

        self.assertRedirects(
            respuesta,
            f"{self.url_login}?next={self.url_dashboard}",
        )

    def test_aut_10_cierre_sesion_post(self):
        self.iniciar_sesion(self.solicitante.username)

        self.assertIn(
            "_auth_user_id",
            self.client.session,
        )

        respuesta = self.client.post(self.url_logout)

        self.assertRedirects(
            respuesta,
            self.url_login,
        )

        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )

        panel = self.client.get(self.url_dashboard)

        self.assertRedirects(
            panel,
            f"{self.url_login}?next={self.url_dashboard}",
        )

    def test_aut_11_cierre_sesion_get(self):
        self.iniciar_sesion(self.solicitante.username)

        respuesta = self.client.get(self.url_logout)

        self.assertEqual(respuesta.status_code, 405)

        self.assertIn(
            "_auth_user_id",
            self.client.session,
        )

    def test_aut_12_proteccion_csrf(self):
        cliente_csrf = Client(enforce_csrf_checks=True)

        respuesta = cliente_csrf.post(
            self.url_login,
            {
                "username": self.solicitante.username,
                "password": self.contrasena,
            },
        )

        self.assertEqual(respuesta.status_code, 403)

        self.assertNotIn(
            "_auth_user_id",
            cliente_csrf.session,
        )

        cliente_csrf.force_login(self.solicitante)

        respuesta_logout = cliente_csrf.post(
            self.url_logout
        )

        self.assertEqual(
            respuesta_logout.status_code,
            403,
        )

        self.assertIn(
            "_auth_user_id",
            cliente_csrf.session,
        )

    def test_aut_13_redireccion_externa(self):
        respuesta = self.client.post(
            self.url_login,
            {
                "username": self.solicitante.username,
                "password": self.contrasena,
                "next": "https://example.com/",
            },
        )

        self.assertRedirects(
            respuesta,
            self.url_dashboard,
        )

    def test_aut_14_panel_con_sesion_administrativa(self):
        self.client.force_login(self.administrador)

        respuesta = self.client.get(self.url_dashboard)

        self.assertEqual(respuesta.status_code, 403)
