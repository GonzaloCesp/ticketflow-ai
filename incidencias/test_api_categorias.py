
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from .models import Categoria, Incidencia


Usuario = get_user_model()


class PruebasAPICategorias(APITestCase):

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

        cls.usuario_sin_perfil = Usuario.objects.create_user(
            username="usuario_sin_perfil",
            password="ClavePrueba123!",
        )

        cls.categoria_activa = Categoria.objects.create(
            nombre="Hardware",
            descripcion="Problemas de hardware.",
            activa=True,
        )

        cls.categoria_inactiva = Categoria.objects.create(
            nombre="Software",
            descripcion="Problemas de software.",
            activa=False,
        )

        cls.incidencia = Incidencia.objects.create(
            solicitante=cls.solicitante,
            categoria=cls.categoria_activa,
            titulo="Problema con el equipo",
            descripcion="El equipo presenta fallas de funcionamiento.",
        )

    def setUp(self):
        self.url_lista = reverse(
            "api_categorias:lista_creacion"
        )

        self.url_activa = reverse(
            "api_categorias:detalle",
            args=[self.categoria_activa.pk],
        )

        self.url_inactiva = reverse(
            "api_categorias:detalle",
            args=[self.categoria_inactiva.pk],
        )

    def test_cat_01_acceso_sin_autenticacion(self):
        respuesta = self.client.get(self.url_lista)

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_cat_02_solicitante_lista_categorias_activas(self):
        self.client.force_login(self.solicitante)

        respuesta = self.client.get(self.url_lista)

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        identificadores = [
            categoria["id"]
            for categoria in respuesta.data
        ]

        self.assertIn(
            self.categoria_activa.pk,
            identificadores,
        )

        self.assertNotIn(
            self.categoria_inactiva.pk,
            identificadores,
        )

        self.assertEqual(len(identificadores), 1)

    def test_cat_03_solicitante_consulta_categoria_activa(self):
        self.client.force_login(self.solicitante)

        respuesta = self.client.get(self.url_activa)

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            respuesta.data["id"],
            self.categoria_activa.pk,
        )

    def test_cat_04_solicitante_consulta_categoria_inactiva(self):
        self.client.force_login(self.solicitante)

        respuesta = self.client.get(self.url_inactiva)

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_cat_05_solicitante_no_puede_crear(self):
        self.client.force_login(self.solicitante)

        respuesta = self.client.post(
            self.url_lista,
            {"nombre": "Nueva categoria"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertEqual(Categoria.objects.count(), 2)

    def test_cat_06_solicitante_no_puede_modificar(self):
        self.client.force_login(self.solicitante)

        respuesta = self.client.patch(
            self.url_activa,
            {"nombre": "Nombre modificado"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.categoria_activa.refresh_from_db()

        self.assertEqual(
            self.categoria_activa.nombre,
            "Hardware",
        )

    def test_cat_07_soporte_lista_todas_las_categorias(self):
        self.client.force_login(self.soporte)

        respuesta = self.client.get(self.url_lista)

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        identificadores = {
            categoria["id"]
            for categoria in respuesta.data
        }

        self.assertEqual(
            identificadores,
            {
                self.categoria_activa.pk,
                self.categoria_inactiva.pk,
            },
        )

    def test_cat_08_soporte_consulta_categoria_inactiva(self):
        self.client.force_login(self.soporte)

        respuesta = self.client.get(self.url_inactiva)

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.assertFalse(respuesta.data["activa"])

    def test_cat_09_soporte_crea_categoria(self):
        self.client.force_login(self.soporte)

        respuesta = self.client.post(
            self.url_lista,
            {
                "nombre": "Redes",
                "descripcion": "Problemas de conectividad.",
                "activa": True,
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_201_CREATED,
        )

        categoria = Categoria.objects.get(
            pk=respuesta.data["id"]
        )

        self.assertEqual(categoria.nombre, "Redes")
        self.assertTrue(categoria.activa)

    def test_cat_10_rechaza_nombre_vacio(self):
        self.client.force_login(self.soporte)

        respuesta = self.client.post(
            self.url_lista,
            {"nombre": "   "},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("nombre", respuesta.data)
        self.assertEqual(Categoria.objects.count(), 2)

    def test_cat_11_rechaza_nombre_duplicado(self):
        self.client.force_login(self.soporte)

        respuesta = self.client.post(
            self.url_lista,
            {"nombre": "Hardware"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("nombre", respuesta.data)
        self.assertEqual(Categoria.objects.count(), 2)

    def test_cat_12_rechaza_duplicado_sin_distinguir_mayusculas(self):
        self.client.force_login(self.soporte)

        respuesta = self.client.post(
            self.url_lista,
            {"nombre": "hArDwArE"},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("nombre", respuesta.data)
        self.assertEqual(Categoria.objects.count(), 2)

    def test_cat_13_soporte_actualiza_categoria(self):
        self.client.force_login(self.soporte)

        respuesta = self.client.patch(
            self.url_activa,
            {
                "nombre": "Equipamiento",
                "descripcion": "Problemas de equipos fisicos.",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.categoria_activa.refresh_from_db()

        self.assertEqual(
            self.categoria_activa.nombre,
            "Equipamiento",
        )

        self.assertEqual(
            self.categoria_activa.descripcion,
            "Problemas de equipos fisicos.",
        )

        self.assertTrue(self.categoria_activa.activa)

    def test_cat_14_soporte_desactiva_categoria(self):
        self.client.force_login(self.soporte)

        respuesta = self.client.patch(
            self.url_activa,
            {"activa": False},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.categoria_activa.refresh_from_db()

        self.assertFalse(self.categoria_activa.activa)

    def test_cat_15_soporte_reactiva_categoria(self):
        self.client.force_login(self.soporte)

        respuesta = self.client.patch(
            self.url_inactiva,
            {"activa": True},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.categoria_inactiva.refresh_from_db()

        self.assertTrue(self.categoria_inactiva.activa)

    def test_cat_16_rechaza_modificacion_identificador(self):
        self.client.force_login(self.soporte)

        respuesta = self.client.patch(
            self.url_activa,
            {"id": 999},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("id", respuesta.data)

        self.assertTrue(
            Categoria.objects.filter(
                pk=self.categoria_activa.pk
            ).exists()
        )

    def test_cat_17_no_permite_eliminar_categoria(self):
        self.client.force_login(self.soporte)

        respuesta = self.client.delete(self.url_activa)

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertTrue(
            Categoria.objects.filter(
                pk=self.categoria_activa.pk
            ).exists()
        )

    def test_cat_18_categoria_inexistente(self):
        self.client.force_login(self.soporte)

        url = reverse(
            "api_categorias:detalle",
            args=[999999],
        )

        respuesta = self.client.get(url)

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_cat_19_usuario_sin_perfil_no_autorizado(self):
        self.client.force_login(self.usuario_sin_perfil)

        respuesta = self.client.get(self.url_lista)

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_cat_20_desactivacion_conserva_incidencias(self):
        self.client.force_login(self.soporte)

        respuesta = self.client.patch(
            self.url_activa,
            {"activa": False},
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            status.HTTP_200_OK,
        )

        self.categoria_activa.refresh_from_db()
        self.incidencia.refresh_from_db()

        self.assertFalse(self.categoria_activa.activa)

        self.assertEqual(
            self.incidencia.categoria_id,
            self.categoria_activa.pk,
        )

        self.assertTrue(
            Incidencia.objects.filter(
                pk=self.incidencia.pk
            ).exists()
        )
