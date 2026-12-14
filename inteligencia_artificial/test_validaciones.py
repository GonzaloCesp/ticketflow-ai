
import json
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase, override_settings

from pydantic import ValidationError

from incidencias.models import Categoria, Incidencia

from .schemas import ResultadoAnalisisIA
from .sanitizacion import sanitizar_texto
from .services import (
    ErrorServicioIA,
    analizar_incidencia,
    construir_prompt,
)


class PruebasEsquemaIA(SimpleTestCase):

    def setUp(self):

        self.datos = {
            "categoria_sugerida": "Redes y conectividad",
            "prioridad_sugerida": "alta",
            "acciones_recomendadas": [
                "Verificar la conexión.",
                "Comprobar la dirección IP.",
                "Revisar el adaptador de red.",
            ],
        }

    def test_01_respuesta_valida(self):

        resultado = ResultadoAnalisisIA.model_validate(
            self.datos
        )

        self.assertEqual(
            resultado.prioridad_sugerida, "alta"
        )

    def test_02_campo_adicional(self):

        self.datos["campo_adicional"] = "No permitido"

        with self.assertRaises(ValidationError):
            ResultadoAnalisisIA.model_validate(self.datos)

    def test_03_prioridad_invalida(self):

        self.datos["prioridad_sugerida"] = "urgente"

        with self.assertRaises(ValidationError):
            ResultadoAnalisisIA.model_validate(self.datos)

    def test_04_categoria_vacia(self):

        self.datos["categoria_sugerida"] = "   "

        with self.assertRaises(ValidationError):
            ResultadoAnalisisIA.model_validate(self.datos)

    def test_05_recomendaciones_insuficientes(self):

        self.datos["acciones_recomendadas"] = ["Acción 1"]

        with self.assertRaises(ValidationError):
            ResultadoAnalisisIA.model_validate(self.datos)

    def test_06_exceso_recomendaciones(self):

        self.datos["acciones_recomendadas"] = [
            f"Acción {numero}"
            for numero in range(6)
        ]

        with self.assertRaises(ValidationError):
            ResultadoAnalisisIA.model_validate(self.datos)

    def test_07_recomendacion_vacia(self):

        self.datos["acciones_recomendadas"][0] = "   "

        with self.assertRaises(ValidationError):
            ResultadoAnalisisIA.model_validate(self.datos)

    def test_08_recomendacion_demasiado_larga(self):

        self.datos["acciones_recomendadas"][0] = "a" * 301

        with self.assertRaises(ValidationError):
            ResultadoAnalisisIA.model_validate(self.datos)

    def test_09_recomendaciones_duplicadas(self):

        self.datos["acciones_recomendadas"] = [
            "Verificar la conexión.",
            "  VERIFICAR LA CONEXIÓN.  ",
            "Revisar el adaptador.",
        ]

        with self.assertRaises(ValidationError):
            ResultadoAnalisisIA.model_validate(self.datos)

    def test_10_tipo_de_dato_incorrecto(self):

        self.datos["acciones_recomendadas"][0] = 123

        with self.assertRaises(ValidationError):
            ResultadoAnalisisIA.model_validate(self.datos)


class PruebasSanitizacionIA(SimpleTestCase):

    def test_01_ocultar_correo(self):

        resultado = sanitizar_texto(
            "Correo: usuario@ejemplo.com"
        )

        self.assertIn("[CORREO OCULTO]", resultado)
        self.assertNotIn("usuario@ejemplo.com", resultado)

    def test_02_ocultar_contrasena(self):

        resultado = sanitizar_texto(
            "password=Prueba123"
        )

        self.assertIn("[CREDENCIAL OCULTA]", resultado)
        self.assertNotIn("Prueba123", resultado)

    def test_03_ocultar_token_bearer(self):

        resultado = sanitizar_texto(
            "token: Bearer token-simulado-123"
        )

        self.assertNotIn("token-simulado-123", resultado)

    def test_04_ocultar_clave_api_google(self):

        clave = "AIza" + "A" * 35

        resultado = sanitizar_texto(clave)

        self.assertIn("[CLAVE API OCULTA]", resultado)
        self.assertNotIn(clave, resultado)

    def test_05_ocultar_rut(self):

        resultado = sanitizar_texto("RUT: 12.345.678-5")

        self.assertIn("[RUT OCULTO]", resultado)
        self.assertNotIn("12.345.678-5", resultado)

    def test_06_ocultar_telefono(self):

        resultado = sanitizar_texto(
            "Teléfono: +56 9 1234 5678"
        )

        self.assertIn("[TELEFONO OCULTO]", resultado)
        self.assertNotIn("+56 9 1234 5678", resultado)

    def test_07_eliminar_caracteres_de_control(self):

        resultado = sanitizar_texto(
            "Error\x00 de\u200b conexión"
        )

        self.assertEqual(resultado, "Error de conexión")

    def test_08_conservar_texto_tecnico(self):

        texto = "El adaptador de red no está habilitado."

        self.assertEqual(sanitizar_texto(texto), texto)

    def test_09_sanitizacion_multiple(self):

        resultado = sanitizar_texto(
            "Correo: usuario@ejemplo.com; "
            "password=Prueba123; "
            "RUT: 12.345.678-5"
        )

        self.assertNotIn("usuario@ejemplo.com", resultado)
        self.assertNotIn("Prueba123", resultado)
        self.assertNotIn("12.345.678-5", resultado)

    def test_10_prompt_sanitizado(self):

        incidencia = Incidencia(
            titulo="Error de acceso usuario@ejemplo.com",
            descripcion="password=Prueba123",
        )

        prompt = construir_prompt(
            incidencia,
            ["Redes y conectividad"],
        )

        self.assertNotIn("usuario@ejemplo.com", prompt)
        self.assertNotIn("Prueba123", prompt)
        self.assertIn("[CORREO OCULTO]", prompt)
        self.assertIn("[CREDENCIAL OCULTA]", prompt)

        self.assertEqual(
            incidencia.descripcion,
            "password=Prueba123",
        )


@override_settings(
    GEMINI_API_KEY="clave-simulada",
    GEMINI_MODEL="modelo-simulado",
)
class PruebasServicioIA(TestCase):

    @classmethod
    def setUpTestData(cls):

        Categoria.objects.create(
            nombre="Redes y conectividad",
            activa=True,
        )

    def setUp(self):

        self.incidencia = Incidencia(
            titulo="Error de conexión institucional",
            descripcion="El equipo no puede acceder a internet.",
        )

        self.datos = {
            "categoria_sugerida": "Redes y conectividad",
            "prioridad_sugerida": "alta",
            "acciones_recomendadas": [
                "Verificar la conexión.",
                "Comprobar la dirección IP.",
                "Revisar el adaptador.",
            ],
        }

        simulacion = patch(
            "inteligencia_artificial.services.genai.Client"
        )

        self.cliente_simulado = simulacion.start()
        self.addCleanup(simulacion.stop)

        self.generar = (
            self.cliente_simulado.return_value
            .__enter__.return_value
            .models.generate_content
        )

        self.generar.return_value.text = json.dumps(
            self.datos
        )

    def test_01_respuesta_valida(self):

        resultado = analizar_incidencia(self.incidencia)

        self.assertEqual(
            resultado.categoria_sugerida,
            "Redes y conectividad",
        )

        self.generar.assert_called_once()

    @override_settings(GEMINI_API_KEY="")
    def test_02_clave_no_configurada(self):

        with self.assertRaises(ErrorServicioIA):
            analizar_incidencia(self.incidencia)

        self.cliente_simulado.assert_not_called()

    @override_settings(GEMINI_MODEL="")
    def test_03_modelo_no_configurado(self):

        with self.assertRaises(ErrorServicioIA):
            analizar_incidencia(self.incidencia)

        self.cliente_simulado.assert_not_called()

    def test_04_sin_categorias_activas(self):

        Categoria.objects.update(activa=False)

        with self.assertRaises(ErrorServicioIA):
            analizar_incidencia(self.incidencia)

        self.cliente_simulado.assert_not_called()

    def test_05_error_del_proveedor(self):

        self.generar.side_effect = RuntimeError(
            "Error simulado del proveedor"
        )

        with self.assertRaises(ErrorServicioIA):
            analizar_incidencia(self.incidencia)

    def test_06_respuesta_vacia(self):

        self.generar.return_value.text = None

        with self.assertRaises(ErrorServicioIA):
            analizar_incidencia(self.incidencia)

    def test_07_respuesta_con_espacios(self):

        self.generar.return_value.text = "   "

        with self.assertRaises(ErrorServicioIA):
            analizar_incidencia(self.incidencia)

    def test_08_json_invalido(self):

        self.generar.return_value.text = "{JSON incorrecto"

        with self.assertRaises(ErrorServicioIA):
            analizar_incidencia(self.incidencia)

    def test_09_categoria_inexistente(self):

        self.datos["categoria_sugerida"] = "Categoría inventada"

        self.generar.return_value.text = json.dumps(
            self.datos
        )

        with self.assertRaises(ErrorServicioIA):
            analizar_incidencia(self.incidencia)

    def test_10_recomendaciones_invalidas(self):

        self.datos["acciones_recomendadas"] = [
            "Verificar conexión.",
            "Verificar conexión.",
            "Revisar el adaptador.",
        ]

        self.generar.return_value.text = json.dumps(
            self.datos
        )

        with self.assertRaises(ErrorServicioIA):
            analizar_incidencia(self.incidencia)
