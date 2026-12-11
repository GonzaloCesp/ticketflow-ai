from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render

from usuarios.perfiles import obtener_perfil


@login_required
def dashboard(request):
    perfil = obtener_perfil(request.user)

    if perfil is None:
        raise PermissionDenied

    contexto = {
        "perfil": perfil,
    }

    return render(
        request,
        "incidencias/dashboard.html",
        contexto,
    )
