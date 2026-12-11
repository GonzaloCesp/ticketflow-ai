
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
