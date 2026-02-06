# Currency Tracker - Django приложение

Приложение для отслеживания курса USD/RUB с ограничением частоты запросов.

## Установка

1. Клонируйте репозиторий:
```bash
git clone https://github.com/your-username/currency-tracker-django.git
cd currency-tracker-django
```
2. Создайте виртуальное окружение:

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows
```

3. Установите зависимости:

```bash
pip install -r requirements.txt
```
4. Настройте переменные окружения:

```bash
cp .env.example .env
# отредактируйте .env файл
```

5. Выполните миграции:

```bash
python manage.py migrate
```
6. Создайте суперпользователя (опционально):

```bash
python manage.py createsuperuser
```

7. Запустите сервер:

```bash
python manage.py runserver
```

## Использование

- GET запрос на /get-current-usd/ возвращает текущий курс и историю

- Админка доступна по /admin/ (требуется авторизация)

## API Endpoints

- GET /get-current-usd/ - получение текущего курса и истории

Пример ответа:

```json
{
    "current_rate": 92.45,
    "timestamp": "2023-10-10T12:00:00Z",
    "history": [
        {
            "rate": 92.45,
            "timestamp": "2023-10-10T12:00:00Z"
        },
        ...
    ]
}
```

## Особенности

- Ограничение запросов к внешнему API: не чаще 1 раза в 10 секунд

- Кэширование последнего успешного курса

- История сохраняется в базе данных

- Поддержка PostgreSQL/SQLite



