from django.contrib.auth.views import LoginView, LogoutView

from .forms import FormularioInicioSesion


class InicioSesionView(LoginView):
    template_name = "usuarios/login.html"
    authentication_form = FormularioInicioSesion
    redirect_authenticated_user = False


class CierreSesionView(LogoutView):
    http_method_names = ["post", "options"]
