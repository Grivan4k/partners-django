# Учет партнеров производителя офисной мебели

Учебная практика ПМ.01, ГБПОУ РХ «ХПК», группа ИС(ТП)-41.

Веб-приложение на Django: список партнеров компании, добавление и редактирование партнера, история реализации продукции.

## Запуск

Нужен Python 3.8 или новее. На Python 3.8 и 3.9 pip поставит Django 4.2, на 3.10 и новее - Django 5.1, проект работает на обеих.

Linux:

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py import_data
python manage.py runserver
```

Если `python3 -m venv` пишет про `ensurepip`, установите пакет venv
(Debian/Ubuntu/Mint: `sudo apt install python3-venv`).

Windows:

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py import_data
python manage.py runserver
```

Если PowerShell пишет, что выполнение сценариев отключено, перед активацией выполните
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` (действует только в этом окне)
или откройте командную строку cmd и запустите `venv\Scripts\activate.bat`.

`migrate` создает роли «Администратор» и «Менеджер» и двух пользователей:

| Логин | Пароль | Роль |
|---|---|---|
| admin | admin123 | Администратор |
| manager | manager123 | Менеджер |

Менеджер видит список партнеров, историю реализации и расчет материала.
Администратор может все, в том числе менять роли на странице «Пользователи»
и смотреть журнал входов. Новых пользователей добавляет администратор
в стандартной админке Django (`/admin/`).

`import_data` загружает файлы из папки `data` (старые записи удаляются).

Что есть:
- список партнеров со скидкой, поиск по названию и ФИО директора, фильтр по типу;
- добавление и редактирование партнера с проверкой полей;
- история реализации продукции партнером;
- расчет потребности в материале;
- экспорт текущего списка в `Документы/partners.csv`;
- вход по логину и паролю, роли, журнал входов.

Тесты: `python manage.py test partners`.

Оформление - Bootstrap 5.3 и Bootstrap Icons, файлы лежат в `static/vendor`,
поэтому интернет для работы не нужен. Цвета и отсутствие скруглений заданы
в `static/css/custom.css`.

Макеты страниц - в папке `docs/mockups`, ER-диаграмма - в `docs`.
