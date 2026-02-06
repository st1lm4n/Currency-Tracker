from django.apps import AppConfig


class CurrencyConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "currency"

    def ready(self):
        # Импортируем сигналы, если они есть
        try:
            import currency.signals
        except ImportError:
            pass
