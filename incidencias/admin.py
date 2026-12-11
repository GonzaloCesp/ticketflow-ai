from django.contrib import admin

from .models import Categoria, Incidencia


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "nombre",
        "descripcion",
        "activa",
    )

    list_display_links = ("id", "nombre")

    list_filter = ("activa",)

    search_fields = ("nombre", "descripcion")

    ordering = ("nombre",)

    list_per_page = 20

    fields = (
        "nombre",
        "descripcion",
        "activa",
    )

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Incidencia)
class IncidenciaAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "titulo",
        "solicitante",
        "categoria",
        "estado",
        "prioridad",
        "creada_en",
    )

    list_display_links = ("id", "titulo")

    list_filter = (
        "estado",
        "prioridad",
        "categoria",
        "creada_en",
    )

    search_fields = (
        "titulo",
        "descripcion",
        "solicitante__username",
        "categoria__nombre",
    )

    ordering = ("-creada_en", "-id")

    list_per_page = 20

    list_select_related = (
        "solicitante",
        "categoria",
    )

    date_hierarchy = "creada_en"

    readonly_fields = (
        "solicitante",
        "categoria",
        "titulo",
        "descripcion",
        "estado",
        "prioridad",
        "resolucion",
        "creada_en",
        "actualizada_en",
        "resuelta_en",
    )

    fieldsets = (
        (
            "Información de la incidencia",
            {
                "fields": (
                    "solicitante",
                    "titulo",
                    "descripcion",
                ),
            },
        ),
        (
            "Clasificación y seguimiento",
            {
                "fields": (
                    "categoria",
                    "estado",
                    "prioridad",
                    "resolucion",
                ),
            },
        ),
        (
            "Información temporal",
            {
                "fields": (
                    "creada_en",
                    "actualizada_en",
                    "resuelta_en",
                ),
            },
        ),
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
