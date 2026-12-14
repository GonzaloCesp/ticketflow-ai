from django.shortcuts import get_object_or_404
from collections.abc import Mapping

from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from incidencias.selectors import obtener_incidencias_visibles

from .models import AnalisisIA
from .permissions import PermisoAnalisisIA
from .serializers import AnalisisIASerializer
from .services import ErrorServicioIA, generar_analisis_incidencia


class GenerarAnalisisAPIView(generics.GenericAPIView):

    serializer_class = AnalisisIASerializer
    permission_classes = [PermisoAnalisisIA]
    http_method_names = ["post", "options"]

    def post(self, request, pk):

        incidencia = get_object_or_404(
            obtener_incidencias_visibles(request.user),
            pk=pk,
        )

        self.check_object_permissions(request, incidencia)

        if not isinstance(request.data, Mapping) or request.data:
            raise ValidationError({
                "detalle": "Esta operación no admite datos de entrada."
            })

        try:
            analisis = generar_analisis_incidencia(
                incidencia,
                request.user,
            )

        except ErrorServicioIA as error:
            return Response(
                {"detalle": str(error)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        serializer = self.get_serializer(analisis)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )


class HistorialAnalisisAPIView(generics.ListAPIView):

    serializer_class = AnalisisIASerializer
    permission_classes = [PermisoAnalisisIA]
    http_method_names = ["get", "head", "options"]

    def get_queryset(self):

        incidencia = get_object_or_404(
            obtener_incidencias_visibles(self.request.user),
            pk=self.kwargs["pk"],
        )

        self.check_object_permissions(self.request, incidencia)

        return AnalisisIA.objects.filter(
            incidencia=incidencia,
        ).select_related(
            "solicitado_por",
        ).order_by(
            "-fecha_analisis",
            "-id",
        )
