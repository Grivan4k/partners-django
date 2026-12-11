# Учет партнеров производителя офисной мебели

Учебная практика ПМ.01, ГБПОУ РХ «ХПК», группа ИС(ТП)-41.

Веб-приложение на Django: список партнеров компании, добавление и редактирование партнера, история реализации продукции.

## Запуск

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Данные для импорта лежат в папке `data`.
