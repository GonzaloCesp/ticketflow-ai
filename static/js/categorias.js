"use strict";

const formularioCategoria = document.getElementById("formulario-categoria");

if (formularioCategoria) {
    const modal = document.getElementById("modal-categoria");
    const titulo = document.getElementById("titulo-modal-categoria");
    const nombre = document.getElementById("categoria-nombre");
    const descripcion = document.getElementById("categoria-descripcion");
    const resultado = document.getElementById("resultado-categoria");
    const guardar = document.getElementById("guardar-categoria");
    const cancelar = document.getElementById("cancelar-categoria");
    const nueva = document.getElementById("boton-nueva-categoria");
    const editar = document.querySelectorAll(".boton-editar-categoria");
    let metodo = "POST";
    let url = formularioCategoria.dataset.apiUrl;
    let ocupado = false;

    function limpiarErrores() {
        resultado.hidden = true;
        resultado.textContent = "";
        for (const campo of [nombre, descripcion]) {
            campo.removeAttribute("aria-invalid");
            const error = document.getElementById(`error-${campo.id}`);
            error.hidden = true;
            error.textContent = "";
        }
    }

    function mostrarError(mensaje) {
        resultado.textContent = mensaje;
        resultado.hidden = false;
    }

    function bloquear(valor) {
        ocupado = valor;
        guardar.disabled = valor;
        cancelar.disabled = valor;
        nombre.readOnly = valor;
        descripcion.readOnly = valor;
    }

    function abrir(modo, destino) {
        formularioCategoria.reset();
        limpiarErrores();
        metodo = modo;
        url = destino;
        titulo.textContent = modo === "POST" ? "Nueva categoría" : "Editar categoría";
        modal.showModal();
    }

    nueva.addEventListener("click", () => abrir("POST", formularioCategoria.dataset.apiUrl));
    nueva.disabled = false;

    for (const boton of editar) {
        boton.addEventListener("click", async () => {
            abrir("PATCH", boton.dataset.apiUrl);
            bloquear(true);
            guardar.textContent = "Cargando...";
            let cargada = false;
            try {
                const respuesta = await fetch(url, {
                    credentials: "same-origin",
                    headers: { "Accept": "application/json" }
                });
                if (!respuesta.ok) {
                    mostrarError("No fue posible consultar la categoría.");
                    return;
                }
                const datos = await respuesta.json();
                nombre.value = datos.nombre;
                descripcion.value = datos.descripcion;
                cargada = true;
            } catch (error) {
                mostrarError("No fue posible conectar con el servidor.");
            } finally {
                bloquear(false);
                guardar.disabled = !cargada;
                guardar.textContent = "Guardar categoría";
                if (cargada) nombre.focus();
            }
        });
        boton.disabled = false;
    }

    cancelar.addEventListener("click", () => {
        if (!ocupado) modal.close();
    });
    modal.addEventListener("cancel", evento => {
        if (ocupado) evento.preventDefault();
    });
    modal.addEventListener("close", () => {
        guardar.disabled = false;
        limpiarErrores();
    });

    formularioCategoria.addEventListener("submit", async evento => {
        evento.preventDefault();
        if (ocupado || guardar.disabled) return;
        limpiarErrores();
        const datos = { nombre: nombre.value.trim(), descripcion: descripcion.value.trim() };
        const token = formularioCategoria.querySelector('[name="csrfmiddlewaretoken"]').value;
        bloquear(true);
        guardar.textContent = "Guardando...";
        let guardada = false;
        try {
            const respuesta = await fetch(url, {
                method: metodo,
                credentials: "same-origin",
                headers: {
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "X-CSRFToken": token
                },
                body: JSON.stringify(datos)
            });
            if (respuesta.status === (metodo === "POST" ? 201 : 200)) {
                guardada = true;
                window.location.reload();
                return;
            }
            if (respuesta.status === 400) {
                const errores = await respuesta.json();
                for (const campo of [nombre, descripcion]) {
                    if (errores[campo.name]) {
                        const error = document.getElementById(`error-${campo.id}`);
                        error.textContent = Array.isArray(errores[campo.name])
                            ? errores[campo.name].join(" ") : String(errores[campo.name]);
                        error.hidden = false;
                        campo.setAttribute("aria-invalid", "true");
                    }
                }
                mostrarError("Revisa la información ingresada antes de continuar.");
            } else if (respuesta.status === 401 || respuesta.status === 403) {
                mostrarError("No tienes autorización. Comprueba que tu sesión siga activa.");
            } else {
                mostrarError("No fue posible guardar la categoría. Inténtalo nuevamente.");
            }
        } catch (error) {
            mostrarError("No fue posible completar la solicitud. Comprueba la conexión.");
        } finally {
            if (!guardada) {
                bloquear(false);
                guardar.textContent = "Guardar categoría";
            }
        }
    });
}

// Desactivación y reactivación de categorías.

const botonesEstadoCategoria = document.querySelectorAll(
    ".boton-estado-categoria"
);

let actualizandoEstadoCategoria = false;

for (const boton of botonesEstadoCategoria) {
    boton.addEventListener("click", async () => {
        if (actualizandoEstadoCategoria) return;

        const activa = boton.dataset.activa === "true";
        const nombre = boton.dataset.nombre;
        const accion = activa ? "desactivar" : "reactivar";

        let mensaje = `¿Deseas ${accion} la categoría "${nombre}"?`;

        if (activa) {
            mensaje += "\n\nLas incidencias asociadas conservarán su categoría.";
        }

        if (!window.confirm(mensaje)) return;

        const token = formularioCategoria.querySelector(
            '[name="csrfmiddlewaretoken"]'
        ).value;

        const textoOriginal = boton.textContent;

        actualizandoEstadoCategoria = true;

        for (const control of botonesEstadoCategoria) {
            control.disabled = true;
        }

        boton.textContent = "Actualizando...";

        let actualizado = false;

        try {
            const respuesta = await fetch(boton.dataset.apiUrl, {
                method: "PATCH",
                credentials: "same-origin",
                headers: {
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "X-CSRFToken": token
                },
                body: JSON.stringify({
                    activa: !activa
                })
            });

            if (respuesta.status === 200) {
                actualizado = true;
                window.location.reload();
                return;
            }

            if (respuesta.status === 401 || respuesta.status === 403) {
                window.alert(
                    "No tienes autorización para realizar esta operación."
                );
            } else {
                window.alert(
                    "No fue posible actualizar el estado de la categoría."
                );
            }

        } catch (error) {
            window.alert(
                "No fue posible conectar con el servidor."
            );

        } finally {
            if (!actualizado) {
                actualizandoEstadoCategoria = false;

                for (const control of botonesEstadoCategoria) {
                    control.disabled = false;
                }

                boton.textContent = textoOriginal;
            }
        }
    });

    boton.disabled = false;
}