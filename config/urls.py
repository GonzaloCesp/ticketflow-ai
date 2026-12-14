
from django.contrib import admin
from django.urls import include, path

from incidencias.api_urls import urlpatterns_categorias


admin.site.site_header = "TicketFlow AI | Administración"
admin.site.site_title = "TicketFlow AI"
admin.site.index_title = "Panel de administración"

admin.site.site_url = None


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/incidencias/", include("incidencias.api_urls")),
    path(
        "api/categorias/",
        include(
            (urlpatterns_categorias, "api_categorias")
        ),
    ),
    path("", include("usuarios.urls")),
    path("", include("incidencias.urls")),
    path(
        "api/incidencias/",
        include("inteligencia_artificial.api_urls"),
    ),
]
