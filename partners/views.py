from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import MaterialCalcForm, PartnerForm
from .models import LoginLog, MaterialType, Partner, PartnerType, ProductType
from .roles import ADMIN, MANAGER, ROLES, get_role, role_required, set_role
from .services import calc_material, export_partners_csv, get_discount


def get_partners_with_discount():
    partners = list(
        Partner.objects.select_related("partner_type")
        .annotate(total=Sum("sales__quantity"))
        .order_by("name")
    )
    for p in partners:
        p.discount = get_discount(p.total or 0)
    return partners


def filter_partners(partners, query, type_id):
    # фильтруем в Python: в SQLite поиск без учета регистра не работает с кириллицей
    query = query.strip().lower()
    result = []
    for p in partners:
        if type_id is not None and p.partner_type_id != type_id:
            continue
        if query:
            text = f"{p.name} {p.director_full_name}".lower()
            if query not in text:
                continue
        result.append(p)
    return result


def read_filters(data):
    query = data.get("q", "")
    try:
        type_id = int(data.get("type", ""))
    except ValueError:
        type_id = None  # "Все типы" или мусор в адресе
    return query, type_id


@role_required(ADMIN, MANAGER)
def partner_list(request):
    query, type_id = read_filters(request.GET)
    partners = filter_partners(get_partners_with_discount(), query, type_id)

    context = {"partners": partners, "query": query, "type_id": type_id}
    # при поиске на лету страница просит только список карточек
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return render(request, "partners/_partner_cards.html", context)

    context["partner_types"] = PartnerType.objects.all()
    return render(request, "partners/partner_list.html", context)


@role_required(ADMIN)
def partner_edit(request, pk=None):
    partner = get_object_or_404(Partner, pk=pk) if pk else None
    form = PartnerForm(request.POST or None, instance=partner)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Данные партнера сохранены.")
        return redirect("partners:partner_list")

    title = "Редактирование партнера" if partner else "Добавление партнера"
    return render(request, "partners/partner_form.html", {"form": form, "title": title})


@role_required(ADMIN, MANAGER)
def partner_history(request, pk):
    partner = get_object_or_404(Partner, pk=pk)
    sales = partner.sales.select_related("product").order_by("-sale_date")
    return render(request, "partners/partner_history.html", {"partner": partner, "sales": sales})


@require_POST
@role_required(ADMIN)
def partner_export(request):
    query, type_id = read_filters(request.POST)
    partners = filter_partners(get_partners_with_discount(), query, type_id)

    try:
        path = export_partners_csv(partners)
    except PermissionError:
        messages.error(
            request,
            "Не удалось сохранить файл partners.csv: нет доступа. Скорее всего, файл открыт "
            "в Excel или другой программе. Закройте его и повторите экспорт.",
        )
    except OSError as e:
        messages.error(request, f"Ошибка записи файла: {e.strerror}. Проверьте папку «Документы».")
    else:
        messages.success(request, f"Экспортировано партнеров: {len(partners)}. Файл: {path}")

    # возвращаемся к тому же отбору, который был на экране
    url = reverse("partners:partner_list")
    params = urlencode({"q": query, "type": type_id or ""})
    return redirect(f"{url}?{params}")


@role_required(ADMIN, MANAGER)
def material_calc(request):
    form = MaterialCalcForm(request.POST or None)
    result = None
    error = None

    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            amount = calc_material(
                int(data["product_type_id"]),
                int(data["material_type_id"]),
                int(data["quantity"]),
                float(data["param1"].replace(",", ".")),
                float(data["param2"].replace(",", ".")),
            )
        except ValueError:
            amount = -1  # в поле ввели не число

        if amount == -1:
            error = "Ошибка расчета: проверьте корректность введенных ID и параметров"
        else:
            defect = MaterialType.objects.get(pk=int(data["material_type_id"])).defect_percent
            defect_text = f"{defect:f}".replace(".", ",")
            result = f"Для производства требуется {amount} единиц материала (с учетом {defect_text}% брака)"

    return render(request, "partners/material_calc.html", {
        "form": form,
        "result": result,
        "error": error,
        "product_types": ProductType.objects.order_by("id"),
        "material_types": MaterialType.objects.order_by("id"),
    })


@role_required(ADMIN)
def user_list(request):
    if request.method == "POST":
        try:
            user = User.objects.get(pk=int(request.POST["user_id"]))
        except (KeyError, ValueError, User.DoesNotExist):
            messages.error(request, "Пользователь не найден.")
            return redirect("partners:user_list")

        role = request.POST.get("role")
        if user == request.user:
            # иначе администратор может случайно лишить себя доступа
            messages.error(request, "Нельзя изменить роль своей учетной записи.")
        elif role not in ROLES:
            messages.error(request, "Выберите роль из списка.")
        else:
            set_role(user, role)
            messages.success(request, f"Пользователю {user.username} назначена роль «{role}».")
        return redirect("partners:user_list")

    users = list(User.objects.order_by("username"))
    for u in users:
        u.role = get_role(u)
    return render(request, "partners/user_list.html", {"users": users, "roles": ROLES})


@role_required(ADMIN)
def login_log(request):
    records = LoginLog.objects.all()[:200]
    return render(request, "partners/login_log.html", {"records": records})
