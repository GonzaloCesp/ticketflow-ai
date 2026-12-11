
from django.urls import path

from .api_views import (
    IncidenciaListaCreacionAPIView,
    IncidenciaDetalleAPIView,
    CategoriaListaCreacionAPIView,
    CategoriaDetalleAPIView,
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


urlpatterns_categorias = [
    path(
        "",
        CategoriaListaCreacionAPIView.as_view(),
        name="lista_creacion",
    ),
    path(
        "<int:pk>/",
        CategoriaDetalleAPIView.as_view(),
        name="detalle",
    ),
]
