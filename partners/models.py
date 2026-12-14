from django.core.validators import MinValueValidator
from django.db import models


class PartnerType(models.Model):
    name = models.CharField("Тип партнера", max_length=10, unique=True)

    class Meta:
        db_table = "partner_type"
        verbose_name = "Тип партнера"
        verbose_name_plural = "Типы партнеров"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Partner(models.Model):
    partner_type = models.ForeignKey(
        PartnerType,
        on_delete=models.PROTECT,
        related_name="partners",
        verbose_name="Тип партнера",
    )
    name = models.CharField("Наименование", max_length=150)
    inn = models.CharField("ИНН", max_length=12, unique=True)
    director_last_name = models.CharField("Фамилия директора", max_length=50)
    director_first_name = models.CharField("Имя директора", max_length=50)
    director_middle_name = models.CharField("Отчество директора", max_length=50, blank=True)
    phone = models.CharField("Телефон", max_length=20)
    email = models.EmailField("Email", max_length=100)
    postal_code = models.CharField("Индекс", max_length=6)
    region = models.CharField("Регион", max_length=100)
    city = models.CharField("Город", max_length=100)
    street = models.CharField("Улица", max_length=100)
    house = models.CharField("Дом", max_length=10)
    rating = models.PositiveIntegerField("Рейтинг", validators=[MinValueValidator(0)])

    class Meta:
        db_table = "partner"
        verbose_name = "Партнер"
        verbose_name_plural = "Партнеры"
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def director_full_name(self):
        parts = [self.director_last_name, self.director_first_name, self.director_middle_name]
        return " ".join(p for p in parts if p)


class ProductType(models.Model):
    name = models.CharField("Тип продукции", max_length=50, unique=True)
    coefficient = models.DecimalField("Коэффициент типа продукции", max_digits=6, decimal_places=2)

    class Meta:
        db_table = "product_type"
        verbose_name = "Тип продукции"
        verbose_name_plural = "Типы продукции"

    def __str__(self):
        return self.name


class Product(models.Model):
    product_type = models.ForeignKey(
        ProductType,
        on_delete=models.PROTECT,
        related_name="products",
        verbose_name="Тип продукции",
    )
    article = models.CharField("Артикул", max_length=10, unique=True)
    name = models.CharField("Наименование продукции", max_length=200)
    min_partner_price = models.DecimalField(
        "Минимальная стоимость для партнера", max_digits=10, decimal_places=2
    )

    class Meta:
        db_table = "product"
        verbose_name = "Продукция"
        verbose_name_plural = "Продукция"

    def __str__(self):
        return self.name


class MaterialType(models.Model):
    name = models.CharField("Тип материала", max_length=50, unique=True)
    # в исходных данных процент хранится долей: 0.001 = 0,1 %
    defect_rate = models.DecimalField("Процент брака материала", max_digits=6, decimal_places=4)

    class Meta:
        db_table = "material_type"
        verbose_name = "Тип материала"
        verbose_name_plural = "Типы материалов"

    def __str__(self):
        return self.name

    @property
    def defect_percent(self):
        return (self.defect_rate * 100).normalize()


class PartnerProduct(models.Model):
    partner = models.ForeignKey(
        Partner,
        on_delete=models.CASCADE,
        related_name="sales",
        verbose_name="Партнер",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="sales",
        verbose_name="Продукция",
    )
    quantity = models.PositiveIntegerField("Количество продукции")
    sale_date = models.DateField("Дата продажи")

    class Meta:
        db_table = "partner_product"
        verbose_name = "Реализация продукции"
        verbose_name_plural = "Реализация продукции"
        ordering = ["-sale_date"]

    def __str__(self):
        return f"{self.partner} - {self.product} ({self.quantity})"


class LoginLog(models.Model):
    # без внешних ключей: запись остается, даже если пользователя удалят
    username = models.CharField("Логин", max_length=150)
    role = models.CharField("Роль", max_length=30, blank=True)
    success = models.BooleanField("Вход выполнен")
    ip_address = models.GenericIPAddressField("IP-адрес", null=True, blank=True)
    created_at = models.DateTimeField("Дата и время", auto_now_add=True)

    class Meta:
        db_table = "login_log"
        verbose_name = "Запись журнала входов"
        verbose_name_plural = "Журнал входов"
        ordering = ["-created_at"]

    def __str__(self):
        status = "вход" if self.success else "ошибка входа"
        return f"{self.created_at:%d.%m.%Y %H:%M} {self.username} ({status})"
