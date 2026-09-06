from django.apps import AppConfig


class MenuConfig(AppConfig):
    name = 'menu'

    def ready(self):
        # Kesh signallarini ro'yxatdan o'tkazish
        from . import signals  # noqa: F401
