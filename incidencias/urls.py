from django.urls import path

from . import views


app_name = "incidencias"

urlpatterns = [
    path(
        "",
        views.dashboard,
        name="dashboard",
    ),
    path(
        "incidencias/",
        views.listado_incidencias,
        name="listado",
    ),
    path(
        "incidencias/nueva/",
        views.crear_incidencia,
        name="crear",
    ),
    path(
        "incidencias/<int:pk>/",
        views.detalle_incidencia,
        name="detalle",
    ),
    path(
        "incidencias/<int:pk>/editar/",
        views.editar_incidencia,
        name="editar",
    ),
    path(
        "categorias/",
        views.administrar_categorias,
        name="categorias",
    ),
]
