
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import override_settings
from django.urls import reverse

from rest_framework.test import APIClient, APITestCase

from incidencias.models import Categoria, Incidencia

from .models import AnalisisIA
from .schemas import ResultadoAnalisisIA
from .services import ErrorServicioIA


@override_settings(
    GEMINI_API_KEY="clave-simulada",
    GEMINI_MODEL="modelo-simulado",
)
class PruebasAPIInteligenciaArtificial(APITestCase):

    @classmethod
    def setUpTestData(cls):

        Usuario = get_user_model()

        grupo_solicitantes = Group.objects.create(
            name="Solicitantes"
        )

        grupo_soporte = Group.objects.create(
            name="Soporte"
        )

        cls.solicitante = Usuario.objects.create_user(
            username="solicitante_ia"
        )

        cls.solicitante.groups.add(grupo_solicitantes)

        cls.soporte = Usuario.objects.create_user(
            username="soporte_ia"
        )

        cls.soporte.groups.add(grupo_soporte)

        cls.sin_perfil = Usuario.objects.create_user(
            username="sin_perfil_ia"
        )

        cls.categoria = Categoria.objects.create(
            nombre="Redes y conectividad",
            activa=True,
        )

        cls.incidencia = Incidencia.objects.create(
            solicitante=cls.solicitante,
            titulo="Problema de conexión institucional",
            descripcion="El equipo no puede acceder a internet.",
            categoria=cls.categoria,
            prioridad="alta",
            estado="en_proceso",
        )

        cls.otra_incidencia = Incidencia.objects.create(
            solicitante=cls.solicitante,
            titulo="Problema de acceso al sistema",
            descripcion="El usuario no puede acceder al sistema.",
        )

    def setUp(self):

        self.url_generar = reverse(
            "api_inteligencia_artificial:generar",
            args=[self.incidencia.pk],
        )

        self.url_historial = reverse(
            "api_inteligencia_artificial:historial",
            args=[self.incidencia.pk],
        )

        self.resultado = ResultadoAnalisisIA(
            categoria_sugerida="Redes y conectividad",
            prioridad_sugerida="media",
            acciones_recomendadas=[
                "Verificar la configuración de red.",
                "Comprobar la dirección IP.",
                "Revisar la disponibilidad del servicio.",
            ],
        )

        simulacion = patch(
            "inteligencia_artificial.services.analizar_incidencia",
            return_value=self.resultado,
        )

        self.servicio_simulado = simulacion.start()
        self.addCleanup(simulacion.stop)

    def autenticar_soporte(self):

        self.client.force_login(self.soporte)

    def generar_analisis(self):

        self.autenticar_soporte()

        return self.client.post(
            self.url_generar,
            {},
            format="json",
        )

    # IA-01
    def test_01_anonimo_no_consulta_historial(self):

        respuesta = self.client.get(self.url_historial)

        self.assertEqual(respuesta.status_code, 403)
        self.servicio_simulado.assert_not_called()

    # IA-02
    def test_02_anonimo_no_genera_analisis(self):

        respuesta = self.client.post(
            self.url_generar, {}, format="json"
        )

        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(AnalisisIA.objects.count(), 0)
        self.servicio_simulado.assert_not_called()

    # IA-03
    def test_03_solicitante_no_consulta_historial(self):

        self.client.force_login(self.solicitante)

        respuesta = self.client.get(self.url_historial)

        self.assertEqual(respuesta.status_code, 403)

    # IA-04
    def test_04_solicitante_no_genera_analisis(self):

        self.client.force_login(self.solicitante)

        respuesta = self.client.post(
            self.url_generar, {}, format="json"
        )

        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(AnalisisIA.objects.count(), 0)
        self.servicio_simulado.assert_not_called()

    # IA-05
    def test_05_usuario_sin_perfil_no_genera_analisis(self):

        self.client.force_login(self.sin_perfil)

        respuesta = self.client.post(
            self.url_generar, {}, format="json"
        )

        self.assertEqual(respuesta.status_code, 403)
        self.servicio_simulado.assert_not_called()

    # IA-06
    def test_06_soporte_consulta_historial_vacio(self):

        self.autenticar_soporte()

        respuesta = self.client.get(self.url_historial)

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data, [])
        self.servicio_simulado.assert_not_called()

    # IA-07
    def test_07_soporte_genera_analisis(self):

        respuesta = self.generar_analisis()

        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(AnalisisIA.objects.count(), 1)

        analisis = AnalisisIA.objects.get()

        self.assertEqual(analisis.incidencia, self.incidencia)
        self.assertEqual(analisis.solicitado_por, self.soporte)
        self.assertEqual(
            analisis.categoria_sugerida,
            self.resultado.categoria_sugerida,
        )
        self.assertEqual(analisis.prioridad_sugerida, "media")
        self.assertEqual(
            analisis.acciones_recomendadas,
            self.resultado.acciones_recomendadas,
        )
        self.assertEqual(
            analisis.modelo_utilizado,
            "modelo-simulado",
        )
        self.assertEqual(respuesta.data["id"], analisis.pk)
        self.assertEqual(
            respuesta.data["solicitado_por_nombre"],
            self.soporte.username,
        )

        self.servicio_simulado.assert_called_once()

    # IA-08
    def test_08_analisis_no_modifica_incidencia(self):

        datos_originales = Incidencia.objects.filter(
            pk=self.incidencia.pk
        ).values().get()

        respuesta = self.generar_analisis()

        self.assertEqual(respuesta.status_code, 201)

        datos_finales = Incidencia.objects.filter(
            pk=self.incidencia.pk
        ).values().get()

        self.assertEqual(datos_originales, datos_finales)

    # IA-09
    def test_09_conservacion_historial(self):

        primero = self.generar_analisis()
        segundo = self.generar_analisis()

        self.assertEqual(primero.status_code, 201)
        self.assertEqual(segundo.status_code, 201)
        self.assertNotEqual(
            primero.data["id"],
            segundo.data["id"],
        )

        self.assertEqual(
            AnalisisIA.objects.filter(
                incidencia=self.incidencia
            ).count(),
            2,
        )

    # IA-10
    def test_10_historial_mas_reciente_primero(self):

        primero = self.generar_analisis()
        segundo = self.generar_analisis()

        self.assertEqual(primero.status_code, 201)
        self.assertEqual(segundo.status_code, 201)

        respuesta = self.client.get(self.url_historial)

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(len(respuesta.data), 2)
        self.assertEqual(
            respuesta.data[0]["id"],
            segundo.data["id"],
        )
        self.assertEqual(
            respuesta.data[1]["id"],
            primero.data["id"],
        )

    # IA-11
    def test_11_historial_excluye_otras_incidencias(self):

        primero = self.generar_analisis()

        url_otra = reverse(
            "api_inteligencia_artificial:generar",
            args=[self.otra_incidencia.pk],
        )

        segundo = self.client.post(
            url_otra, {}, format="json"
        )

        self.assertEqual(primero.status_code, 201)
        self.assertEqual(segundo.status_code, 201)

        respuesta = self.client.get(self.url_historial)

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(len(respuesta.data), 1)
        self.assertEqual(
            respuesta.data[0]["id"],
            primero.data["id"],
        )

    # IA-12
    def test_12_generar_incidencia_inexistente(self):

        self.autenticar_soporte()

        url = reverse(
            "api_inteligencia_artificial:generar",
            args=[999999],
        )

        respuesta = self.client.post(
            url, {}, format="json"
        )

        self.assertEqual(respuesta.status_code, 404)
        self.servicio_simulado.assert_not_called()

    # IA-13
    def test_13_historial_incidencia_inexistente(self):

        self.autenticar_soporte()

        url = reverse(
            "api_inteligencia_artificial:historial",
            args=[999999],
        )

        respuesta = self.client.get(url)

        self.assertEqual(respuesta.status_code, 404)

    # IA-14
    def test_14_rechazo_campos_no_permitidos(self):

        self.autenticar_soporte()

        respuesta = self.client.post(
            self.url_generar,
            {
                "prioridad_sugerida": "alta",
                "solicitado_por": self.solicitante.pk,
            },
            format="json",
        )

        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(AnalisisIA.objects.count(), 0)
        self.servicio_simulado.assert_not_called()

    # IA-15
    def test_15_error_servicio_externo(self):

        self.servicio_simulado.side_effect = ErrorServicioIA(
            "No fue posible obtener una respuesta."
        )

        respuesta = self.generar_analisis()

        self.assertEqual(respuesta.status_code, 503)
        self.assertEqual(AnalisisIA.objects.count(), 0)
        self.assertEqual(
            respuesta.data["detalle"],
            "No fue posible obtener una respuesta.",
        )

    # IA-16
    def test_16_metodo_get_no_permitido(self):

        self.autenticar_soporte()

        respuesta = self.client.get(self.url_generar)

        self.assertEqual(respuesta.status_code, 405)
        self.servicio_simulado.assert_not_called()

    # IA-17
    def test_17_post_sin_token_csrf(self):

        cliente = APIClient(enforce_csrf_checks=True)
        cliente.force_login(self.soporte)

        respuesta = cliente.post(
            self.url_generar, {}, format="json"
        )

        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(AnalisisIA.objects.count(), 0)
        self.servicio_simulado.assert_not_called()

    # IA-18
    def test_18_post_con_token_csrf_valido(self):

        cliente = APIClient(enforce_csrf_checks=True)
        cliente.force_login(self.soporte)

        cliente.get(reverse("incidencias:dashboard"))

        token = cliente.cookies["csrftoken"].value

        respuesta = cliente.post(
            self.url_generar,
            {},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(AnalisisIA.objects.count(), 1)
        self.servicio_simulado.assert_called_once()

    # IA-19
    def test_19_rechazo_lista_vacia(self):

        self.autenticar_soporte()

        respuesta = self.client.post(
            self.url_generar,
            [],
            format="json",
        )

        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(AnalisisIA.objects.count(), 0)
        self.servicio_simulado.assert_not_called()

    # IA-20
    def test_20_rechazo_valores_json_no_permitidos(self):

        self.autenticar_soporte()

        for contenido in ["false", "0", "null", '""']:

            with self.subTest(contenido=contenido):

                respuesta = self.client.generic(
                    "POST",
                    self.url_generar,
                    contenido,
                    content_type="application/json",
                )

                self.assertEqual(
                    respuesta.status_code,
                    400,
                )

        self.assertEqual(AnalisisIA.objects.count(), 0)
        self.servicio_simulado.assert_not_called()

    # IA-21
    def test_21_rechazo_json_malformado(self):

        self.autenticar_soporte()

        respuesta = self.client.generic(
            "POST",
            self.url_generar,
            '{"campo":',
            content_type="application/json",
        )

        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(AnalisisIA.objects.count(), 0)
        self.servicio_simulado.assert_not_called()
