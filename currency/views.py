import time
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .services import CurrencyService, RequestLogger
from .serializers import ExchangeRateResponseSerializer


@require_GET
@api_view(["GET"])
def get_current_usd(request):
    """
    Получение текущего курса USD/RUB и истории запросов

    Returns:
        JSON с текущим курсом и историей
    """
    start_time = time.time()

    try:
        # Получаем текущий курс
        current_rate = CurrencyService.get_exchange_rate()

        if current_rate is None:
            response_data = {
                "error": "Не удалось получить курс. Сервис временно недоступен.",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            }
            response = JsonResponse(response_data, status=503)
        else:
            # Получаем историю
            history = CurrencyService.get_recent_rates()

            # Подготавливаем данные для ответа
            response_data = {
                "current_rate": float(current_rate),
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "history": [
                    {
                        "rate": float(rate.rate),
                        "timestamp": rate.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                        "source": rate.source,
                    }
                    for rate in history
                ],
            }

            # Используем сериализатор для валидации
            serializer = ExchangeRateResponseSerializer(data=response_data)
            if serializer.is_valid():
                response = Response(serializer.validated_data)
            else:
                response = Response({"error": "Ошибка сериализации данных"}, status=500)

    except Exception as e:
        response_data = {
            "error": f"Внутренняя ошибка сервера: {str(e)}",
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        response = JsonResponse(response_data, status=500)

    # Логируем запрос
    response_time = time.time() - start_time
    RequestLogger.log_request(request, response, response_time)

    return response


def health_check(request):
    """
    Проверка здоровья приложения

    Returns:
        JSON с статусом приложения
    """
    try:
        # Проверяем подключение к базе данных
        from django.db import connection

        connection.ensure_connection()

        # Проверяем наличие записей в базе
        from .models import CurrencyRate

        count = CurrencyRate.objects.count()

        response_data = {
            "status": "healthy",
            "database": "connected",
            "total_records": count,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        }

        return JsonResponse(response_data)

    except Exception as e:
        response_data = {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        }

        return JsonResponse(response_data, status=500)
