from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from incidencias.models import Incidencia


class AnalisisIA(models.Model):
    incidencia = models.ForeignKey(
        Incidencia,
        on_delete=models.CASCADE,
        related_name="analisis_ia",
        verbose_name="Incidencia"
    )

    categoria_sugerida = models.CharField(
        max_length=100,
        verbose_name="Categoría sugerida"
    )

    prioridad_sugerida = models.CharField(
        max_length=5,
        choices=Incidencia.Prioridad.choices,
        verbose_name="Prioridad sugerida"
    )

    acciones_recomendadas = models.JSONField(
        default=list,
        verbose_name="Acciones recomendadas"
    )

    fecha_analisis = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de análisis"
    )

    modelo_utilizado = models.CharField(
        max_length=100,
        verbose_name="Modelo de IA utilizado"
    )

    solicitado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="analisis_solicitados",
        verbose_name="Solicitado por"
    )

    class Meta:
        verbose_name = "Análisis de IA"
        verbose_name_plural = "Análisis de IA"
        ordering = ["-fecha_analisis", "-id"]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    prioridad_sugerida__in=["alta", "media", "baja"]
                ),
                name="analisis_ia_prioridad_valida"
            ),
            models.CheckConstraint(
                condition=~models.Q(categoria_sugerida=""),
                name="analisis_ia_categoria_no_vacia"
            ),
            models.CheckConstraint(
                condition=~models.Q(modelo_utilizado=""),
                name="analisis_ia_modelo_no_vacio"
            )
        ]

    def clean_fields(self, exclude=None):
        campos_excluidos = set(exclude or [])

        for campo in ("categoria_sugerida", "modelo_utilizado"):
            if campo not in campos_excluidos:
                valor = getattr(self, campo)

                if isinstance(valor, str):
                    setattr(self, campo, valor.strip())

        super().clean_fields(exclude=exclude)

    def clean(self):
        super().clean()

        errores = {}

        if (
            not isinstance(self.categoria_sugerida, str)
            or not self.categoria_sugerida.strip()
        ):
            errores["categoria_sugerida"] = (
                "La categoría sugerida es obligatoria."
            )

        if (
            not isinstance(self.modelo_utilizado, str)
            or not self.modelo_utilizado.strip()
        ):
            errores["modelo_utilizado"] = (
                "El modelo de IA utilizado es obligatorio."
            )

        acciones = self.acciones_recomendadas

        if not isinstance(acciones, list):
            errores["acciones_recomendadas"] = (
                "Las acciones recomendadas deben ser una lista."
            )

        elif not 3 <= len(acciones) <= 5:
            errores["acciones_recomendadas"] = (
                "El análisis debe contener entre 3 y 5 acciones."
            )

        elif any(
            not isinstance(accion, str)
            or not accion.strip()
            or len(accion.strip()) > 300
            for accion in acciones
        ):
            errores["acciones_recomendadas"] = (
                "Cada acción debe ser un texto no vacío "
                "de máximo 300 caracteres."
            )

        else:
            acciones_limpias = [
                accion.strip() for accion in acciones
            ]

            acciones_normalizadas = [
                accion.casefold() for accion in acciones_limpias
            ]

            if len(set(acciones_normalizadas)) != len(acciones):
                errores["acciones_recomendadas"] = (
                    "Las acciones recomendadas no deben repetirse."
                )
            else:
                self.acciones_recomendadas = acciones_limpias

        if errores:
            raise ValidationError(errores)

    def __str__(self):
        return f"Análisis IA #{self.pk} - Incidencia #{self.incidencia_id}"
