from django.urls import path

from .api_views import (
    GenerarAnalisisAPIView,
    HistorialAnalisisAPIView,
)


app_name = "api_inteligencia_artificial"

urlpatterns = [
    path(
        "<int:pk>/analizar/",
        GenerarAnalisisAPIView.as_view(),
        name="generar",
    ),
    path(
        "<int:pk>/analisis/",
        HistorialAnalisisAPIView.as_view(),
        name="historial",
    ),
]
