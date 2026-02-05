from django.test import TestCase, Client
from django.core.cache import cache
from unittest.mock import patch, MagicMock
from decimal import Decimal
import time
import datetime
from django.utils import timezone
from .models import CurrencyRate
from .services import CurrencyService


class CurrencyServiceTestCase(TestCase):
    """Тесты для сервиса валют"""

    def setUp(self):
        """Настройка тестовых данных"""
        self.client = Client()
        cache.clear()

        # Очищаем базу данных
        CurrencyRate.objects.all().delete()

        # Используем явно заданные, разные временные метки
        now = timezone.now()

        # Первый курс - время устанавливаем явно
        self.rate1 = CurrencyRate.objects.create(
            rate=Decimal("90.5000"),
            timestamp=now.replace(second=0, microsecond=0),  # секунды = 0
            source="test",
        )

        # Второй курс - на 30 секунд позже
        self.rate2 = CurrencyRate.objects.create(
            rate=Decimal("91.0000"),
            timestamp=now.replace(second=30, microsecond=0),  # секунды = 30
            source="test",
        )

    def tearDown(self):
        """Очистка после тестов"""
        cache.clear()
        CurrencyRate.objects.all().delete()

    @patch("currency.services.requests.get")
    def test_fetch_exchange_rate_success(self, mock_get):
        """Тест успешного получения курса от API"""
        # Мокируем ответ API
        mock_response = MagicMock()
        mock_response.json.return_value = {"rates": {"RUB": 92.4567}}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        rate = CurrencyService._fetch_exchange_rate()

        self.assertIsNotNone(rate)
        self.assertEqual(rate, Decimal("92.4567"))

    @patch("currency.services.requests.get")
    def test_fetch_exchange_rate_failure(self, mock_get):
        """Тест ошибки при получении курса"""
        from requests.exceptions import RequestException

        mock_get.side_effect = RequestException("API error")

        rate = CurrencyService._fetch_exchange_rate()

        self.assertIsNone(rate)

    def test_get_cached_rate(self):
        """Тест получения курса из кэша"""
        # Сохраняем курс в кэш
        cache.set(CurrencyService.CACHE_KEY_LAST_RATE, "95.50", 300)

        rate = CurrencyService._get_cached_rate()

        self.assertIsNotNone(rate)
        self.assertEqual(rate, Decimal("95.50"))

    def test_get_cached_rate_from_db(self):
        """Тест получения курса из базы данных"""
        # Удаляем кэш
        cache.delete(CurrencyService.CACHE_KEY_LAST_RATE)

        # Получаем курс из базы через сервис
        rate = CurrencyService._get_cached_rate()

        # Должен вернуться последний курс (самый свежий по timestamp)
        self.assertIsNotNone(rate)
        self.assertEqual(rate, Decimal("91.0000"))

    @patch("currency.services.CurrencyService._fetch_exchange_rate")
    def test_get_exchange_rate_with_cache(self, mock_fetch):
        """Тест получения курса с учетом кэширования"""
        # Устанавливаем время последнего запроса и курс в кэше
        cache.set(CurrencyService.CACHE_KEY_LAST_REQUEST, time.time(), 300)
        cache.set(CurrencyService.CACHE_KEY_LAST_RATE, "95.50", 300)

        # Запускаем получение курса
        rate = CurrencyService.get_exchange_rate()

        # Должен вернуться кэшированный курс, а не вызываться API
        mock_fetch.assert_not_called()
        self.assertEqual(rate, Decimal("95.50"))

    def test_get_recent_rates(self):
        """Тест получения истории курсов"""
        rates = CurrencyService.get_recent_rates(limit=1)

        self.assertEqual(len(rates), 1)
        # Должен вернуться последний курс (самый свежий по timestamp)
        self.assertEqual(rates[0].rate, Decimal("91.0000"))


class CurrencyViewsTestCase(TestCase):
    """Тесты для views"""

    def setUp(self):
        self.client = Client()
        CurrencyRate.objects.create(
            rate=Decimal("90.5000"), source="test", timestamp=timezone.now()
        )

    def test_get_current_usd_endpoint(self):
        """Тест основного endpoint"""
        response = self.client.get("/get-current-usd/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("current_rate", response.json())
        self.assertIn("history", response.json())

    def test_health_check_endpoint(self):
        """Тест endpoint проверки здоровья"""
        response = self.client.get("/health/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "healthy")


class CurrencyModelsTestCase(TestCase):
    """Тесты моделей"""

    def test_currency_rate_str(self):
        """Тест строкового представления CurrencyRate"""
        test_time = timezone.datetime(2026, 2, 5, 10, 27, 0, tzinfo=timezone.utc)
        rate = CurrencyRate.objects.create(
            rate=Decimal("92.5000"), source="test", timestamp=test_time
        )

        expected_str = f"USD/RUB: 92.5000 ({rate.timestamp.strftime('%Y-%m-%d %H:%M')})"
        self.assertEqual(str(rate), expected_str)
