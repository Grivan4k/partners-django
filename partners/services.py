import csv
from decimal import ROUND_CEILING, Decimal, InvalidOperation
from pathlib import Path

from .models import MaterialType, ProductType

# (граница количества, скидка %) - граница не включается
DISCOUNT_STEPS = [
    (10_000, 0),
    (50_000, 5),
    (300_000, 10),
]
MAX_DISCOUNT = 15


def get_discount(total_quantity):
    for limit, discount in DISCOUNT_STEPS:
        if total_quantity < limit:
            return discount
    return MAX_DISCOUNT


def calc_material(product_type_id, material_type_id, quantity, param1, param2):
    """Сколько материала нужно на quantity единиц продукции с учетом брака.

    Возвращает целое число (округление вверх) или -1, если данные неверные.
    """
    # количество и id должны быть именно целыми, bool тоже отсекаем
    for value in (product_type_id, material_type_id, quantity):
        if not isinstance(value, int) or isinstance(value, bool):
            return -1

    try:
        p1 = Decimal(str(param1))
        p2 = Decimal(str(param2))
    except InvalidOperation:
        return -1

    if quantity <= 0 or p1 <= 0 or p2 <= 0:
        return -1

    try:
        product_type = ProductType.objects.get(pk=product_type_id)
        material_type = MaterialType.objects.get(pk=material_type_id)
    except (ProductType.DoesNotExist, MaterialType.DoesNotExist):
        return -1

    per_item = p1 * p2 * product_type.coefficient
    total = per_item * quantity * (1 + material_type.defect_rate)
    return int(total.to_integral_value(rounding=ROUND_CEILING))


def export_partners_csv(partners, folder=None):
    """Сохраняет список партнеров в partners.csv. Ошибки записи ловит вызывающий код."""
    folder = Path(folder) if folder else Path.home() / "Documents"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "partners.csv"

    # utf-8-sig и ";" - чтобы Excel сразу открыл файл с кириллицей по столбцам
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["Тип", "Наименование", "Директор", "Телефон", "Email", "Рейтинг", "Скидка, %"])
        for p in partners:
            writer.writerow([
                p.partner_type.name, p.name, p.director_full_name,
                p.phone, p.email, p.rating, p.discount,
            ])
    return path
