from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from .perfiles import tiene_perfil_valido


class FormularioInicioSesion(AuthenticationForm):
    username = forms.CharField(
        label="Nombre de usuario",
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Ingresa tu nombre de usuario",
                "autocomplete": "username",
                "autofocus": True,
            }
        ),
    )

    password = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Ingresa tu contraseña",
                "autocomplete": "current-password",
            }
        ),
    )

    error_messages = {
        "invalid_login": "No fue posible iniciar sesión con las credenciales proporcionadas.",
        "inactive": "No fue posible iniciar sesión con las credenciales proporcionadas.",
    }

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)

        if not tiene_perfil_valido(user):
            raise ValidationError(
                self.error_messages["invalid_login"],
                code="invalid_login",
            )
