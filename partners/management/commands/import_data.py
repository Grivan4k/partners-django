from datetime import datetime
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from openpyxl import load_workbook

from partners.models import MaterialType, Partner, PartnerProduct, PartnerType, Product, ProductType


def read_rows(path):
    ws = load_workbook(path, data_only=True).active
    rows = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] is None:
            continue
        rows.append(row)
    return rows


def split_address(address):
    # "652050, Кемеровская область, город Юрга, ул. Лесная, 15"
    parts = [p.strip() for p in address.split(",")]
    if len(parts) != 5:
        raise CommandError(f"Не получилось разобрать адрес: {address}")
    postal_code, region, city, street, house = parts
    if city.startswith("город "):
        city = city[len("город "):]
    return postal_code, region, city, street, house


class Command(BaseCommand):
    help = "Загружает данные из xlsx-файлов папки data"

    def add_arguments(self, parser):
        parser.add_argument("--folder", default=str(settings.BASE_DIR / "data"))

    @transaction.atomic
    def handle(self, *args, **options):
        folder = Path(options["folder"])

        PartnerProduct.objects.all().delete()
        Product.objects.all().delete()
        Partner.objects.all().delete()
        for model in (PartnerType, ProductType, MaterialType):
            model.objects.all().delete()

        for name, coef in read_rows(folder / "Product_type_import.xlsx"):
            ProductType.objects.create(name=name.strip(), coefficient=Decimal(str(coef)))

        for name, defect in read_rows(folder / "Material_type_import.xlsx"):
            MaterialType.objects.create(name=name.strip(), defect_rate=Decimal(str(defect)))

        for type_name, name, article, price in read_rows(folder / "Products_import.xlsx"):
            Product.objects.create(
                product_type=ProductType.objects.get(name=type_name.strip()),
                name=name.strip(),
                article=str(article),
                min_partner_price=Decimal(str(price)),
            )

        for row in read_rows(folder / "Partners_import.xlsx"):
            type_name, name, director, email, phone, address, inn, rating = row
            partner_type, _ = PartnerType.objects.get_or_create(name=type_name.strip())
            last_name, first_name, *middle = director.split()
            postal_code, region, city, street, house = split_address(address)
            Partner.objects.create(
                partner_type=partner_type,
                name=name.strip(),
                inn=str(inn),
                director_last_name=last_name,
                director_first_name=first_name,
                director_middle_name=" ".join(middle),
                phone=str(phone).strip(),
                email=email.strip(),
                postal_code=postal_code,
                region=region,
                city=city,
                street=street,
                house=house,
                rating=int(rating),
            )

        for product_name, partner_name, quantity, sale_date in read_rows(folder / "Partner_products_import.xlsx"):
            if isinstance(sale_date, datetime):
                sale_date = sale_date.date()
            PartnerProduct.objects.create(
                partner=Partner.objects.get(name=partner_name.strip()),
                product=Product.objects.get(name=product_name.strip()),
                quantity=int(quantity),
                sale_date=sale_date,
            )

        self.stdout.write(self.style.SUCCESS(
            f"Загружено: партнеров {Partner.objects.count()}, "
            f"продукции {Product.objects.count()}, продаж {PartnerProduct.objects.count()}"
        ))
