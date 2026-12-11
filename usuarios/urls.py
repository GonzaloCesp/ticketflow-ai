from django.urls import path

from .views import InicioSesionView, CierreSesionView


app_name = "usuarios"

urlpatterns = [
    path("login/", InicioSesionView.as_view(), name="login"),
    path("logout/", CierreSesionView.as_view(), name="logout"),
]
