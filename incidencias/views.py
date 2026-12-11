
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.shortcuts import render

from usuarios.perfiles import obtener_perfil

from .models import Incidencia
from .selectors import obtener_incidencias_visibles


@login_required
def dashboard(request):
    perfil = obtener_perfil(request.user)

    if perfil is None:
        raise PermissionDenied

    incidencias = obtener_incidencias_visibles(request.user)

    indicadores = incidencias.aggregate(
        total=Count("id"),
        pendientes=Count(
            "id",
            filter=Q(estado=Incidencia.Estado.PENDIENTE),
        ),
        en_proceso=Count(
            "id",
            filter=Q(estado=Incidencia.Estado.EN_PROCESO),
        ),
        resueltas=Count(
            "id",
            filter=Q(estado=Incidencia.Estado.RESUELTA),
        ),
    )

    busqueda = request.GET.get("q", "").strip()[:150]
    estado = request.GET.get("estado", "")
    prioridad = request.GET.get("prioridad", "")

    if estado not in Incidencia.Estado.values:
        estado = ""

    if prioridad not in Incidencia.Prioridad.values + ["sin_asignar"]:
        prioridad = ""

    incidencias_filtradas = incidencias

    if busqueda:
        incidencias_filtradas = incidencias_filtradas.filter(
            titulo__icontains=busqueda
        )

    if estado:
        incidencias_filtradas = incidencias_filtradas.filter(
            estado=estado
        )

    if prioridad == "sin_asignar":
        incidencias_filtradas = incidencias_filtradas.filter(
            prioridad=""
        )
    elif prioridad:
        incidencias_filtradas = incidencias_filtradas.filter(
            prioridad=prioridad
        )

    incidencias_recientes = list(
        incidencias_filtradas.order_by(
            "-creada_en",
            "-id",
        )[:10]
    )

    contexto = {
        "perfil": perfil,
        "indicadores": indicadores,
        "incidencias_recientes": incidencias_recientes,
        "cantidad_mostrada": len(incidencias_recientes),
        "busqueda": busqueda,
        "estado_seleccionado": estado,
        "prioridad_seleccionada": prioridad,
        "estados": Incidencia.Estado.choices,
        "prioridades": Incidencia.Prioridad.choices,
        "filtros_activos": bool(
            busqueda or estado or prioridad
        ),
    }

    return render(
        request,
        "incidencias/dashboard.html",
        contexto,
    )
