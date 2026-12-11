from django.contrib import admin

from .models import AnalisisIA


@admin.register(AnalisisIA)
class AnalisisIAAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "incidencia",
        "solicitado_por",
        "categoria_sugerida",
        "prioridad_sugerida",
        "modelo_utilizado",
        "fecha_analisis",
    )

    list_display_links = ("id", "incidencia")

    list_filter = (
        "prioridad_sugerida",
        "categoria_sugerida",
        "modelo_utilizado",
        "fecha_analisis",
    )

    search_fields = (
        "incidencia__titulo",
        "solicitado_por__username",
        "categoria_sugerida",
        "modelo_utilizado",
    )

    ordering = ("-fecha_analisis", "-id")

    list_per_page = 20

    list_select_related = (
        "incidencia",
        "solicitado_por",
    )

    date_hierarchy = "fecha_analisis"

    readonly_fields = (
        "incidencia",
        "solicitado_por",
        "categoria_sugerida",
        "prioridad_sugerida",
        "acciones_recomendadas",
        "modelo_utilizado",
        "fecha_analisis",
    )

    fieldsets = (
        (
            "Información del análisis",
            {
                "fields": (
                    "incidencia",
                    "solicitado_por",
                    "modelo_utilizado",
                    "fecha_analisis",
                ),
            },
        ),
        (
            "Resultados del análisis",
            {
                "fields": (
                    "categoria_sugerida",
                    "prioridad_sugerida",
                    "acciones_recomendadas",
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
