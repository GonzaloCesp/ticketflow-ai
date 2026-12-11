from django.contrib import admin
from django.urls import include, path


admin.site.site_header = "TicketFlow AI | Administración"
admin.site.site_title = "TicketFlow AI"
admin.site.index_title = "Panel de administración"

admin.site.site_url = None


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/incidencias/", include("incidencias.api_urls")),
    path("", include("usuarios.urls")),
    path("", include("incidencias.urls")),
]
