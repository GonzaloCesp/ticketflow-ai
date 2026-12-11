
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Categoria, Incidencia


User = get_user_model()


class PruebasDashboard(TestCase):

    @classmethod
    def setUpTestData(cls):
        grupo_solicitantes = Group.objects.create(
            name="Solicitantes"
        )

        grupo_soporte = Group.objects.create(
            name="Soporte"
        )

        cls.solicitante1 = User.objects.create_user(
            username="solicitante1_test"
        )
        cls.solicitante1.groups.add(grupo_solicitantes)

        cls.solicitante2 = User.objects.create_user(
            username="solicitante2_test"
        )
        cls.solicitante2.groups.add(grupo_solicitantes)

        cls.solicitante3 = User.objects.create_user(
            username="solicitante3_test"
        )
        cls.solicitante3.groups.add(grupo_solicitantes)

        cls.soporte = User.objects.create_user(
            username="soporte_test"
        )
        cls.soporte.groups.add(grupo_soporte)

        cls.categoria = Categoria.objects.create(
            nombre="Redes y conectividad",
            activa=True,
        )

        cls.incidencia_pendiente = Incidencia.objects.create(
            solicitante=cls.solicitante1,
            titulo="Problema de conectividad",
            descripcion="El equipo no tiene acceso a internet.",
            estado=Incidencia.Estado.PENDIENTE,
        )

        cls.incidencia_proceso = Incidencia.objects.create(
            solicitante=cls.solicitante1,
            titulo="Interrupcion de conectividad",
            descripcion="La conexion presenta interrupciones.",
            categoria=cls.categoria,
            prioridad=Incidencia.Prioridad.ALTA,
            estado=Incidencia.Estado.EN_PROCESO,
        )

        cls.incidencia_resuelta = Incidencia.objects.create(
            solicitante=cls.solicitante2,
            titulo="Error de acceso al sistema",
            descripcion="El usuario no puede acceder al sistema.",
            prioridad=Incidencia.Prioridad.MEDIA,
            estado=Incidencia.Estado.RESUELTA,
            resolucion="Se restablecieron las credenciales.",
            resuelta_en=timezone.now(),
        )

    def setUp(self):
        self.url_dashboard = reverse(
            "incidencias:dashboard"
        )

    def consultar_dashboard(self, usuario, parametros=None):
        self.client.force_login(usuario)

        respuesta = self.client.get(
            self.url_dashboard,
            parametros or {},
        )

        self.assertEqual(respuesta.status_code, 200)

        return respuesta

    def obtener_ids(self, respuesta):
        return [
            incidencia.id
            for incidencia in respuesta.context[
                "incidencias_recientes"
            ]
        ]

    def test_dash_01_indicadores_soporte(self):
        respuesta = self.consultar_dashboard(self.soporte)

        self.assertEqual(
            respuesta.context["indicadores"],
            {
                "total": 3,
                "pendientes": 1,
                "en_proceso": 1,
                "resueltas": 1,
            },
        )

    def test_dash_02_indicadores_solicitante(self):
        respuesta = self.consultar_dashboard(
            self.solicitante1
        )

        self.assertEqual(
            respuesta.context["indicadores"],
            {
                "total": 2,
                "pendientes": 1,
                "en_proceso": 1,
                "resueltas": 0,
            },
        )

    def test_dash_03_solicitante_sin_incidencias(self):
        respuesta = self.consultar_dashboard(
            self.solicitante3
        )

        self.assertEqual(
            respuesta.context["indicadores"],
            {
                "total": 0,
                "pendientes": 0,
                "en_proceso": 0,
                "resueltas": 0,
            },
        )

        self.assertEqual(
            respuesta.context["incidencias_recientes"],
            [],
        )

        self.assertContains(
            respuesta,
            "No hay incidencias registradas",
        )

    def test_dash_04_listado_soporte(self):
        respuesta = self.consultar_dashboard(self.soporte)

        self.assertCountEqual(
            self.obtener_ids(respuesta),
            [
                self.incidencia_pendiente.id,
                self.incidencia_proceso.id,
                self.incidencia_resuelta.id,
            ],
        )

        self.assertContains(
            respuesta,
            '<th scope="col">Solicitante</th>',
            html=True,
        )

    def test_dash_05_listado_solicitante(self):
        respuesta = self.consultar_dashboard(
            self.solicitante1
        )

        self.assertCountEqual(
            self.obtener_ids(respuesta),
            [
                self.incidencia_pendiente.id,
                self.incidencia_proceso.id,
            ],
        )

        self.assertNotContains(
            respuesta,
            self.incidencia_resuelta.titulo,
        )

        self.assertNotContains(
            respuesta,
            '<th scope="col">Solicitante</th>',
            html=True,
        )

    def test_dash_06_busqueda_con_coincidencias(self):
        respuesta = self.consultar_dashboard(
            self.soporte,
            {"q": "CONECTIVIDAD"},
        )

        self.assertCountEqual(
            self.obtener_ids(respuesta),
            [
                self.incidencia_pendiente.id,
                self.incidencia_proceso.id,
            ],
        )

    def test_dash_07_busqueda_sin_coincidencias(self):
        respuesta = self.consultar_dashboard(
            self.soporte,
            {"q": "impresora"},
        )

        self.assertEqual(
            self.obtener_ids(respuesta),
            [],
        )

        self.assertContains(
            respuesta,
            "No se encontraron coincidencias",
        )

    def test_dash_08_filtro_estado(self):
        respuesta = self.consultar_dashboard(
            self.soporte,
            {"estado": Incidencia.Estado.EN_PROCESO},
        )

        self.assertEqual(
            self.obtener_ids(respuesta),
            [self.incidencia_proceso.id],
        )

    def test_dash_09_filtro_prioridad(self):
        respuesta = self.consultar_dashboard(
            self.soporte,
            {"prioridad": Incidencia.Prioridad.ALTA},
        )

        self.assertEqual(
            self.obtener_ids(respuesta),
            [self.incidencia_proceso.id],
        )

    def test_dash_10_prioridad_sin_asignar(self):
        respuesta = self.consultar_dashboard(
            self.soporte,
            {"prioridad": "sin_asignar"},
        )

        self.assertEqual(
            self.obtener_ids(respuesta),
            [self.incidencia_pendiente.id],
        )

    def test_dash_11_filtros_combinados(self):
        respuesta = self.consultar_dashboard(
            self.soporte,
            {
                "q": "conectividad",
                "estado": Incidencia.Estado.EN_PROCESO,
                "prioridad": Incidencia.Prioridad.ALTA,
            },
        )

        self.assertEqual(
            self.obtener_ids(respuesta),
            [self.incidencia_proceso.id],
        )

    def test_dash_12_parametros_invalidos(self):
        respuesta = self.consultar_dashboard(
            self.soporte,
            {
                "estado": "estado_inexistente",
                "prioridad": "prioridad_inexistente",
            },
        )

        self.assertEqual(
            respuesta.context["estado_seleccionado"],
            "",
        )

        self.assertEqual(
            respuesta.context["prioridad_seleccionada"],
            "",
        )

        self.assertEqual(
            respuesta.context["cantidad_mostrada"],
            3,
        )

        self.assertFalse(
            respuesta.context["filtros_activos"]
        )

    def test_dash_13_indicadores_independientes(self):
        respuesta = self.consultar_dashboard(
            self.soporte,
            {"estado": Incidencia.Estado.RESUELTA},
        )

        self.assertEqual(
            respuesta.context["cantidad_mostrada"],
            1,
        )

        self.assertEqual(
            respuesta.context["indicadores"],
            {
                "total": 3,
                "pendientes": 1,
                "en_proceso": 1,
                "resueltas": 1,
            },
        )

    def test_dash_14_busqueda_incidencias_ajenas(self):
        respuesta = self.consultar_dashboard(
            self.solicitante1,
            {"q": self.incidencia_resuelta.titulo},
        )

        self.assertEqual(
            self.obtener_ids(respuesta),
            [],
        )

        self.assertContains(
            respuesta,
            "No se encontraron coincidencias",
        )

        self.assertEqual(
            respuesta.context["indicadores"]["total"],
            2,
        )

    def test_dash_15_limite_y_orden_recientes(self):
        ids_creados = []

        for numero in range(12):
            incidencia = Incidencia.objects.create(
                solicitante=self.solicitante1,
                titulo=f"Incidencia adicional {numero}",
                descripcion="Registro adicional para pruebas.",
            )

            ids_creados.append(incidencia.id)

        respuesta = self.consultar_dashboard(self.soporte)

        self.assertEqual(
            respuesta.context["cantidad_mostrada"],
            10,
        )

        self.assertEqual(
            respuesta.context["indicadores"]["total"],
            15,
        )

        self.assertEqual(
            self.obtener_ids(respuesta),
            list(reversed(ids_creados[-10:])),
        )

    def test_dash_16_escape_contenido_html(self):
        titulo = "<script>alert('prueba')</script>"

        Incidencia.objects.create(
            solicitante=self.solicitante1,
            titulo=titulo,
            descripcion="Registro para verificar el escape HTML.",
        )

        respuesta = self.consultar_dashboard(
            self.solicitante1
        )

        self.assertNotContains(
            respuesta,
            titulo,
        )

        self.assertContains(
            respuesta,
            "&lt;script&gt;",
        )
