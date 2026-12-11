from rest_framework.permissions import BasePermission

from usuarios.perfiles import (
    es_solicitante,
    es_soporte,
    tiene_perfil_valido,
)

from .models import Incidencia


class PermisoIncidencias(BasePermission):

    message = "No tienes permiso para realizar esta operación."

    def has_permission(self, request, view):
        usuario = request.user

        if not tiene_perfil_valido(usuario):
            return False

        if request.method in ("GET", "HEAD", "OPTIONS", "POST", "PATCH"):
            return True

        if request.method == "DELETE":
            return es_soporte(usuario)

        return False

    def has_object_permission(self, request, view, obj):
        usuario = request.user

        if not self.has_permission(request, view):
            return False

        if es_soporte(usuario):
            return True

        if not es_solicitante(usuario):
            return False

        if obj.solicitante_id != usuario.pk:
            return False

        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True

        if request.method == "PATCH":
            return obj.estado == Incidencia.Estado.PENDIENTE

        return False


class PermisoCategorias(BasePermission):

    message = "No tienes permiso para gestionar categorías."

    def has_permission(self, request, view):
        usuario = request.user

        if not tiene_perfil_valido(usuario):
            return False

        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True

        if request.method in ("POST", "PATCH"):
            return es_soporte(usuario)

        return False

    def has_object_permission(self, request, view, obj):
        usuario = request.user

        if not self.has_permission(request, view):
            return False

        if es_soporte(usuario):
            return True

        if es_solicitante(usuario):
            return (
                request.method in ("GET", "HEAD", "OPTIONS")
                and obj.activa
            )

        return False
