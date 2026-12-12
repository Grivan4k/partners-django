import re

from django import forms

from .models import Partner

EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)*\.[A-Za-zА-Яа-я]{2,}$")
PHONE_RE = re.compile(r"^[\d\s()+-]+$")


class PartnerForm(forms.ModelForm):
    # рейтинг и email - обычные текстовые поля, проверяем их сами,
    # чтобы выводить понятные сообщения, а не стандартные
    rating = forms.CharField(label="Рейтинг")
    email = forms.CharField(label="Email")

    class Meta:
        model = Partner
        fields = [
            "name", "partner_type", "inn", "rating",
            "director_last_name", "director_first_name", "director_middle_name",
            "postal_code", "region", "city", "street", "house",
            "phone", "email",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["partner_type"].empty_label = "Выберите тип"
        for field in self.fields.values():
            field.error_messages["required"] = "Поле обязательно для заполнения."

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if not name:
            raise forms.ValidationError("Введите наименование партнера.")
        return name

    def clean_inn(self):
        inn = self.cleaned_data["inn"].strip()
        if not inn.isdigit() or len(inn) not in (10, 12):
            raise forms.ValidationError("ИНН состоит из 10 или 12 цифр, без пробелов и букв.")
        return inn

    def clean_rating(self):
        value = self.cleaned_data["rating"].strip()
        try:
            rating = int(value)
        except ValueError:
            # сюда попадаем при буквах, пустой строке и дробных числах вроде 7.5
            raise forms.ValidationError(
                "Рейтинг должен быть целым числом, например 7. Буквы и дробные числа не допускаются."
            )
        if rating < 0:
            raise forms.ValidationError("Рейтинг не может быть отрицательным. Введите число от 0.")
        return rating

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        if not PHONE_RE.match(phone):
            raise forms.ValidationError(
                "Телефон может содержать только цифры, пробелы и символы + - ( ). Пример: 493 123 45 67."
            )
        digits = sum(ch.isdigit() for ch in phone)
        if digits < 10:
            raise forms.ValidationError(f"В номере {digits} цифр, а нужно не меньше 10.")
        return phone

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if "@" not in email:
            raise forms.ValidationError("В адресе почты нет символа @. Пример: info@mebel.ru.")
        if not EMAIL_RE.match(email):
            raise forms.ValidationError("После @ должен быть домен с точкой, например mebel.ru.")
        return email

    def clean_postal_code(self):
        code = self.cleaned_data["postal_code"].strip()
        if not (code.isdigit() and len(code) == 6):
            raise forms.ValidationError("Индекс состоит из 6 цифр.")
        return code


class MaterialCalcForm(forms.Form):
    product_type_id = forms.CharField(label="ID типа продукции")
    material_type_id = forms.CharField(label="ID типа материала")
    quantity = forms.CharField(label="Количество продукции, шт.")
    param1 = forms.CharField(label="Параметр продукции 1")
    param2 = forms.CharField(label="Параметр продукции 2")
