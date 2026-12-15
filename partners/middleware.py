from django.contrib.auth.views import redirect_to_login
from django.urls import Resolver404, resolve

# страницы, которые открываются без входа
OPEN_URL_NAMES = {"login", "logout"}


class LoginRequiredMiddleware:
    """Без входа пускает только на страницу входа, статику и админку Django.

    В Django 5.1 есть такой же стандартный класс, но свой работает и на Django 4.2.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.user.is_authenticated and not self.is_open(request.path_info):
            return redirect_to_login(request.get_full_path())
        return self.get_response(request)

    def is_open(self, path):
        # у админки Django своя страница входа
        if path.startswith("/static/") or path.startswith("/admin/"):
            return True
        try:
            name = resolve(path).url_name
        except Resolver404:
            return True  # несуществующую страницу Django сам покажет как 404
        return name in OPEN_URL_NAMES
