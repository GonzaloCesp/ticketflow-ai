
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from .models import Categoria, Incidencia


Usuario = get_user_model()


class PruebasReglasNegocio(APITestCase):

    @classmethod
    def setUpTestData(cls):
        grupo_solicitantes = Group.objects.create(
            name="Solicitantes"
        )

        grupo_soporte = Group.objects.create(
            name="Soporte"
        )

        cls.solicitante = Usuario.objects.create_user(
            username="solicitante_prueba",
            password="ClavePrueba123!",
        )

        cls.solicitante.groups.add(grupo_solicitantes)

        cls.soporte = Usuario.objects.create_user(
            username="soporte_prueba",
            password="ClavePrueba123!",
        )

        cls.soporte.groups.add(grupo_soporte)

        cls.categoria_activa = Categoria.objects.create(
            nombre="Hardware",
            activa=True,
        )

        cls.categoria_inactiva = Categoria.objects.create(
            nombre="Software",
            activa=False,
        )

        cls.pendiente = Incidencia.objects.create(
            solicitante=cls.solicitante,
            titulo="Problema pendiente",
            descripcion="Incidencia pendiente de revision.",
        )

        cls.en_proceso = Incidencia.objects.create(
            solicitante=cls.solicitante,
            categoria=cls.categoria_activa,
            titulo="Problema en proceso",
            descripcion="Incidencia que se encuentra en revision.",
            estado=Incidencia.Estado.EN_PROCESO,
            prioridad=Incidencia.Prioridad.ALTA,
        )

        cls.resuelta = Incidencia.objects.create(
            solicitante=cls.solicitante,
            categoria=cls.categoria_activa,
            titulo="Problema resuelto",
            descripcion="Incidencia atendida correctamente.",
            estado=Incidencia.Estado.RESUELTA,
            prioridad=Incidencia.Prioridad.MEDIA,
            resolucion="Se reemplazo el componente defectuoso.",
            resuelta_en=timezone.now(),
        )

    def setUp(self):
        self.client.force_login(self.soporte)

    def obtener_url(self, incidencia):
        return reverse(
            "api_incidencias:detalle",
            args=[incidencia.pk],
        )

    def test_rn_01_pendiente_a_en_proceso(self):
        respuesta = self.client.patch(
            self.obtener_url(self.pendiente),
            {"estado": "en_proceso"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.pendiente.refresh_from_db()

        self.assertEqual(
            self.pendiente.estado,
            Incidencia.Estado.EN_PROCESO,
        )

        self.assertIsNone(self.pendiente.resuelta_en)

    def test_rn_02_pendiente_a_resuelta_no_permitido(self):
        respuesta = self.client.patch(
            self.obtener_url(self.pendiente),
            {
                "estado": "resuelta",
                "resolucion": "Problema solucionado.",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("estado", respuesta.data)

        self.pendiente.refresh_from_db()

        self.assertEqual(
            self.pendiente.estado,
            Incidencia.Estado.PENDIENTE,
        )

        self.assertIsNone(self.pendiente.resuelta_en)
        self.assertEqual(self.pendiente.resolucion, "")

    def test_rn_03_en_proceso_a_pendiente_no_permitido(self):
        respuesta = self.client.patch(
            self.obtener_url(self.en_proceso),
            {"estado": "pendiente"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("estado", respuesta.data)

        self.en_proceso.refresh_from_db()

        self.assertEqual(
            self.en_proceso.estado,
            Incidencia.Estado.EN_PROCESO,
        )

    def test_rn_04_resuelta_a_pendiente_no_permitido(self):
        fecha_original = self.resuelta.resuelta_en

        respuesta = self.client.patch(
            self.obtener_url(self.resuelta),
            {"estado": "pendiente"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("estado", respuesta.data)

        self.resuelta.refresh_from_db()

        self.assertEqual(
            self.resuelta.estado,
            Incidencia.Estado.RESUELTA,
        )

        self.assertEqual(
            self.resuelta.resuelta_en,
            fecha_original,
        )

    def test_rn_05_actualizacion_sin_cambiar_estado(self):
        respuesta = self.client.patch(
            self.obtener_url(self.en_proceso),
            {
                "estado": "en_proceso",
                "prioridad": "baja",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.en_proceso.refresh_from_db()

        self.assertEqual(
            self.en_proceso.estado,
            Incidencia.Estado.EN_PROCESO,
        )

        self.assertEqual(
            self.en_proceso.prioridad,
            Incidencia.Prioridad.BAJA,
        )

    def test_rn_06_estado_inexistente(self):
        respuesta = self.client.patch(
            self.obtener_url(self.en_proceso),
            {"estado": "cancelada"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("estado", respuesta.data)

        self.en_proceso.refresh_from_db()

        self.assertEqual(
            self.en_proceso.estado,
            Incidencia.Estado.EN_PROCESO,
        )

    def test_rn_07_resolucion_valida(self):
        inicio = timezone.now()

        respuesta = self.client.patch(
            self.obtener_url(self.en_proceso),
            {
                "estado": "resuelta",
                "resolucion": "Se reparo el equipo afectado.",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.en_proceso.refresh_from_db()

        self.assertEqual(
            self.en_proceso.estado,
            Incidencia.Estado.RESUELTA,
        )

        self.assertEqual(
            self.en_proceso.resolucion,
            "Se reparo el equipo afectado.",
        )

        self.assertIsNotNone(
            self.en_proceso.resuelta_en
        )

        self.assertGreaterEqual(
            self.en_proceso.resuelta_en,
            inicio,
        )

        self.assertLessEqual(
            self.en_proceso.resuelta_en,
            timezone.now(),
        )

    def test_rn_08_resolver_sin_solucion(self):
        respuesta = self.client.patch(
            self.obtener_url(self.en_proceso),
            {"estado": "resuelta"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("resolucion", respuesta.data)

        self.en_proceso.refresh_from_db()

        self.assertEqual(
            self.en_proceso.estado,
            Incidencia.Estado.EN_PROCESO,
        )

        self.assertIsNone(self.en_proceso.resuelta_en)

    def test_rn_09_resolver_con_solucion_vacia(self):
        respuesta = self.client.patch(
            self.obtener_url(self.en_proceso),
            {
                "estado": "resuelta",
                "resolucion": "",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("resolucion", respuesta.data)

        self.en_proceso.refresh_from_db()

        self.assertEqual(
            self.en_proceso.estado,
            Incidencia.Estado.EN_PROCESO,
        )

        self.assertIsNone(self.en_proceso.resuelta_en)

    def test_rn_10_resolver_con_espacios(self):
        respuesta = self.client.patch(
            self.obtener_url(self.en_proceso),
            {
                "estado": "resuelta",
                "resolucion": "     ",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("resolucion", respuesta.data)

        self.en_proceso.refresh_from_db()

        self.assertEqual(
            self.en_proceso.estado,
            Incidencia.Estado.EN_PROCESO,
        )

        self.assertIsNone(self.en_proceso.resuelta_en)

    def test_rn_11_reapertura_elimina_fecha_resolucion(self):
        respuesta = self.client.patch(
            self.obtener_url(self.resuelta),
            {"estado": "en_proceso"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.resuelta.refresh_from_db()

        self.assertEqual(
            self.resuelta.estado,
            Incidencia.Estado.EN_PROCESO,
        )

        self.assertIsNone(self.resuelta.resuelta_en)

    def test_rn_12_reapertura_conserva_datos(self):
        datos_originales = {
            "categoria_id": self.resuelta.categoria_id,
            "prioridad": self.resuelta.prioridad,
            "solicitante_id": self.resuelta.solicitante_id,
            "creada_en": self.resuelta.creada_en,
            "resolucion": self.resuelta.resolucion,
            "titulo": self.resuelta.titulo,
            "descripcion": self.resuelta.descripcion,
        }

        respuesta = self.client.patch(
            self.obtener_url(self.resuelta),
            {"estado": "en_proceso"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.resuelta.refresh_from_db()

        for campo, valor in datos_originales.items():
            self.assertEqual(
                getattr(self.resuelta, campo),
                valor,
            )

    def test_rn_13_volver_a_resolver_sin_confirmar(self):
        url = self.obtener_url(self.resuelta)

        reapertura = self.client.patch(
            url,
            {"estado": "en_proceso"},
            format="json",
        )

        self.assertEqual(
            reapertura.status_code,
            status.HTTP_200_OK,
        )

        respuesta = self.client.patch(
            url,
            {"estado": "resuelta"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("resolucion", respuesta.data)

        self.resuelta.refresh_from_db()

        self.assertEqual(
            self.resuelta.estado,
            Incidencia.Estado.EN_PROCESO,
        )

        self.assertIsNone(self.resuelta.resuelta_en)

    def test_rn_14_volver_a_resolver_con_solucion(self):
        url = self.obtener_url(self.resuelta)
        fecha_original = self.resuelta.resuelta_en

        reapertura = self.client.patch(
            url,
            {"estado": "en_proceso"},
            format="json",
        )

        self.assertEqual(
            reapertura.status_code,
            status.HTTP_200_OK,
        )

        respuesta = self.client.patch(
            url,
            {
                "estado": "resuelta",
                "resolucion": "Se verifico nuevamente el equipo.",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.resuelta.refresh_from_db()

        self.assertEqual(
            self.resuelta.estado,
            Incidencia.Estado.RESUELTA,
        )

        self.assertEqual(
            self.resuelta.resolucion,
            "Se verifico nuevamente el equipo.",
        )

        self.assertIsNotNone(self.resuelta.resuelta_en)

        self.assertGreater(
            self.resuelta.resuelta_en,
            fecha_original,
        )

    def test_rn_15_resuelta_no_permite_vaciar_solucion(self):
        solucion_original = self.resuelta.resolucion
        fecha_original = self.resuelta.resuelta_en

        respuesta = self.client.patch(
            self.obtener_url(self.resuelta),
            {"resolucion": ""},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.resuelta.refresh_from_db()

        self.assertEqual(
            self.resuelta.resolucion,
            solucion_original,
        )

        self.assertEqual(
            self.resuelta.estado,
            Incidencia.Estado.RESUELTA,
        )

        self.assertEqual(
            self.resuelta.resuelta_en,
            fecha_original,
        )

    def test_rn_16_actualizacion_conserva_fecha_resolucion(self):
        fecha_original = self.resuelta.resuelta_en

        respuesta = self.client.patch(
            self.obtener_url(self.resuelta),
            {"prioridad": "alta"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.resuelta.refresh_from_db()

        self.assertEqual(
            self.resuelta.estado,
            Incidencia.Estado.RESUELTA,
        )

        self.assertEqual(
            self.resuelta.prioridad,
            Incidencia.Prioridad.ALTA,
        )

        self.assertEqual(
            self.resuelta.resuelta_en,
            fecha_original,
        )

    def test_rn_17_asignar_categoria_activa(self):
        respuesta = self.client.patch(
            self.obtener_url(self.pendiente),
            {"categoria": self.categoria_activa.pk},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.pendiente.refresh_from_db()

        self.assertEqual(
            self.pendiente.categoria_id,
            self.categoria_activa.pk,
        )

    def test_rn_18_rechaza_categoria_inactiva(self):
        respuesta = self.client.patch(
            self.obtener_url(self.pendiente),
            {"categoria": self.categoria_inactiva.pk},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("categoria", respuesta.data)

        self.pendiente.refresh_from_db()

        self.assertIsNone(self.pendiente.categoria_id)

    def test_rn_19_rechaza_categoria_inexistente(self):
        respuesta = self.client.patch(
            self.obtener_url(self.pendiente),
            {"categoria": 999999},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("categoria", respuesta.data)

        self.pendiente.refresh_from_db()

        self.assertIsNone(self.pendiente.categoria_id)

    def test_rn_20_retirar_categoria_asignada(self):
        respuesta = self.client.patch(
            self.obtener_url(self.en_proceso),
            {"categoria": None},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.en_proceso.refresh_from_db()

        self.assertIsNone(self.en_proceso.categoria_id)

    def test_rn_21_rechaza_prioridad_inexistente(self):
        respuesta = self.client.patch(
            self.obtener_url(self.en_proceso),
            {"prioridad": "urgente"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("prioridad", respuesta.data)

        self.en_proceso.refresh_from_db()

        self.assertEqual(
            self.en_proceso.prioridad,
            Incidencia.Prioridad.ALTA,
        )

    def test_rn_22_retirar_prioridad_asignada(self):
        respuesta = self.client.patch(
            self.obtener_url(self.en_proceso),
            {"prioridad": ""},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.en_proceso.refresh_from_db()

        self.assertEqual(
            self.en_proceso.prioridad,
            "",
        )

    def test_rn_23_actualizar_con_categoria_desactivada(self):
        self.categoria_activa.activa = False
        self.categoria_activa.save(
            update_fields=["activa"]
        )

        respuesta = self.client.patch(
            self.obtener_url(self.en_proceso),
            {"prioridad": "media"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.en_proceso.refresh_from_db()

        self.assertEqual(
            self.en_proceso.categoria_id,
            self.categoria_activa.pk,
        )

        self.assertEqual(
            self.en_proceso.prioridad,
            Incidencia.Prioridad.MEDIA,
        )

        self.assertFalse(
            self.en_proceso.categoria.activa
        )

    def test_rn_24_solicitante_no_puede_cambiar_estado(self):
        self.client.force_login(self.solicitante)

        respuesta = self.client.patch(
            self.obtener_url(self.pendiente),
            {"estado": "en_proceso"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("estado", respuesta.data)

        self.pendiente.refresh_from_db()

        self.assertEqual(
            self.pendiente.estado,
            Incidencia.Estado.PENDIENTE,
        )
