from django.db import models
from django.core.validators import MinValueValidator


class CurrencyRate(models.Model):
    """Модель для хранения курсов валют"""

    rate = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        validators=[MinValueValidator(0)],
        help_text="Курс USD к RUB",
    )
    timestamp = models.DateTimeField(
        auto_now_add=True, help_text="Время получения курса"
    )
    source = models.CharField(
        max_length=100, default="exchangerate-api", help_text="Источник данных"
    )

    class Meta:
        ordering = ["-timestamp"]
        verbose_name = "Курс валюты"
        verbose_name_plural = "Курсы валют"
        indexes = [
            models.Index(fields=["-timestamp"]),
        ]

    def __str__(self):
        # Форматируем с 4 знаками после запятой
        formatted_rate = f"{self.rate:.4f}"
        return (
            f"USD/RUB: {formatted_rate} ({self.timestamp.strftime('%Y-%m-%d %H:%M')})"
        )


class RequestLog(models.Model):
    """Модель для логирования запросов к API"""

    endpoint = models.CharField(max_length=200)
    status_code = models.IntegerField()
    response_time = models.FloatField(help_text="Время ответа в секундах")
    timestamp = models.DateTimeField(auto_now_add=True)
    user_agent = models.TextField(blank=True, null=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)

    class Meta:
        ordering = ["-timestamp"]
        verbose_name = "Лог запроса"
        verbose_name_plural = "Логи запросов"

    def __str__(self):
        return f"{self.endpoint} - {self.status_code} ({self.timestamp})"
