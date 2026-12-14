from rest_framework import serializers

from .models import AnalisisIA


class AnalisisIASerializer(serializers.ModelSerializer):

    solicitado_por_nombre = serializers.CharField(
        source="solicitado_por.username",
        read_only=True,
    )

    class Meta:
        model = AnalisisIA

        fields = (
            "id",
            "incidencia",
            "categoria_sugerida",
            "prioridad_sugerida",
            "acciones_recomendadas",
            "fecha_analisis",
            "modelo_utilizado",
            "solicitado_por",
            "solicitado_por_nombre",
        )

        read_only_fields = fields
