
"use strict";

const botonMenu = document.getElementById("boton-menu");
const menuLateral = document.getElementById("menu-lateral");

if (botonMenu && menuLateral) {

    function cambiarEstadoMenu(abierto) {

        menuLateral.classList.toggle("abierto", abierto);

        botonMenu.setAttribute(
            "aria-expanded",
            String(abierto)
        );

        botonMenu.setAttribute(
            "aria-label",
            abierto
                ? "Cerrar menú de navegación"
                : "Abrir menú de navegación"
        );
    }

    botonMenu.addEventListener("click", function () {

        const abierto = menuLateral.classList.contains("abierto");

        cambiarEstadoMenu(!abierto);
    });

    document.addEventListener("keydown", function (evento) {

        if (
            evento.key === "Escape" &&
            menuLateral.classList.contains("abierto")
        ) {

            cambiarEstadoMenu(false);

            botonMenu.focus();
        }
    });

    const pantallaMovil = window.matchMedia("(max-width: 768px)");

    pantallaMovil.addEventListener("change", function () {

        cambiarEstadoMenu(false);
    });
}
