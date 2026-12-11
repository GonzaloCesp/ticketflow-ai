
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from .models import Categoria, Incidencia


class PruebasAPIIncidencias(APITestCase):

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
            username="solicitante_api"
        )

        cls.otro_solicitante = Usuario.objects.create_user(
            username="otro_solicitante_api"
        )

        cls.soporte = Usuario.objects.create_user(
            username="soporte_api"
        )

        cls.sin_perfil = Usuario.objects.create_user(
            username="sin_perfil_api"
        )

        cls.solicitante.groups.add(grupo_solicitantes)
        cls.otro_solicitante.groups.add(grupo_solicitantes)
        cls.soporte.groups.add(grupo_soporte)

        cls.categoria = Categoria.objects.create(
            nombre="Redes y conectividad",
            activa=True,
        )

        cls.incidencia = Incidencia.objects.create(
            solicitante=cls.solicitante,
            titulo="Problema de conectividad",
            descripcion="El equipo no puede acceder a la red.",
        )

        cls.incidencia_ajena = Incidencia.objects.create(
            solicitante=cls.otro_solicitante,
            titulo="Error de software",
            descripcion="La aplicación presenta errores de inicio.",
        )

        cls.incidencia_en_proceso = Incidencia.objects.create(
            solicitante=cls.solicitante,
            titulo="Problema de hardware",
            descripcion="El equipo presenta errores de funcionamiento.",
            estado=Incidencia.Estado.EN_PROCESO,
        )

    def setUp(self):
        self.url_lista = reverse(
            "api_incidencias:lista_creacion"
        )

        self.url_detalle = self.obtener_url(
            self.incidencia
        )

        self.url_ajena = self.obtener_url(
            self.incidencia_ajena
        )

        self.url_en_proceso = self.obtener_url(
            self.incidencia_en_proceso
        )

        self.datos_validos = {
            "titulo": "Problema de acceso",
            "descripcion": "El usuario no puede acceder al sistema.",
        }

    def obtener_url(self, incidencia):
        return reverse(
            "api_incidencias:detalle",
            kwargs={"pk": incidencia.pk},
        )

    def autenticar(self, usuario):
        self.client.force_login(usuario)

    def preparar_cliente_csrf(self):
        cliente = APIClient(enforce_csrf_checks=True)

        cliente.force_login(self.solicitante)

        respuesta = cliente.get(
            reverse("incidencias:dashboard")
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn("csrftoken", cliente.cookies)

        token = cliente.cookies["csrftoken"].value

        return cliente, token

    def test_api_01_acceso_sin_autenticacion(self):
        respuesta = self.client.get(self.url_lista)

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_api_02_listado_incidencias_propias(self):
        self.autenticar(self.solicitante)

        respuesta = self.client.get(self.url_lista)

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        identificadores = {
            dato["id"] for dato in respuesta.data
        }

        self.assertSetEqual(
            identificadores,
            {
                self.incidencia.pk,
                self.incidencia_en_proceso.pk,
            },
        )

    def test_api_03_creacion_valida(self):
        self.autenticar(self.solicitante)

        respuesta = self.client.post(
            self.url_lista,
            self.datos_validos,
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_201_CREATED,
            respuesta.data,
        )

        incidencia = Incidencia.objects.get(
            pk=respuesta.data["id"]
        )

        self.assertEqual(
            incidencia.solicitante,
            self.solicitante,
        )

        self.assertEqual(
            incidencia.titulo,
            self.datos_validos["titulo"],
        )

        self.assertEqual(
            incidencia.descripcion,
            self.datos_validos["descripcion"],
        )

        self.assertEqual(
            incidencia.estado,
            Incidencia.Estado.PENDIENTE,
        )

        self.assertIsNone(incidencia.categoria)
        self.assertEqual(incidencia.prioridad, "")
        self.assertEqual(incidencia.resolucion, "")
        self.assertIsNone(incidencia.resuelta_en)
        self.assertIsNotNone(incidencia.creada_en)
        self.assertIsNotNone(incidencia.actualizada_en)

    def test_api_04_creacion_datos_invalidos(self):
        self.autenticar(self.solicitante)

        cantidad_original = Incidencia.objects.count()

        respuesta = self.client.post(
            self.url_lista,
            {
                "titulo": "Red",
                "descripcion": "Error",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("titulo", respuesta.data)
        self.assertIn("descripcion", respuesta.data)

        self.assertEqual(
            Incidencia.objects.count(),
            cantidad_original,
        )

    def test_api_05_creacion_campos_protegidos(self):
        self.autenticar(self.solicitante)

        cantidad_original = Incidencia.objects.count()

        datos = {
            **self.datos_validos,
            "solicitante": self.otro_solicitante.pk,
            "prioridad": "alta",
            "estado": "resuelta",
        }

        respuesta = self.client.post(
            self.url_lista,
            datos,
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("solicitante", respuesta.data)
        self.assertIn("prioridad", respuesta.data)
        self.assertIn("estado", respuesta.data)

        self.assertEqual(
            Incidencia.objects.count(),
            cantidad_original,
        )

    def test_api_06_consulta_incidencia_propia(self):
        self.autenticar(self.solicitante)

        respuesta = self.client.get(self.url_detalle)

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            respuesta.data["id"],
            self.incidencia.pk,
        )

        self.assertEqual(
            respuesta.data["descripcion"],
            self.incidencia.descripcion,
        )

    def test_api_07_consulta_incidencia_ajena(self):
        self.autenticar(self.solicitante)

        respuesta = self.client.get(self.url_ajena)

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_api_08_actualizacion_propia_pendiente(self):
        self.autenticar(self.solicitante)

        descripcion_original = self.incidencia.descripcion
        fecha_original = self.incidencia.creada_en

        respuesta = self.client.patch(
            self.url_detalle,
            {"titulo": "Problema de conectividad institucional"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
            respuesta.data,
        )

        self.incidencia.refresh_from_db()

        self.assertEqual(
            self.incidencia.titulo,
            "Problema de conectividad institucional",
        )

        self.assertEqual(
            self.incidencia.descripcion,
            descripcion_original,
        )

        self.assertEqual(
            self.incidencia.creada_en,
            fecha_original,
        )

    def test_api_09_actualizacion_incidencia_ajena(self):
        self.autenticar(self.solicitante)

        titulo_original = self.incidencia_ajena.titulo

        respuesta = self.client.patch(
            self.url_ajena,
            {"titulo": "Modificación no autorizada"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.incidencia_ajena.refresh_from_db()

        self.assertEqual(
            self.incidencia_ajena.titulo,
            titulo_original,
        )

    def test_api_10_prioridad_por_solicitante(self):
        self.autenticar(self.solicitante)

        respuesta = self.client.patch(
            self.url_detalle,
            {"prioridad": "alta"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("prioridad", respuesta.data)

        self.incidencia.refresh_from_db()

        self.assertEqual(
            self.incidencia.prioridad,
            "",
        )

    def test_api_11_edicion_incidencia_en_proceso(self):
        self.autenticar(self.solicitante)

        titulo_original = self.incidencia_en_proceso.titulo

        respuesta = self.client.patch(
            self.url_en_proceso,
            {"titulo": "Modificación no autorizada"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.incidencia_en_proceso.refresh_from_db()

        self.assertEqual(
            self.incidencia_en_proceso.titulo,
            titulo_original,
        )

    def test_api_12_eliminacion_por_solicitante(self):
        self.autenticar(self.solicitante)

        respuesta = self.client.delete(
            self.url_detalle
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertTrue(
            Incidencia.objects.filter(
                pk=self.incidencia.pk
            ).exists()
        )

    def test_api_13_listado_global_soporte(self):
        self.autenticar(self.soporte)

        respuesta = self.client.get(self.url_lista)

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.assertSetEqual(
            {dato["id"] for dato in respuesta.data},
            {
                self.incidencia.pk,
                self.incidencia_ajena.pk,
                self.incidencia_en_proceso.pk,
            },
        )

    def test_api_14_clasificacion_por_soporte(self):
        self.autenticar(self.soporte)

        titulo_original = self.incidencia.titulo
        descripcion_original = self.incidencia.descripcion

        respuesta = self.client.patch(
            self.url_detalle,
            {
                "categoria": self.categoria.pk,
                "prioridad": "alta",
                "estado": "en_proceso",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
            respuesta.data,
        )

        self.incidencia.refresh_from_db()

        self.assertEqual(
            self.incidencia.categoria,
            self.categoria,
        )

        self.assertEqual(
            self.incidencia.prioridad,
            "alta",
        )

        self.assertEqual(
            self.incidencia.estado,
            Incidencia.Estado.EN_PROCESO,
        )

        self.assertEqual(
            self.incidencia.titulo,
            titulo_original,
        )

        self.assertEqual(
            self.incidencia.descripcion,
            descripcion_original,
        )

        self.assertIsNone(
            self.incidencia.resuelta_en
        )

    def test_api_15_eliminacion_por_soporte(self):
        self.autenticar(self.soporte)

        respuesta = self.client.delete(
            self.url_detalle
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Incidencia.objects.filter(
                pk=self.incidencia.pk
            ).exists()
        )

        self.assertTrue(
            Incidencia.objects.filter(
                pk=self.incidencia_ajena.pk
            ).exists()
        )

    def test_api_16_consulta_incidencia_eliminada(self):
        self.autenticar(self.soporte)

        eliminacion = self.client.delete(
            self.url_detalle
        )

        self.assertEqual(
            eliminacion.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        respuesta = self.client.get(
            self.url_detalle
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_api_17_incidencia_inexistente(self):
        self.autenticar(self.soporte)

        url = reverse(
            "api_incidencias:detalle",
            kwargs={"pk": 999999},
        )

        respuesta = self.client.get(url)

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_api_18_usuario_sin_perfil(self):
        self.autenticar(self.sin_perfil)

        respuesta = self.client.get(self.url_lista)

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_api_19_metodo_put_no_autorizado(self):
        self.autenticar(self.soporte)

        respuesta = self.client.put(
            self.url_detalle,
            {"prioridad": "alta"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.incidencia.refresh_from_db()

        self.assertEqual(
            self.incidencia.prioridad,
            "",
        )

    def test_api_20_formulario_html_csrf_valido(self):
        cliente, token = self.preparar_cliente_csrf()

        datos = {
            **self.datos_validos,
            "csrfmiddlewaretoken": token,
        }

        respuesta = cliente.post(
            self.url_lista,
            datos,
            format="multipart",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_201_CREATED,
            respuesta.data,
        )

        incidencia = Incidencia.objects.get(
            pk=respuesta.data["id"]
        )

        self.assertEqual(
            incidencia.solicitante,
            self.solicitante,
        )

    def test_api_21_formulario_html_campo_protegido(self):
        cliente, token = self.preparar_cliente_csrf()

        cantidad_original = Incidencia.objects.count()

        datos = {
            **self.datos_validos,
            "csrfmiddlewaretoken": token,
            "solicitante": self.otro_solicitante.pk,
        }

        respuesta = cliente.post(
            self.url_lista,
            datos,
            format="multipart",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("solicitante", respuesta.data)

        self.assertNotIn(
            "csrfmiddlewaretoken",
            respuesta.data,
        )

        self.assertEqual(
            Incidencia.objects.count(),
            cantidad_original,
        )

    def test_api_22_formulario_html_sin_csrf(self):
        cliente, _ = self.preparar_cliente_csrf()

        cantidad_original = Incidencia.objects.count()

        respuesta = cliente.post(
            self.url_lista,
            self.datos_validos,
            format="multipart",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertEqual(
            Incidencia.objects.count(),
            cantidad_original,
        )

    def test_api_23_formulario_html_csrf_invalido(self):
        cliente, _ = self.preparar_cliente_csrf()

        cantidad_original = Incidencia.objects.count()

        datos = {
            **self.datos_validos,
            "csrfmiddlewaretoken": "token_invalido",
        }

        respuesta = cliente.post(
            self.url_lista,
            datos,
            format="multipart",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertEqual(
            Incidencia.objects.count(),
            cantidad_original,
        )
