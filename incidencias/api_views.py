
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from rest_framework import generics, serializers, status
from rest_framework.response import Response

from usuarios.perfiles import es_soporte

from .models import Incidencia
from .permissions import PermisoIncidencias
from .selectors import obtener_incidencias_visibles
from .serializers import (
    IncidenciaListaSerializer,
    IncidenciaDetalleSerializer,
    IncidenciaCreacionSerializer,
    IncidenciaSolicitanteSerializer,
    IncidenciaSoporteSerializer,
)


def guardar_incidencia_validada(incidencia):
    try:
        with transaction.atomic():
            incidencia.full_clean()
            incidencia.save()

    except DjangoValidationError as error:
        raise serializers.ValidationError(
            error.message_dict
            if hasattr(error, "message_dict")
            else error.messages
        ) from error

    except IntegrityError as error:
        raise serializers.ValidationError({
            "detail": "No fue posible guardar la incidencia."
        }) from error

    return incidencia


class IncidenciaListaCreacionAPIView(
    generics.ListCreateAPIView
):
    permission_classes = [PermisoIncidencias]

    http_method_names = [
        "get",
        "post",
        "head",
        "options",
    ]

    def get_queryset(self):
        return obtener_incidencias_visibles(
            self.request.user
        )

    def get_serializer_class(self):
        if self.request.method == "POST":
            return IncidenciaCreacionSerializer

        return IncidenciaListaSerializer

    def create(self, request, *args, **kwargs):
        serializador = self.get_serializer(
            data=request.data
        )

        serializador.is_valid(raise_exception=True)

        incidencia = Incidencia(
            solicitante=request.user,
            **serializador.validated_data,
        )

        guardar_incidencia_validada(incidencia)

        respuesta = IncidenciaDetalleSerializer(
            incidencia,
            context=self.get_serializer_context(),
        )

        return Response(
            respuesta.data,
            status=status.HTTP_201_CREATED,
        )


class IncidenciaDetalleAPIView(
    generics.RetrieveUpdateDestroyAPIView
):
    permission_classes = [PermisoIncidencias]

    http_method_names = [
        "get",
        "patch",
        "delete",
        "head",
        "options",
    ]

    def get_queryset(self):
        return obtener_incidencias_visibles(
            self.request.user
        )

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            if es_soporte(self.request.user):
                return IncidenciaSoporteSerializer

            return IncidenciaSolicitanteSerializer

        return IncidenciaDetalleSerializer

    def update(self, request, *args, **kwargs):
        parcial = kwargs.pop("partial", False)
        incidencia = self.get_object()

        serializador = self.get_serializer(
            incidencia,
            data=request.data,
            partial=parcial,
        )

        serializador.is_valid(raise_exception=True)

        datos = serializador.validated_data

        estado_anterior = incidencia.estado
        estado_nuevo = datos.get(
            "estado",
            estado_anterior,
        )

        transiciones_permitidas = {
            Incidencia.Estado.PENDIENTE: {
                Incidencia.Estado.EN_PROCESO,
            },
            Incidencia.Estado.EN_PROCESO: {
                Incidencia.Estado.RESUELTA,
            },
            Incidencia.Estado.RESUELTA: {
                Incidencia.Estado.EN_PROCESO,
            },
        }

        if estado_nuevo != estado_anterior:
            if estado_nuevo not in transiciones_permitidas.get(
                estado_anterior, set()
            ):
                raise serializers.ValidationError({
                    "estado": "La transición de estado no está permitida."
                })

            if estado_nuevo == Incidencia.Estado.RESUELTA:
                if not datos.get("resolucion", "").strip():
                    raise serializers.ValidationError({
                        "resolucion": (
                            "Debes registrar o confirmar la resolución."
                        )
                    })

                incidencia.resuelta_en = timezone.now()

            else:
                incidencia.resuelta_en = None

        for campo, valor in datos.items():
            setattr(incidencia, campo, valor)

        guardar_incidencia_validada(incidencia)

        respuesta = IncidenciaDetalleSerializer(
            incidencia,
            context=self.get_serializer_context(),
        )

        return Response(
            respuesta.data,
            status=status.HTTP_200_OK,
        )
