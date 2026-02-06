from rest_framework import serializers
from .models import CurrencyRate


class CurrencyRateSerializer(serializers.ModelSerializer):
    """Сериализатор для курсов валют"""

    timestamp = serializers.DateTimeField(format="%Y-%m-%d %H:%M:%S")

    class Meta:
        model = CurrencyRate
        fields = ["rate", "timestamp", "source"]


class ExchangeRateResponseSerializer(serializers.Serializer):
    """Сериализатор для ответа API"""

    current_rate = serializers.DecimalField(max_digits=10, decimal_places=4)
    timestamp = serializers.DateTimeField(format="%Y-%m-%d %H:%M:%S")
    history = CurrencyRateSerializer(many=True)

    def to_representation(self, instance):
        """Преобразование данных для ответа"""
        data = super().to_representation(instance)

        # Если история пустая, возвращаем пустой список
        if not data["history"]:
            data["history"] = []

        return data
