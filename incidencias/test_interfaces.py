
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Categoria, Incidencia


class PruebasInterfacesIncidencias(TestCase):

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
            username="solicitante_prueba"
        )

        cls.otro_solicitante = usuario.objects.create_user(
            username="otro_solicitante_prueba"
        )

        cls.soporte = usuario.objects.create_user(
            username="soporte_prueba"
        )

        cls.sin_perfil = usuario.objects.create_user(
            username="sin_perfil_prueba"
        )

        cls.solicitante.groups.add(grupo_solicitantes)
        cls.otro_solicitante.groups.add(grupo_solicitantes)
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
            titulo="Problema de autenticación",
            descripcion="El usuario no puede acceder al sistema.",
        )

        cls.en_proceso = Incidencia.objects.create(
            solicitante=cls.solicitante,
            titulo="Problema de conectividad",
            descripcion="El equipo presenta problemas de conexión.",
            estado=Incidencia.Estado.EN_PROCESO,
            categoria=cls.categoria_activa,
            prioridad=Incidencia.Prioridad.ALTA,
        )

        cls.resuelta = Incidencia.objects.create(
            solicitante=cls.solicitante,
            titulo="Problema de configuración",
            descripcion="El equipo presenta errores de configuración.",
            estado=Incidencia.Estado.RESUELTA,
            resolucion="Se corrigió la configuración del equipo.",
            resuelta_en=timezone.now(),
        )

        cls.ajena = Incidencia.objects.create(
            solicitante=cls.otro_solicitante,
            titulo="Problema de otro solicitante",
            descripcion="El usuario reporta un problema diferente.",
        )

    def url_detalle(self, incidencia):

        return reverse(
            "incidencias:detalle",
            args=[incidencia.pk],
        )

    def url_edicion(self, incidencia):

        return reverse(
            "incidencias:editar",
            args=[incidencia.pk],
        )

    def test_int_01_acceso_anonimo(self):

        urls = [
            reverse("incidencias:listado"),
            reverse("incidencias:crear"),
            self.url_detalle(self.pendiente),
            self.url_edicion(self.pendiente),
        ]

        for url in urls:

            with self.subTest(url=url):

                respuesta = self.client.get(url)

                self.assertEqual(respuesta.status_code, 302)

                self.assertTrue(
                    respuesta.url.startswith(
                        reverse("usuarios:login")
                    )
                )

    def test_int_02_usuario_sin_perfil(self):

        self.client.force_login(self.sin_perfil)

        urls = [
            reverse("incidencias:listado"),
            reverse("incidencias:crear"),
            self.url_detalle(self.pendiente),
            self.url_edicion(self.pendiente),
        ]

        for url in urls:

            with self.subTest(url=url):

                respuesta = self.client.get(url)

                self.assertEqual(respuesta.status_code, 403)

    def test_int_03_listado_solicitante(self):

        self.client.force_login(self.solicitante)

        respuesta = self.client.get(
            reverse("incidencias:listado")
        )

        self.assertEqual(respuesta.status_code, 200)

        registros = respuesta.context["pagina"].object_list

        self.assertEqual(len(registros), 3)

        self.assertTrue(
            all(
                incidencia.solicitante_id == self.solicitante.pk
                for incidencia in registros
            )
        )

        self.assertNotContains(
            respuesta,
            self.ajena.titulo,
        )

    def test_int_04_listado_soporte(self):

        self.client.force_login(self.soporte)

        respuesta = self.client.get(
            reverse("incidencias:listado")
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertEqual(
            respuesta.context["pagina"].paginator.count,
            4,
        )

        self.assertContains(respuesta, self.ajena.titulo)

    def test_int_05_listado_con_filtros(self):

        self.client.force_login(self.soporte)

        respuesta = self.client.get(
            reverse("incidencias:listado"),
            {
                "q": "conectividad",
                "estado": "en_proceso",
                "prioridad": "alta",
            },
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertEqual(
            list(respuesta.context["pagina"].object_list),
            [self.en_proceso],
        )

    def test_int_06_paginacion(self):

        Incidencia.objects.bulk_create([
            Incidencia(
                solicitante=self.solicitante,
                titulo=f"Incidencia adicional {numero}",
                descripcion="Registro para comprobar la paginación.",
            )
            for numero in range(15)
        ])

        self.client.force_login(self.solicitante)

        url = reverse("incidencias:listado")

        primera = self.client.get(url)

        segunda = self.client.get(
            url,
            {"pagina": 2},
        )

        self.assertEqual(primera.status_code, 200)
        self.assertEqual(segunda.status_code, 200)

        pagina_uno = primera.context["pagina"]
        pagina_dos = segunda.context["pagina"]

        self.assertEqual(pagina_uno.paginator.count, 18)
        self.assertEqual(pagina_uno.paginator.num_pages, 2)

        self.assertEqual(len(pagina_uno.object_list), 15)
        self.assertEqual(len(pagina_dos.object_list), 3)

        ids_uno = {
            incidencia.pk
            for incidencia in pagina_uno.object_list
        }

        ids_dos = {
            incidencia.pk
            for incidencia in pagina_dos.object_list
        }

        self.assertTrue(ids_uno.isdisjoint(ids_dos))

    def test_int_07_paginacion_con_filtros(self):

        Incidencia.objects.bulk_create([
            Incidencia(
                solicitante=self.solicitante,
                titulo=f"Registro filtrado {numero}",
                descripcion="Registro para comprobar filtros y páginas.",
            )
            for numero in range(16)
        ])

        self.client.force_login(self.solicitante)

        respuesta = self.client.get(
            reverse("incidencias:listado"),
            {
                "q": "Registro filtrado",
                "estado": "pendiente",
            },
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertEqual(
            respuesta.context["pagina"].paginator.count,
            16,
        )

        self.assertContains(
            respuesta,
            "q=Registro+filtrado&amp;estado=pendiente&amp;pagina=2",
        )

    def test_int_08_detalle_propio(self):

        self.client.force_login(self.solicitante)

        respuesta = self.client.get(
            self.url_detalle(self.pendiente)
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertContains(
            respuesta,
            self.pendiente.titulo,
        )

        self.assertContains(
            respuesta,
            self.pendiente.descripcion,
        )

        self.assertContains(
            respuesta,
            "Editar incidencia",
        )

    def test_int_09_detalle_ajeno(self):

        self.client.force_login(self.solicitante)

        respuesta = self.client.get(
            self.url_detalle(self.ajena)
        )

        self.assertEqual(respuesta.status_code, 404)

    def test_int_10_detalle_soporte(self):

        self.client.force_login(self.soporte)

        respuesta = self.client.get(
            self.url_detalle(self.ajena)
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertContains(
            respuesta,
            'id="formulario-gestion"',
        )

        self.assertContains(
            respuesta,
            'id="boton-eliminar-incidencia"',
        )

        self.assertNotContains(
            respuesta,
            "Editar incidencia",
        )

    def test_int_11_controles_restringidos(self):

        self.client.force_login(self.solicitante)

        respuesta = self.client.get(
            self.url_detalle(self.pendiente)
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertNotContains(
            respuesta,
            'id="formulario-gestion"',
        )

        self.assertNotContains(
            respuesta,
            'id="boton-eliminar-incidencia"',
        )

    def test_int_12_formulario_creacion(self):

        for usuario in [self.solicitante, self.soporte]:

            with self.subTest(usuario=usuario.username):

                self.client.force_login(usuario)

                respuesta = self.client.get(
                    reverse("incidencias:crear")
                )

                self.assertEqual(respuesta.status_code, 200)

                self.assertContains(
                    respuesta,
                    'data-metodo="POST"',
                )

                self.assertContains(
                    respuesta,
                    'name="csrfmiddlewaretoken"',
                )

    def test_int_13_edicion_propia_pendiente(self):

        self.client.force_login(self.solicitante)

        respuesta = self.client.get(
            self.url_edicion(self.pendiente)
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertTrue(
            respuesta.context["modo_edicion"]
        )

        self.assertContains(
            respuesta,
            'data-metodo="PATCH"',
        )

        self.assertContains(
            respuesta,
            self.pendiente.titulo,
        )

        self.assertContains(
            respuesta,
            self.pendiente.descripcion,
        )

    def test_int_14_edicion_ajena(self):

        self.client.force_login(self.solicitante)

        respuesta = self.client.get(
            self.url_edicion(self.ajena)
        )

        self.assertEqual(respuesta.status_code, 404)

    def test_int_15_edicion_no_pendiente(self):

        self.client.force_login(self.solicitante)

        for incidencia in [self.en_proceso, self.resuelta]:

            with self.subTest(estado=incidencia.estado):

                respuesta = self.client.get(
                    self.url_edicion(incidencia)
                )

                self.assertEqual(respuesta.status_code, 403)

                detalle = self.client.get(
                    self.url_detalle(incidencia)
                )

                self.assertNotContains(
                    detalle,
                    "Editar incidencia",
                )

    def test_int_16_edicion_textual_soporte(self):

        self.client.force_login(self.soporte)

        respuesta = self.client.get(
            self.url_edicion(self.pendiente)
        )

        self.assertEqual(respuesta.status_code, 403)

    def test_int_17_transiciones_disponibles(self):

        self.client.force_login(self.soporte)

        casos = [
            (
                self.pendiente,
                {"pendiente", "en_proceso"},
            ),
            (
                self.en_proceso,
                {"en_proceso", "resuelta"},
            ),
            (
                self.resuelta,
                {"resuelta", "en_proceso"},
            ),
        ]

        for incidencia, esperados in casos:

            with self.subTest(estado=incidencia.estado):

                respuesta = self.client.get(
                    self.url_detalle(incidencia)
                )

                self.assertEqual(respuesta.status_code, 200)

                disponibles = {
                    valor
                    for valor, etiqueta
                    in respuesta.context["estados_disponibles"]
                }

                self.assertEqual(disponibles, esperados)

    def test_int_18_categorias_activas(self):

        self.client.force_login(self.soporte)

        respuesta = self.client.get(
            self.url_detalle(self.pendiente)
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertIn(
            self.categoria_activa,
            respuesta.context["categorias_activas"],
        )

        self.assertNotIn(
            self.categoria_inactiva,
            respuesta.context["categorias_activas"],
        )

    def test_int_19_categoria_inactiva_asignada(self):

        self.pendiente.categoria = self.categoria_inactiva

        self.pendiente.save(
            update_fields=["categoria"]
        )

        self.client.force_login(self.soporte)

        respuesta = self.client.get(
            self.url_detalle(self.pendiente)
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertContains(
            respuesta,
            "Software (inactiva)",
        )

        self.assertNotIn(
            self.categoria_inactiva,
            respuesta.context["categorias_activas"],
        )

    def test_int_20_escapado_contenido_html(self):

        self.pendiente.descripcion = (
            "<script>alert('prueba')</script>"
        )

        self.pendiente.save(
            update_fields=["descripcion"]
        )

        self.client.force_login(self.solicitante)

        respuesta = self.client.get(
            self.url_detalle(self.pendiente)
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertNotContains(
            respuesta,
            "<script>alert('prueba')</script>",
        )

        self.assertContains(
            respuesta,
            "&lt;script&gt;",
        )
