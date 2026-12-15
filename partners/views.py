from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Prefetch, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from .forms import MaterialCalcForm, PartnerForm
from .models import LoginLog, MaterialType, Partner, PartnerProduct, PartnerType, ProductType
from .roles import ADMIN, MANAGER, ROLES, RoleRequiredMixin, get_role, role_required, set_role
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


def filter_partners(partners, query, type_id, with_discount=False):
    # фильтруем в Python: в SQLite поиск без учета регистра не работает с кириллицей
    query = query.strip().lower()
    result = []
    for p in partners:
        if type_id is not None and p.partner_type_id != type_id:
            continue
        if with_discount and p.discount == 0:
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
    with_discount = data.get("with_discount") == "1"
    return query, type_id, with_discount


def get_filtered_partners(data):
    query, type_id, with_discount = read_filters(data)
    return filter_partners(get_partners_with_discount(), query, type_id, with_discount)


class PartnerListView(RoleRequiredMixin, ListView):
    allowed_roles = [ADMIN, MANAGER]
    template_name = "partners/partner_list.html"
    context_object_name = "partners"
    paginate_by = 4

    def get_queryset(self):
        # список, а не QuerySet: скидка считается в Python, Paginator работает и со списком
        return get_filtered_partners(self.request.GET)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query, type_id, with_discount = read_filters(self.request.GET)
        params = self.request.GET.copy()
        params.pop("page", None)
        context.update({
            "query": query,
            "type_id": type_id,
            "with_discount": with_discount,
            "partner_types": PartnerType.objects.all(),
            "filter_params": params.urlencode(),  # для ссылок пагинации
        })
        return context

    def get_template_names(self):
        # при поиске на лету страница просит только блок с карточками
        if self.request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return ["partners/_partner_cards.html"]
        return [self.template_name]


class PartnerDetailView(RoleRequiredMixin, DetailView):
    allowed_roles = [ADMIN, MANAGER]
    model = Partner
    template_name = "partners/partner_detail.html"
    context_object_name = "partner"

    def get_queryset(self):
        sales = PartnerProduct.objects.select_related("product__product_type").order_by("-sale_date")
        return (
            super().get_queryset()
            .select_related("partner_type")
            .prefetch_related(Prefetch("sales", queryset=sales))
        )

    def get_object(self, queryset=None):
        partner = super().get_object(queryset)
        # продажи уже загружены prefetch_related, повторного запроса не будет
        partner.total = sum(s.quantity for s in partner.sales.all())
        partner.discount = get_discount(partner.total)
        return partner


class PartnerFormMixin(RoleRequiredMixin):
    allowed_roles = [ADMIN]
    model = Partner
    form_class = PartnerForm
    template_name = "partners/partner_form.html"


class PartnerCreateView(PartnerFormMixin, CreateView):
    success_url = reverse_lazy("partners:partner_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Партнер «{self.object.name}» добавлен.")
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Добавление партнера"
        return context


class PartnerUpdateView(PartnerFormMixin, UpdateView):

    def form_valid(self, form):
        if not form.has_changed():
            messages.info(self.request, "Изменений нет, данные партнера остались прежними.")
            return redirect(self.get_success_url())
        response = super().form_valid(form)
        messages.success(self.request, "Данные партнера сохранены.")
        return response

    def get_success_url(self):
        return reverse("partners:partner_detail", kwargs={"pk": self.object.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Редактирование партнера"
        return context


@role_required(ADMIN, MANAGER)
def partner_history(request, pk):
    partner = get_object_or_404(Partner, pk=pk)
    sales = partner.sales.select_related("product").order_by("-sale_date")
    return render(request, "partners/partner_history.html", {"partner": partner, "sales": sales})


@require_POST
@role_required(ADMIN)
def partner_export(request):
    partners = get_filtered_partners(request.POST)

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
    query, type_id, with_discount = read_filters(request.POST)
    params = {"q": query, "type": type_id or ""}
    if with_discount:
        params["with_discount"] = "1"
    return redirect(f"{reverse('partners:partner_list')}?{urlencode(params)}")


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
