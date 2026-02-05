import time
import logging
from decimal import Decimal
from typing import Optional
from django.core.cache import cache
from django.conf import settings
from django.utils import timezone
import requests
from requests.exceptions import RequestException, Timeout, ConnectionError
from .models import CurrencyRate, RequestLog

logger = logging.getLogger(__name__)


class CurrencyService:
    """Сервис для работы с курсами валют"""

    CACHE_KEY_LAST_RATE = "currency_last_rate"
    CACHE_KEY_LAST_REQUEST = "currency_last_request_time"

    @classmethod
    def get_exchange_rate(cls) -> Optional[Decimal]:
        """
        Получение текущего курса USD/RUB с соблюдением ограничения по времени

        Returns:
            Decimal: текущий курс или None при ошибке
        """
        # Проверяем время последнего запроса
        last_request_time = cache.get(cls.CACHE_KEY_LAST_REQUEST)
        current_time = time.time()

        if last_request_time:
            time_diff = current_time - last_request_time
            if time_diff < settings.CURRENCY_CONFIG["MIN_INTERVAL_SECONDS"]:
                logger.info(
                    f"Слишком частый запрос. Прошло {time_diff:.2f} секунд, требуется минимум {settings.CURRENCY_CONFIG['MIN_INTERVAL_SECONDS']} секунд"
                )
                # Возвращаем кэшированный курс
                cached_rate = cls._get_cached_rate()
                if cached_rate:
                    return cached_rate

        try:
            # Получаем курс от API
            rate = cls._fetch_exchange_rate()

            if rate is None:
                logger.warning("Не удалось получить курс от API")
                return cls._get_cached_rate()

            # Сохраняем в кэш
            cache.set(
                cls.CACHE_KEY_LAST_RATE,
                str(rate),
                settings.CURRENCY_CONFIG["CACHE_TIMEOUT"],
            )
            cache.set(
                cls.CACHE_KEY_LAST_REQUEST,
                current_time,
                settings.CURRENCY_CONFIG["CACHE_TIMEOUT"],
            )

            # Сохраняем в базу данных с текущим временем
            CurrencyRate.objects.create(
                rate=rate,
                timestamp=timezone.now(),  # Явно задаем время
                source=settings.CURRENCY_CONFIG["API_URL"],
            )

            logger.info(f"Успешно получен курс: {rate}")
            return rate

        except Exception as e:
            logger.error(f"Ошибка при получении курса: {str(e)}")
            return cls._get_cached_rate()

    @classmethod
    def _fetch_exchange_rate(cls) -> Optional[Decimal]:
        """
        Получение курса от внешнего API

        Returns:
            Decimal: курс USD/RUB или None при ошибке
        """
        try:
            api_url = settings.CURRENCY_CONFIG["API_URL"]
            api_key = settings.CURRENCY_CONFIG.get("API_KEY")

            headers = {}
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"

            response = requests.get(api_url, headers=headers, timeout=10)
            response.raise_for_status()

            data = response.json()

            # API возвращает курс USD к различным валютам
            rub_rate = data.get("rates", {}).get("RUB")

            if rub_rate:
                return Decimal(str(rub_rate)).quantize(Decimal("0.0001"))

            logger.error(f"Курс RUB не найден в ответе API: {data}")
            return None

        except (RequestException, Timeout, ConnectionError) as e:
            logger.error(f"Ошибка сети при запросе к API: {str(e)}")
            return None
        except (ValueError, KeyError, TypeError) as e:
            logger.error(f"Ошибка парсинга ответа API: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Непредвиденная ошибка при получении курса: {str(e)}")
            return None

    @classmethod
    def _get_cached_rate(cls) -> Optional[Decimal]:
        """
        Получение курса из кэша или последнего из базы данных

        Returns:
            Decimal: курс или None если нет данных
        """
        # Пробуем получить из кэша
        cached_rate = cache.get(cls.CACHE_KEY_LAST_RATE)
        if cached_rate:
            try:
                return Decimal(cached_rate)
            except:
                pass

        # Если в кэше нет, берем последний из базы
        try:
            last_rate = CurrencyRate.objects.order_by("-timestamp").first()
            if last_rate:
                cache.set(
                    cls.CACHE_KEY_LAST_RATE,
                    str(last_rate.rate),
                    settings.CURRENCY_CONFIG["CACHE_TIMEOUT"],
                )
                return last_rate.rate
        except Exception as e:
            logger.error(f"Ошибка при получении курса из базы: {str(e)}")

        return None

    @classmethod
    def get_recent_rates(cls, limit: int = None) -> list:
        """
        Получение последних курсов

        Args:
            limit: количество записей (по умолчанию из настроек)

        Returns:
            list: список последних курсов
        """
        if limit is None:
            limit = settings.CURRENCY_CONFIG["HISTORY_LIMIT"]

        try:
            rates = CurrencyRate.objects.order_by("-timestamp")[:limit]
            return list(rates)
        except Exception as e:
            logger.error(f"Ошибка при получении истории курсов: {str(e)}")
            return []


class RequestLogger:
    """Логирование запросов к API"""

    @staticmethod
    def log_request(request, response, response_time: float):
        """
        Логирование информации о запросе

        Args:
            request: объект запроса Django
            response: объект ответа Django
            response_time: время выполнения в секундах
        """
        try:
            RequestLog.objects.create(
                endpoint=request.path,
                status_code=response.status_code,
                response_time=response_time,
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
                ip_address=request.META.get("REMOTE_ADDR", ""),
            )
        except Exception as e:
            logger.error(f"Ошибка при логировании запроса: {str(e)}")
