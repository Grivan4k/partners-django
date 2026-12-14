from django.contrib.auth.hashers import make_password
from django.db import migrations

# учетные записи для проверки, пароли записаны в README
USERS = [
    ("admin", "admin123", "Администратор"),
    ("manager", "manager123", "Менеджер"),
]


def create_roles(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    User = apps.get_model("auth", "User")

    for name in ("Администратор", "Менеджер"):
        Group.objects.get_or_create(name=name)

    for username, password, role in USERS:
        if User.objects.filter(username=username).exists():
            continue
        is_admin = role == "Администратор"
        user = User.objects.create(
            username=username,
            password=make_password(password),
            is_staff=is_admin,
            is_superuser=is_admin,
        )
        user.groups.add(Group.objects.get(name=role))


def delete_roles(apps, schema_editor):
    apps.get_model("auth", "User").objects.filter(username__in=[u[0] for u in USERS]).delete()
    apps.get_model("auth", "Group").objects.filter(name__in=["Администратор", "Менеджер"]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
        ("partners", "0002_login_log"),
    ]

    operations = [
        migrations.RunPython(create_roles, delete_roles),
    ]
