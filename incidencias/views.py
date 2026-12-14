
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, render

from usuarios.perfiles import obtener_perfil

from .models import Categoria, Incidencia
from .selectors import (
    obtener_incidencias_visibles,
    filtrar_incidencias,
)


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

    incidencias_filtradas, filtros = filtrar_incidencias(
        incidencias,
        request.GET,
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
        **filtros,
    }

    return render(
        request,
        "incidencias/dashboard.html",
        contexto,
    )


@login_required
def listado_incidencias(request):
    perfil = obtener_perfil(request.user)

    if perfil is None:
        raise PermissionDenied

    incidencias = obtener_incidencias_visibles(request.user)

    incidencias_filtradas, filtros = filtrar_incidencias(
        incidencias,
        request.GET,
    )

    incidencias_filtradas = incidencias_filtradas.order_by(
        "-creada_en",
        "-id",
    )

    paginador = Paginator(incidencias_filtradas, 15)

    pagina = paginador.get_page(
        request.GET.get("pagina")
    )

    contexto = {
        "perfil": perfil,
        "pagina": pagina,
        "incidencias_recientes": pagina.object_list,
        "cantidad_mostrada": len(pagina.object_list),
        **filtros,
    }

    return render(
        request,
        "incidencias/listado.html",
        contexto,
    )


@login_required
def crear_incidencia(request):
    perfil = obtener_perfil(request.user)

    if perfil is None:
        raise PermissionDenied

    contexto = {
        "perfil": perfil,
    }

    return render(
        request,
        "incidencias/crear.html",
        contexto,
    )


@login_required
def detalle_incidencia(request, pk):
    perfil = obtener_perfil(request.user)

    if perfil is None:
        raise PermissionDenied

    incidencia = get_object_or_404(
        obtener_incidencias_visibles(request.user),
        pk=pk,
    )

    puede_editar = (
        perfil == "soporte"
        or (
            perfil == "solicitante"
            and incidencia.estado == Incidencia.Estado.PENDIENTE
        )
    )

    contexto = {
        "perfil": perfil,
        "incidencia": incidencia,
        "puede_editar": puede_editar,
    }

    if perfil == "soporte":

        transiciones = {
            Incidencia.Estado.PENDIENTE: [
                Incidencia.Estado.PENDIENTE,
                Incidencia.Estado.EN_PROCESO,
            ],
            Incidencia.Estado.EN_PROCESO: [
                Incidencia.Estado.EN_PROCESO,
                Incidencia.Estado.RESUELTA,
            ],
            Incidencia.Estado.RESUELTA: [
                Incidencia.Estado.RESUELTA,
                Incidencia.Estado.EN_PROCESO,
            ],
        }

        contexto.update({
            "categorias_activas": Categoria.objects.filter(
                activa=True
            ),
            "prioridades": Incidencia.Prioridad.choices,
            "estados_disponibles": [
                (valor, etiqueta)
                for valor, etiqueta in Incidencia.Estado.choices
                if valor in transiciones[incidencia.estado]
            ],
        })

    return render(
        request,
        "incidencias/detalle.html",
        contexto,
    )


@login_required
def editar_incidencia(request, pk):
    perfil = obtener_perfil(request.user)

    if perfil != "solicitante":
        raise PermissionDenied

    incidencia = get_object_or_404(
        obtener_incidencias_visibles(request.user),
        pk=pk,
    )

    if incidencia.estado != Incidencia.Estado.PENDIENTE:
        raise PermissionDenied

    contexto = {
        "perfil": perfil,
        "incidencia": incidencia,
        "modo_edicion": True,
    }

    return render(
        request,
        "incidencias/crear.html",
        contexto,
    )


@login_required
def administrar_categorias(request):
    perfil = obtener_perfil(request.user)

    if perfil != "soporte":
        raise PermissionDenied

    categorias = Categoria.objects.all()

    indicadores = categorias.aggregate(
        total=Count("id"),
        activas=Count(
            "id",
            filter=Q(activa=True),
        ),
        inactivas=Count(
            "id",
            filter=Q(activa=False),
        ),
    )

    contexto = {
        "perfil": perfil,
        "categorias": categorias,
        "indicadores": indicadores,
    }

    return render(
        request,
        "incidencias/categorias.html",
        contexto,
    )
