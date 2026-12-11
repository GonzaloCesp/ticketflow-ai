
from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import Categoria, Incidencia
from .serializers import (
    CategoriaSerializer,
    IncidenciaListaSerializer,
    IncidenciaDetalleSerializer,
    IncidenciaCreacionSerializer,
    IncidenciaSolicitanteSerializer,
    IncidenciaSoporteSerializer,
)

from django.contrib.auth.models import AnonymousUser, Group
from django.utils import timezone
from rest_framework.test import APIRequestFactory

from inteligencia_artificial.permissions import PermisoAnalisisIA

from .permissions import PermisoIncidencias, PermisoCategorias
from .selectors import (
    obtener_incidencias_visibles,
    obtener_categorias_visibles,
)


class PruebasSerializadores(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.usuario = get_user_model().objects.create_user(
            username="solicitante_prueba"
        )

        cls.categoria = Categoria.objects.create(
            nombre="Hardware",
            descripcion="Problemas relacionados con equipos.",
            activa=True,
        )

        cls.categoria_inactiva = Categoria.objects.create(
            nombre="Categoria inactiva",
            activa=False,
        )

        cls.incidencia = Incidencia.objects.create(
            solicitante=cls.usuario,
            titulo="Problema de conectividad",
            descripcion="El equipo no puede conectarse a la red.",
        )

    def test_ser_01_serializacion_categoria(self):
        datos = CategoriaSerializer(self.categoria).data

        self.assertEqual(datos["id"], self.categoria.pk)
        self.assertEqual(datos["nombre"], "Hardware")
        self.assertTrue(datos["activa"])

    def test_ser_02_categoria_valida(self):
        serializador = CategoriaSerializer(data={
            "nombre": "  Impresoras  ",
            "descripcion": "  Problemas de impresion.  ",
        })

        self.assertTrue(
            serializador.is_valid(),
            serializador.errors
        )

        self.assertEqual(
            serializador.validated_data["nombre"],
            "Impresoras"
        )

        self.assertEqual(
            serializador.validated_data["descripcion"],
            "Problemas de impresion."
        )

    def test_ser_03_categoria_duplicada(self):
        serializador = CategoriaSerializer(data={
            "nombre": "  HARDWARE  ",
        })

        self.assertFalse(serializador.is_valid())
        self.assertIn("nombre", serializador.errors)

    def test_ser_04_nombre_vacio(self):
        serializador = CategoriaSerializer(data={
            "nombre": "   ",
        })

        self.assertFalse(serializador.is_valid())
        self.assertIn("nombre", serializador.errors)

    def test_ser_05_descripcion_categoria_extensa(self):
        serializador = CategoriaSerializer(data={
            "nombre": "Impresoras",
            "descripcion": "a" * 501,
        })

        self.assertFalse(serializador.is_valid())
        self.assertIn("descripcion", serializador.errors)

    def test_ser_06_actualizacion_categoria(self):
        serializador = CategoriaSerializer(
            self.categoria,
            data={
                "nombre": "Hardware",
                "descripcion": "Descripcion actualizada.",
            },
            partial=True,
        )

        self.assertTrue(
            serializador.is_valid(),
            serializador.errors
        )

        serializador.save()
        self.categoria.refresh_from_db()

        self.assertEqual(self.categoria.nombre, "Hardware")
        self.assertEqual(
            self.categoria.descripcion,
            "Descripcion actualizada."
        )

    def test_ser_07_creacion_incidencia_valida(self):
        serializador = IncidenciaCreacionSerializer(data={
            "titulo": "  Error de software  ",
            "descripcion": "  La aplicacion no puede iniciarse.  ",
        })

        self.assertTrue(
            serializador.is_valid(),
            serializador.errors
        )

        incidencia = serializador.save(
            solicitante=self.usuario
        )

        incidencia.refresh_from_db()

        self.assertEqual(
            incidencia.titulo,
            "Error de software"
        )

        self.assertEqual(
            incidencia.descripcion,
            "La aplicacion no puede iniciarse."
        )

        self.assertEqual(
            incidencia.solicitante,
            self.usuario
        )

        self.assertEqual(
            incidencia.estado,
            Incidencia.Estado.PENDIENTE
        )

        self.assertIsNone(incidencia.categoria)
        self.assertEqual(incidencia.prioridad, "")
        self.assertEqual(incidencia.resolucion, "")
        self.assertIsNone(incidencia.resuelta_en)
        self.assertIsNotNone(incidencia.creada_en)

    def test_ser_08_textos_demasiado_cortos(self):
        serializador = IncidenciaCreacionSerializer(data={
            "titulo": "Red",
            "descripcion": "Error",
        })

        self.assertFalse(serializador.is_valid())
        self.assertIn("titulo", serializador.errors)
        self.assertIn("descripcion", serializador.errors)

        self.assertEqual(
            len(serializador.errors["descripcion"]),
            1
        )

    def test_ser_09_textos_demasiado_extensos(self):
        serializador = IncidenciaCreacionSerializer(data={
            "titulo": "a" * 151,
            "descripcion": "a" * 2001,
        })

        self.assertFalse(serializador.is_valid())
        self.assertIn("titulo", serializador.errors)
        self.assertIn("descripcion", serializador.errors)

    def test_ser_10_campos_protegidos_creacion(self):
        serializador = IncidenciaCreacionSerializer(data={
            "titulo": "Problema de software",
            "descripcion": "La aplicacion presenta errores.",
            "solicitante": 999,
            "estado": "resuelta",
            "prioridad": "alta",
        })

        self.assertFalse(serializador.is_valid())
        self.assertIn("solicitante", serializador.errors)
        self.assertIn("estado", serializador.errors)
        self.assertIn("prioridad", serializador.errors)

    def test_ser_11_actualizacion_parcial_solicitante(self):
        descripcion_original = self.incidencia.descripcion

        serializador = IncidenciaSolicitanteSerializer(
            self.incidencia,
            data={"titulo": "Titulo actualizado"},
            partial=True,
        )

        self.assertTrue(
            serializador.is_valid(),
            serializador.errors
        )

        serializador.save()
        self.incidencia.refresh_from_db()

        self.assertEqual(
            self.incidencia.titulo,
            "Titulo actualizado"
        )

        self.assertEqual(
            self.incidencia.descripcion,
            descripcion_original
        )

    def test_ser_12_clasificacion_por_solicitante(self):
        serializador = IncidenciaSolicitanteSerializer(
            self.incidencia,
            data={
                "categoria": self.categoria.pk,
                "prioridad": "alta",
            },
            partial=True,
        )

        self.assertFalse(serializador.is_valid())
        self.assertIn("categoria", serializador.errors)
        self.assertIn("prioridad", serializador.errors)

    def test_ser_13_actualizacion_soporte_valida(self):
        serializador = IncidenciaSoporteSerializer(
            self.incidencia,
            data={
                "categoria": self.categoria.pk,
                "prioridad": "alta",
                "estado": "en_proceso",
            },
            partial=True,
        )

        self.assertTrue(
            serializador.is_valid(),
            serializador.errors
        )

        serializador.save()
        self.incidencia.refresh_from_db()

        self.assertEqual(
            self.incidencia.categoria,
            self.categoria
        )

        self.assertEqual(self.incidencia.prioridad, "alta")
        self.assertEqual(self.incidencia.estado, "en_proceso")

    def test_ser_14_estado_prioridad_invalidos(self):
        serializador = IncidenciaSoporteSerializer(data={
            "estado": "cerrada",
            "prioridad": "urgente",
        })

        self.assertFalse(serializador.is_valid())
        self.assertIn("estado", serializador.errors)
        self.assertIn("prioridad", serializador.errors)

    def test_ser_15_categoria_inexistente(self):
        serializador = IncidenciaSoporteSerializer(data={
            "categoria": 999999,
        })

        self.assertFalse(serializador.is_valid())
        self.assertIn("categoria", serializador.errors)

    def test_ser_16_categoria_inactiva(self):
        serializador = IncidenciaSoporteSerializer(data={
            "categoria": self.categoria_inactiva.pk,
        })

        self.assertFalse(serializador.is_valid())
        self.assertIn("categoria", serializador.errors)

    def test_ser_17_modificacion_titulo_por_soporte(self):
        serializador = IncidenciaSoporteSerializer(
            self.incidencia,
            data={"titulo": "Titulo modificado"},
            partial=True,
        )

        self.assertFalse(serializador.is_valid())
        self.assertIn("titulo", serializador.errors)

    def test_ser_18_resolucion_extensa(self):
        serializador = IncidenciaSoporteSerializer(data={
            "resolucion": "a" * 2001,
        })

        self.assertFalse(serializador.is_valid())
        self.assertIn("resolucion", serializador.errors)

    def test_ser_19_serializacion_listado(self):
        datos = IncidenciaListaSerializer(
            self.incidencia
        ).data

        self.assertEqual(len(datos), 12)
        self.assertEqual(datos["estado_display"], "Pendiente")
        self.assertEqual(
            datos["prioridad_display"],
            "Sin asignar"
        )

        self.assertIsNone(datos["categoria_nombre"])
        self.assertNotIn("descripcion", datos)
        self.assertNotIn("resolucion", datos)
        self.assertNotIn("password", datos)
        self.assertNotIn("email", datos)

    def test_ser_20_serializacion_detalle(self):
        datos = IncidenciaDetalleSerializer(
            self.incidencia
        ).data

        self.assertEqual(len(datos), 15)
        self.assertEqual(
            datos["descripcion"],
            self.incidencia.descripcion
        )

        self.assertEqual(datos["resolucion"], "")
        self.assertIsNone(datos["resuelta_en"])
        self.assertNotIn("password", datos)
        self.assertNotIn("email", datos)

    def test_ser_21_modificacion_id_categoria(self):
        serializador = CategoriaSerializer(
            self.categoria,
            data={"id": 999},
            partial=True,
        )

        self.assertFalse(serializador.is_valid())
        self.assertIn("id", serializador.errors)


class PruebasPermisos(TestCase):

    @classmethod
    def setUpTestData(cls):
        grupo_solicitantes = Group.objects.create(
            name="Solicitantes"
        )

        grupo_soporte = Group.objects.create(
            name="Soporte"
        )

        Usuario = get_user_model()

        cls.solicitante = Usuario.objects.create_user(
            username="solicitante_prueba"
        )

        cls.otro_solicitante = Usuario.objects.create_user(
            username="otro_solicitante"
        )

        cls.soporte = Usuario.objects.create_user(
            username="soporte_prueba"
        )

        cls.inactivo = Usuario.objects.create_user(
            username="usuario_inactivo",
            is_active=False,
        )

        cls.sin_perfil = Usuario.objects.create_user(
            username="usuario_sin_perfil"
        )

        cls.ambos_perfiles = Usuario.objects.create_user(
            username="usuario_ambos_perfiles"
        )

        cls.solicitante.groups.add(grupo_solicitantes)
        cls.otro_solicitante.groups.add(grupo_solicitantes)
        cls.soporte.groups.add(grupo_soporte)
        cls.inactivo.groups.add(grupo_solicitantes)

        cls.ambos_perfiles.groups.add(
            grupo_solicitantes,
            grupo_soporte,
        )

        cls.categoria_activa = Categoria.objects.create(
            nombre="Hardware",
            activa=True,
        )

        cls.categoria_inactiva = Categoria.objects.create(
            nombre="Categoria inactiva",
            activa=False,
        )

        cls.incidencia_propia = Incidencia.objects.create(
            solicitante=cls.solicitante,
            titulo="Problema de conectividad",
            descripcion="El equipo no se conecta a la red.",
        )

        cls.incidencia_ajena = Incidencia.objects.create(
            solicitante=cls.otro_solicitante,
            titulo="Error de software",
            descripcion="La aplicacion no puede iniciarse.",
        )

        cls.incidencia_en_proceso = Incidencia.objects.create(
            solicitante=cls.solicitante,
            titulo="Problema de hardware",
            descripcion="El equipo presenta fallos de inicio.",
            estado=Incidencia.Estado.EN_PROCESO,
        )

        cls.incidencia_resuelta = Incidencia.objects.create(
            solicitante=cls.solicitante,
            titulo="Problema de acceso",
            descripcion="El usuario no puede iniciar sesion.",
            estado=Incidencia.Estado.RESUELTA,
            resolucion="Se restablecio el acceso.",
            resuelta_en=timezone.now(),
        )

    def setUp(self):
        self.factory = APIRequestFactory()
        self.permiso_incidencias = PermisoIncidencias()
        self.permiso_categorias = PermisoCategorias()
        self.permiso_ia = PermisoAnalisisIA()

    def crear_solicitud(self, usuario, metodo):
        solicitud = self.factory.generic(metodo, "/")
        solicitud.user = usuario

        return solicitud

    def test_per_01_permisos_generales_solicitante(self):
        for metodo in ("GET", "HEAD", "OPTIONS", "POST", "PATCH"):
            with self.subTest(metodo=metodo):
                solicitud = self.crear_solicitud(
                    self.solicitante,
                    metodo,
                )

                self.assertTrue(
                    self.permiso_incidencias.has_permission(
                        solicitud, None
                    )
                )

        for metodo in ("PUT", "DELETE"):
            with self.subTest(metodo=metodo):
                solicitud = self.crear_solicitud(
                    self.solicitante,
                    metodo,
                )

                self.assertFalse(
                    self.permiso_incidencias.has_permission(
                        solicitud, None
                    )
                )

    def test_per_02_permisos_generales_soporte(self):
        for metodo in (
            "GET", "HEAD", "OPTIONS", "POST", "PATCH", "DELETE"
        ):
            with self.subTest(metodo=metodo):
                solicitud = self.crear_solicitud(
                    self.soporte,
                    metodo,
                )

                self.assertTrue(
                    self.permiso_incidencias.has_permission(
                        solicitud, None
                    )
                )

        solicitud = self.crear_solicitud(self.soporte, "PUT")

        self.assertFalse(
            self.permiso_incidencias.has_permission(
                solicitud, None
            )
        )

    def comprobar_acceso_rechazado(self, usuario):
        permisos = (
            self.permiso_incidencias,
            self.permiso_categorias,
            self.permiso_ia,
        )

        for permiso in permisos:
            for metodo in ("GET", "POST", "PATCH", "DELETE"):
                with self.subTest(
                    permiso=permiso.__class__.__name__,
                    metodo=metodo,
                ):
                    solicitud = self.crear_solicitud(
                        usuario,
                        metodo,
                    )

                    self.assertFalse(
                        permiso.has_permission(solicitud, None)
                    )

    def test_per_03_usuario_anonimo(self):
        self.comprobar_acceso_rechazado(AnonymousUser())

    def test_per_04_usuario_inactivo(self):
        self.comprobar_acceso_rechazado(self.inactivo)

    def test_per_05_usuario_sin_perfil(self):
        self.comprobar_acceso_rechazado(self.sin_perfil)

    def test_per_06_usuario_ambos_perfiles(self):
        self.comprobar_acceso_rechazado(self.ambos_perfiles)

    def test_per_07_consulta_incidencia_propia(self):
        solicitud = self.crear_solicitud(
            self.solicitante, "GET"
        )

        self.assertTrue(
            self.permiso_incidencias.has_object_permission(
                solicitud,
                None,
                self.incidencia_propia,
            )
        )

    def test_per_08_consulta_incidencia_ajena(self):
        solicitud = self.crear_solicitud(
            self.solicitante, "GET"
        )

        self.assertFalse(
            self.permiso_incidencias.has_object_permission(
                solicitud,
                None,
                self.incidencia_ajena,
            )
        )

    def test_per_09_edicion_incidencia_propia_pendiente(self):
        solicitud = self.crear_solicitud(
            self.solicitante, "PATCH"
        )

        self.assertTrue(
            self.permiso_incidencias.has_object_permission(
                solicitud,
                None,
                self.incidencia_propia,
            )
        )

        self.assertFalse(
            self.permiso_incidencias.has_object_permission(
                solicitud,
                None,
                self.incidencia_ajena,
            )
        )

    def test_per_10_edicion_incidencia_no_pendiente(self):
        solicitud = self.crear_solicitud(
            self.solicitante, "PATCH"
        )

        for incidencia in (
            self.incidencia_en_proceso,
            self.incidencia_resuelta,
        ):
            with self.subTest(estado=incidencia.estado):
                self.assertFalse(
                    self.permiso_incidencias.has_object_permission(
                        solicitud,
                        None,
                        incidencia,
                    )
                )

    def test_per_11_eliminacion_por_solicitante(self):
        solicitud = self.crear_solicitud(
            self.solicitante, "DELETE"
        )

        self.assertFalse(
            self.permiso_incidencias.has_object_permission(
                solicitud,
                None,
                self.incidencia_propia,
            )
        )

    def test_per_12_gestion_incidencias_soporte(self):
        for metodo in ("GET", "PATCH", "DELETE"):
            for incidencia in (
                self.incidencia_propia,
                self.incidencia_ajena,
                self.incidencia_en_proceso,
                self.incidencia_resuelta,
            ):
                with self.subTest(
                    metodo=metodo,
                    incidencia=incidencia.pk,
                ):
                    solicitud = self.crear_solicitud(
                        self.soporte,
                        metodo,
                    )

                    self.assertTrue(
                        self.permiso_incidencias.has_object_permission(
                            solicitud,
                            None,
                            incidencia,
                        )
                    )

    def test_per_13_categorias_solicitante(self):
        for metodo in ("GET", "HEAD", "OPTIONS"):
            solicitud = self.crear_solicitud(
                self.solicitante, metodo
            )

            self.assertTrue(
                self.permiso_categorias.has_permission(
                    solicitud, None
                )
            )

        for metodo in ("POST", "PATCH", "PUT", "DELETE"):
            solicitud = self.crear_solicitud(
                self.solicitante, metodo
            )

            self.assertFalse(
                self.permiso_categorias.has_permission(
                    solicitud, None
                )
            )

    def test_per_14_categorias_soporte(self):
        for metodo in ("GET", "HEAD", "OPTIONS", "POST", "PATCH"):
            solicitud = self.crear_solicitud(
                self.soporte, metodo
            )

            self.assertTrue(
                self.permiso_categorias.has_permission(
                    solicitud, None
                )
            )

        for metodo in ("PUT", "DELETE"):
            solicitud = self.crear_solicitud(
                self.soporte, metodo
            )

            self.assertFalse(
                self.permiso_categorias.has_permission(
                    solicitud, None
                )
            )

    def test_per_15_consulta_categorias_inactivas(self):
        solicitud = self.crear_solicitud(
            self.solicitante, "GET"
        )

        self.assertTrue(
            self.permiso_categorias.has_object_permission(
                solicitud,
                None,
                self.categoria_activa,
            )
        )

        self.assertFalse(
            self.permiso_categorias.has_object_permission(
                solicitud,
                None,
                self.categoria_inactiva,
            )
        )

        solicitud = self.crear_solicitud(
            self.soporte, "GET"
        )

        self.assertTrue(
            self.permiso_categorias.has_object_permission(
                solicitud,
                None,
                self.categoria_inactiva,
            )
        )

    def test_per_16_analisis_ia_solicitante(self):
        for metodo in ("GET", "POST"):
            solicitud = self.crear_solicitud(
                self.solicitante, metodo
            )

            self.assertFalse(
                self.permiso_ia.has_permission(
                    solicitud, None
                )
            )

    def test_per_17_analisis_ia_soporte(self):
        for metodo in ("GET", "HEAD", "OPTIONS", "POST"):
            solicitud = self.crear_solicitud(
                self.soporte, metodo
            )

            self.assertTrue(
                self.permiso_ia.has_permission(
                    solicitud, None
                )
            )

        for metodo in ("PATCH", "PUT", "DELETE"):
            solicitud = self.crear_solicitud(
                self.soporte, metodo
            )

            self.assertFalse(
                self.permiso_ia.has_permission(
                    solicitud, None
                )
            )

    def test_per_18_filtrado_incidencias_solicitante(self):
        incidencias = obtener_incidencias_visibles(
            self.solicitante
        )

        self.assertEqual(incidencias.count(), 3)

        self.assertSetEqual(
            set(incidencias.values_list("pk", flat=True)),
            {
                self.incidencia_propia.pk,
                self.incidencia_en_proceso.pk,
                self.incidencia_resuelta.pk,
            },
        )

        otras_incidencias = obtener_incidencias_visibles(
            self.otro_solicitante
        )

        self.assertEqual(otras_incidencias.count(), 1)

        self.assertEqual(
            otras_incidencias.first().pk,
            self.incidencia_ajena.pk,
        )

    def test_per_19_filtrado_incidencias_soporte(self):
        incidencias = obtener_incidencias_visibles(
            self.soporte
        )

        self.assertEqual(incidencias.count(), 4)

        self.assertSetEqual(
            set(incidencias.values_list("pk", flat=True)),
            {
                self.incidencia_propia.pk,
                self.incidencia_ajena.pk,
                self.incidencia_en_proceso.pk,
                self.incidencia_resuelta.pk,
            },
        )

    def test_per_20_filtrado_categorias_y_acceso_restringido(self):
        categorias_solicitante = obtener_categorias_visibles(
            self.solicitante
        )

        self.assertEqual(categorias_solicitante.count(), 1)

        self.assertEqual(
            categorias_solicitante.first().pk,
            self.categoria_activa.pk,
        )

        categorias_soporte = obtener_categorias_visibles(
            self.soporte
        )

        self.assertEqual(categorias_soporte.count(), 2)

        for usuario in (
            AnonymousUser(),
            self.inactivo,
            self.sin_perfil,
            self.ambos_perfiles,
        ):
            with self.subTest(usuario=str(usuario)):
                self.assertFalse(
                    obtener_incidencias_visibles(usuario).exists()
                )

                self.assertFalse(
                    obtener_categorias_visibles(usuario).exists()
                )
