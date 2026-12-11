from collections.abc import Mapping

from django.http import QueryDict
from rest_framework import serializers

from .models import Categoria, Incidencia


class SerializadorEscrituraEstricto:

    def to_internal_value(self, data):
        if isinstance(data, QueryDict):
            data = data.copy()
            data.pop("csrfmiddlewaretoken", None)

        if isinstance(data, Mapping):
            campos_permitidos = {
                nombre
                for nombre, campo in self.fields.items()
                if not campo.read_only
            }

            campos_no_permitidos = (
                set(data.keys()) - campos_permitidos
            )

            if campos_no_permitidos:
                raise serializers.ValidationError({
                    campo: "Este campo no está permitido en esta operación."
                    for campo in sorted(campos_no_permitidos)
                })

        return super().to_internal_value(data)


class CategoriaSerializer(
    SerializadorEscrituraEstricto,
    serializers.ModelSerializer
):

    class Meta:
        model = Categoria

        fields = [
            "id",
            "nombre",
            "descripcion",
            "activa",
        ]

        read_only_fields = ["id"]

        extra_kwargs = {
            "nombre": {
                "required": True,
                "allow_blank": False,
                "trim_whitespace": True,
            },
            "descripcion": {
                "required": False,
                "allow_blank": True,
                "trim_whitespace": True,
            },
            "activa": {
                "required": False,
            },
        }

    def validate_nombre(self, valor):
        nombre = valor.strip()

        categorias = Categoria.objects.all()

        if self.instance is not None:
            categorias = categorias.exclude(
                pk=self.instance.pk
            )

        for nombre_existente in categorias.values_list(
            "nombre",
            flat=True,
        ):
            if nombre_existente.strip().casefold() == nombre.casefold():
                raise serializers.ValidationError(
                    "Ya existe una categoría con este nombre."
                )

        return nombre


class IncidenciaListaSerializer(serializers.ModelSerializer):

    solicitante_nombre = serializers.CharField(
        source="solicitante.username",
        read_only=True,
    )

    categoria_nombre = serializers.CharField(
        source="categoria.nombre",
        read_only=True,
        allow_null=True,
    )

    estado_display = serializers.CharField(
        source="get_estado_display",
        read_only=True,
    )

    prioridad_display = serializers.SerializerMethodField()

    class Meta:
        model = Incidencia

        fields = [
            "id",
            "titulo",
            "solicitante",
            "solicitante_nombre",
            "categoria",
            "categoria_nombre",
            "estado",
            "estado_display",
            "prioridad",
            "prioridad_display",
            "creada_en",
            "actualizada_en",
        ]

        read_only_fields = fields

    def get_prioridad_display(self, obj):
        if not obj.prioridad:
            return "Sin asignar"

        return obj.get_prioridad_display()


class IncidenciaDetalleSerializer(IncidenciaListaSerializer):

    class Meta(IncidenciaListaSerializer.Meta):

        fields = [
            "id",
            "titulo",
            "descripcion",
            "solicitante",
            "solicitante_nombre",
            "categoria",
            "categoria_nombre",
            "estado",
            "estado_display",
            "prioridad",
            "prioridad_display",
            "resolucion",
            "creada_en",
            "actualizada_en",
            "resuelta_en",
        ]

        read_only_fields = fields


class IncidenciaCreacionSerializer(
    SerializadorEscrituraEstricto,
    serializers.ModelSerializer
):

    class Meta:
        model = Incidencia

        fields = [
            "titulo",
            "descripcion",
        ]


class IncidenciaSolicitanteSerializer(
    IncidenciaCreacionSerializer
):
    pass


class IncidenciaSoporteSerializer(
    SerializadorEscrituraEstricto,
    serializers.ModelSerializer
):

    categoria = serializers.PrimaryKeyRelatedField(
        queryset=Categoria.objects.filter(activa=True),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Incidencia

        fields = [
            "categoria",
            "prioridad",
            "estado",
            "resolucion",
        ]

        extra_kwargs = {
            "prioridad": {
                "required": False,
                "allow_blank": True,
            },
            "estado": {
                "required": False,
            },
            "resolucion": {
                "required": False,
                "allow_blank": True,
                "trim_whitespace": True,
            },
        }
