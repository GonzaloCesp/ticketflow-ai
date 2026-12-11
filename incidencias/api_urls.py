from django.urls import path

from .api_views import (
    IncidenciaListaCreacionAPIView,
    IncidenciaDetalleAPIView,
)


app_name = "api_incidencias"

urlpatterns = [
    path(
        "",
        IncidenciaListaCreacionAPIView.as_view(),
        name="lista_creacion",
    ),
    path(
        "<int:pk>/",
        IncidenciaDetalleAPIView.as_view(),
        name="detalle",
    ),
]
