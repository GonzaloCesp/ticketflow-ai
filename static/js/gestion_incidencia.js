
"use strict";

const formularioGestion = document.getElementById(
    "formulario-gestion"
);

if (formularioGestion) {

    const categoria = document.getElementById("categoria");
    const prioridad = document.getElementById("prioridad");
    const estado = document.getElementById("estado");
    const resolucion = document.getElementById("resolucion");

    const contador = document.getElementById(
        "contador-resolucion"
    );

    const resultado = document.getElementById(
        "resultado-gestion"
    );

    const botonGuardar = document.getElementById(
        "boton-guardar-gestion"
    );

    const botonEliminar = document.getElementById(
        "boton-eliminar-incidencia"
    );

    const textoBoton = botonGuardar.querySelector("span");

    const tokenCsrf = formularioGestion.querySelector(
        '[name="csrfmiddlewaretoken"]'
    ).value;

    let operacionEnCurso = false;

    function actualizarContador() {

        contador.textContent =
            `${resolucion.value.length} / ${resolucion.maxLength}`;
    }

    resolucion.addEventListener("input", actualizarContador);

    actualizarContador();

    function actualizarRequisitos() {

        resolucion.required = estado.value === "resuelta";
    }

    estado.addEventListener("change", actualizarRequisitos);

    actualizarRequisitos();

    function limpiarErrores() {

        resultado.hidden = true;
        resultado.textContent = "";

        for (const campo of [
            categoria, prioridad, estado, resolucion
        ]) {

            campo.removeAttribute("aria-invalid");
        }
    }

    function mostrarError(mensaje) {

        resultado.textContent = mensaje;
        resultado.hidden = false;

        resultado.scrollIntoView({
            behavior: "smooth",
            block: "nearest"
        });
    }

    function mostrarErroresAPI(errores) {

        const mensajes = [];

        const etiquetas = {
            categoria: "Categoría",
            prioridad: "Prioridad",
            estado: "Estado",
            resolucion: "Resolución"
        };

        for (const [campo, valor] of Object.entries(errores)) {

            const mensaje = Array.isArray(valor)
                ? valor.join(" ")
                : String(valor);

            const elemento = formularioGestion.elements.namedItem(
                campo
            );

            if (etiquetas[campo] && elemento) {

                elemento.setAttribute("aria-invalid", "true");
            }

            mensajes.push(
                etiquetas[campo]
                    ? `${etiquetas[campo]}: ${mensaje}`
                    : mensaje
            );
        }

        mostrarError(
            mensajes.join(" ") ||
            "Revisa la información ingresada."
        );
    }

    function bloquearOperacion(bloqueada) {

        operacionEnCurso = bloqueada;

        formularioGestion.dataset.operacionEnCurso =
            String(bloqueada);

        botonGuardar.disabled = bloqueada;
        botonEliminar.disabled = bloqueada;

        const botonIA = document.getElementById(
            "boton-generar-ia"
        );

        const botonAplicarIA = document.getElementById(
            "boton-aplicar-ia"
        );

        const resultadoIA = document.getElementById(
            "resultado-ia"
        );

        if (botonIA) {

            botonIA.disabled = bloqueada;
        }

        if (botonAplicarIA && resultadoIA) {

            botonAplicarIA.disabled =
                bloqueada || resultadoIA.hidden;
        }
    }

    formularioGestion.addEventListener(
        "submit",
        async function (evento) {

            evento.preventDefault();

            if (
                operacionEnCurso ||
                document.getElementById("asistente-ia")
                    ?.getAttribute("aria-busy") === "true"
            ) {
                return;
            }

            limpiarErrores();

            const datos = {
                prioridad: prioridad.value,
                estado: estado.value,
                resolucion: resolucion.value.trim()
            };

            if (
                categoria.value !==
                formularioGestion.dataset.categoriaInicial
            ) {

                datos.categoria = categoria.value
                    ? Number(categoria.value)
                    : null;
            }

            bloquearOperacion(true);

            textoBoton.textContent = "Guardando...";

            let guardada = false;

            try {

                const respuesta = await fetch(
                    formularioGestion.dataset.apiUrl,
                    {
                        method: "PATCH",

                        credentials: "same-origin",

                        headers: {
                            "Content-Type": "application/json",
                            "Accept": "application/json",
                            "X-CSRFToken": tokenCsrf
                        },

                        body: JSON.stringify(datos)
                    }
                );

                if (respuesta.status === 200) {

                    guardada = true;

                    window.location.reload();

                    return;
                }

                if (respuesta.status === 400) {

                    mostrarErroresAPI(
                        await respuesta.json()
                    );

                } else if (
                    respuesta.status === 401 ||
                    respuesta.status === 403
                ) {

                    mostrarError(
                        "No tienes autorización para realizar esta operación."
                    );

                } else {

                    mostrarError(
                        "No fue posible actualizar la incidencia."
                    );
                }

            } catch (error) {

                mostrarError(
                    "No fue posible completar la solicitud. " +
                    "Comprueba la conexión con el servidor."
                );

            } finally {

                if (!guardada) {

                    bloquearOperacion(false);

                    textoBoton.textContent = "Guardar cambios";
                }
            }
        }
    );

    botonEliminar.addEventListener(
        "click",
        async function () {

            if (
                operacionEnCurso ||
                document.getElementById("asistente-ia")
                    ?.getAttribute("aria-busy") === "true"
            ) {
                return;
            }

            const confirmada = window.confirm(
                "¿Deseas eliminar permanentemente esta incidencia? " +
                "Esta acción no se puede deshacer."
            );

            if (!confirmada) {
                return;
            }

            limpiarErrores();

            bloquearOperacion(true);

            let eliminada = false;

            try {

                const respuesta = await fetch(
                    formularioGestion.dataset.apiUrl,
                    {
                        method: "DELETE",

                        credentials: "same-origin",

                        headers: {
                            "Accept": "application/json",
                            "X-CSRFToken": tokenCsrf
                        }
                    }
                );

                if (respuesta.status === 204) {

                    eliminada = true;

                    window.location.assign(
                        formularioGestion.dataset.destino
                    );

                    return;
                }

                if (
                    respuesta.status === 401 ||
                    respuesta.status === 403
                ) {

                    mostrarError(
                        "No tienes autorización para eliminar esta incidencia."
                    );

                } else {

                    mostrarError(
                        "No fue posible eliminar la incidencia."
                    );
                }

            } catch (error) {

                mostrarError(
                    "No fue posible completar la solicitud. " +
                    "Comprueba la conexión con el servidor."
                );

            } finally {

                if (!eliminada) {

                    bloquearOperacion(false);
                }
            }
        }
    );
}
