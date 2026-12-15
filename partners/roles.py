from functools import wraps

from django.core.exceptions import PermissionDenied

ADMIN = "Администратор"
MANAGER = "Менеджер"
ROLES = [ADMIN, MANAGER]


def get_role(user):
    """Роль пользователя по его группе. Нет группы - нет роли (None)."""
    if not user.is_authenticated:
        return None
    group = user.groups.filter(name__in=ROLES).first()
    return group.name if group else None


def is_admin(user):
    return get_role(user) == ADMIN


def check_role(user, roles):
    role = get_role(user)
    if role is None:
        raise PermissionDenied("Вашей учетной записи не назначена роль. Обратитесь к администратору.")
    if role not in roles:
        raise PermissionDenied(f"Это действие недоступно для роли «{role}».")


def role_required(*roles):
    """Декоратор для обычных функций-обработчиков."""
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            check_role(request.user, roles)
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


class RoleRequiredMixin:
    """То же для классов: роли перечисляются в allowed_roles."""
    allowed_roles = ROLES

    def dispatch(self, request, *args, **kwargs):
        check_role(request.user, self.allowed_roles)
        return super().dispatch(request, *args, **kwargs)


def set_role(user, role):
    if role not in ROLES:
        raise ValueError(f"Неизвестная роль: {role}")
    user.groups.remove(*user.groups.filter(name__in=ROLES))
    user.groups.add(user.groups.model.objects.get(name=role))
    # в стандартную админку Django пускаем только администратора
    user.is_staff = user.is_superuser = role == ADMIN
    user.save()


def roles_context(request):
    role = get_role(request.user)
    return {"user_role": role, "is_admin": role == ADMIN}
