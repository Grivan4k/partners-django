from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver

from .models import LoginLog
from .roles import get_role


def get_ip(request):
    if request is None:
        return None
    return request.META.get("REMOTE_ADDR")


@receiver(user_logged_in)
def log_login(sender, request, user, **kwargs):
    LoginLog.objects.create(
        username=user.username,
        role=get_role(user) or "",
        success=True,
        ip_address=get_ip(request),
    )


@receiver(user_login_failed)
def log_login_failed(sender, credentials, request=None, **kwargs):
    # пароль в credentials Django уже скрывает, берем только логин
    LoginLog.objects.create(
        username=credentials.get("username", "")[:150],
        success=False,
        ip_address=get_ip(request),
    )
