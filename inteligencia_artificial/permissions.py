from rest_framework.permissions import BasePermission

from usuarios.perfiles import es_soporte


class PermisoAnalisisIA(BasePermission):

    message = "Solo el personal de soporte puede acceder a los análisis de IA."

    def has_permission(self, request, view):
        return (
            es_soporte(request.user)
            and request.method in ("GET", "HEAD", "OPTIONS", "POST")
        )

    def has_object_permission(self, request, view, obj):
        return self.has_permission(request, view)
