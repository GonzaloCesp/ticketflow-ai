from django.core.exceptions import ValidationError
from django.test import TestCase

from inteligencia_artificial.models import AnalisisIA


class PruebasModeloAnalisisIA(TestCase):

    def crear_analisis(self, **cambios):
        datos = {
            "categoria_sugerida": "Hardware",
            "prioridad_sugerida": "media",
            "modelo_utilizado": "modelo-prueba",
            "acciones_recomendadas": [
                "Comprobar conexiones.",
                "Revisar el dispositivo.",
                "Verificar funcionamiento.",
            ],
        }

        datos.update(cambios)

        return AnalisisIA(**datos)

    def comprobar_error(self, campo, valor):
        analisis = self.crear_analisis(**{campo: valor})

        with self.assertRaises(ValidationError) as contexto:
            analisis.clean()

        self.assertIn(campo, contexto.exception.message_dict)

    def test_categoria_sugerida_vacia(self):
        self.comprobar_error("categoria_sugerida", "   ")

    def test_modelo_utilizado_vacio(self):
        self.comprobar_error("modelo_utilizado", "   ")

    def test_acciones_no_son_lista(self):
        self.comprobar_error(
            "acciones_recomendadas", "Acción incorrecta"
        )

    def test_cantidad_insuficiente_acciones(self):
        self.comprobar_error(
            "acciones_recomendadas", ["Revisar equipo."]
        )

    def test_cantidad_excesiva_acciones(self):
        self.comprobar_error(
            "acciones_recomendadas",
            [f"Acción {numero}" for numero in range(6)],
        )

    def test_accion_vacia(self):
        self.comprobar_error(
            "acciones_recomendadas",
            ["Revisar equipo.", "   ", "Verificar conexión."],
        )

    def test_accion_no_textual(self):
        self.comprobar_error(
            "acciones_recomendadas",
            ["Revisar equipo.", 123, "Verificar conexión."],
        )

    def test_accion_demasiado_extensa(self):
        self.comprobar_error(
            "acciones_recomendadas",
            ["a" * 301, "Revisar equipo.", "Verificar conexión."],
        )

    def test_acciones_duplicadas(self):
        self.comprobar_error(
            "acciones_recomendadas",
            [
                "Revisar equipo.",
                " REVISAR EQUIPO. ",
                "Verificar conexión.",
            ],
        )

    def test_normalizacion_acciones(self):
        analisis = self.crear_analisis(
            acciones_recomendadas=[
                "  Comprobar conexiones.  ",
                " Revisar el dispositivo. ",
                " Verificar funcionamiento. ",
            ]
        )

        analisis.clean()

        self.assertEqual(
            analisis.acciones_recomendadas,
            [
                "Comprobar conexiones.",
                "Revisar el dispositivo.",
                "Verificar funcionamiento.",
            ],
        )
