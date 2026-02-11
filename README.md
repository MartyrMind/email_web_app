# 📧 Email Web App

Учебный веб-сервер на FastAPI для отправки электронных писем с поддержкой вложений и массовой рассылки.

## ✨ Возможности

- 📧 **Отправка писем** одному или нескольким получателям (до 100)
- 📎 **Поддержка вложений** любого типа (с ограничением по размеру)
- 🎨 **Markdown форматирование** - автоматическая конвертация в HTML
- ⚡ **Асинхронная отправка** - не блокирует HTTP запрос
- ✅ **Валидация данных** - проверка email-адресов, размеров файлов
- 📊 **Отслеживание статуса** для каждого получателя отдельно
- 🔒 **Поддержка SMTP серверов**: Gmail, Yandex, Outlook, Mail.ru
- 🧪 **Тестовый режим** для разработки без реальной отправки
- 📚 **Автоматическая документация** через Swagger UI

## 🛠 Технологии

- **FastAPI** - современный веб-фреймворк
- **aiosmtplib** - асинхронный SMTP клиент
- **Pydantic Settings** - управление конфигурацией через .env
- **Loguru** - продвинутое логирование
- **Markdown** - конвертация в HTML для красивых писем
- **Uvicorn** - ASGI сервер

## 📦 Установка

### 1. Клонирование репозитория

```bash
git clone <repository-url>
cd email_web_app
```

### 2. Установка зависимостей

```bash
# Через Poetry (рекомендуется)
poetry install

# Или через pip
pip install -e .
```

### 3. Настройка конфигурации

Скопируйте `.env.example` в `.env` и заполните настройки:

```bash
cp .env.example .env
```

Откройте `.env` и настройте нужные SMTP серверы:

```env
# Режим работы
TEST_MODE=True  # False для реальной отправки

# Gmail (требуется App Password!)
GMAIL_EMAIL=your-email@gmail.com
GMAIL_PASSWORD=your-app-password

# Yandex
YANDEX_EMAIL=your-email@yandex.ru
YANDEX_PASSWORD=your-password

# Outlook
OUTLOOK_EMAIL=your-email@outlook.com
OUTLOOK_PASSWORD=your-password

# Mail.ru
MAILRU_EMAIL=your-email@mail.ru
MAILRU_PASSWORD=your-password
```

## 🔐 Настройка SMTP серверов

### Gmail

1. Включите двухфакторную аутентификацию
2. Создайте **App Password**: https://myaccount.google.com/apppasswords
3. Используйте App Password (НЕ обычный пароль!)

### Yandex

1. Перейдите: https://id.yandex.ru/security/app-passwords
2. Создайте пароль приложения или используйте обычный пароль

### Outlook

- Используйте обычный пароль учетной записи Microsoft

### Mail.ru

- Используйте обычный пароль или создайте пароль приложения

## 🚀 Запуск

### Режим разработки

```bash
# Через Poetry
poetry run python -m email_web_app.main

# Или через uvicorn с hot-reload
poetry run uvicorn email_web_app.main:app --reload --host 0.0.0.0 --port 8000
```

### Режим production

```bash
poetry run uvicorn email_web_app.main:app --host 0.0.0.0 --port 8000
```

Сервер будет доступен по адресу: **http://localhost:8000**

## 📖 Документация API

После запуска откройте в браузере:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🔥 Примеры использования

### 1. Проверка статуса сервиса

```bash
curl http://localhost:8000/health
```

Ответ:

```json
{
  "status": "healthy",
  "app_name": "Email Web App",
  "version": "0.1.0",
  "test_mode": true,
  "configured_servers": ["Gmail", "Yandex"]
}
```

### 2. Список доступных серверов

```bash
curl http://localhost:8000/servers
```

### 3. Отправка простого письма

```bash
curl -X POST http://localhost:8000/send-email \
  -H "Content-Type: application/json" \
  -d '{
    "recipients": ["user@example.com"],
    "subject": "Тестовое письмо",
    "body": "# Привет!\n\nЭто **тестовое** письмо с Markdown форматированием.",
    "server": "Gmail"
  }'
```

Ответ:

```json
{
  "task_id": "a1b2c3d4",
  "message": "Email task created and queued for sending via Gmail",
  "recipients_count": 1,
  "recipients": [
    {
      "recipient": "user@example.com",
      "status": "waiting",
      "message": null
    }
  ]
}
```

### 4. Отправка письма с вложениями

```bash
curl -X POST http://localhost:8000/send-email \
  -H "Content-Type: application/json" \
  -d '{
    "recipients": ["user1@example.com", "user2@example.com"],
    "subject": "Отчет",
    "body": "Добрый день!\n\nВо вложении отчет за месяц.",
    "server": "Gmail",
    "attachment_paths": ["/path/to/report.pdf", "/path/to/data.xlsx"]
  }'
```

### 5. Проверка статуса отправки

```bash
curl http://localhost:8000/status/a1b2c3d4
```

Ответ:

```json
{
  "task_id": "a1b2c3d4",
  "recipients": [
    {
      "recipient": "user@example.com",
      "status": "success",
      "message": "Email sent successfully"
    }
  ]
}
```

## 📝 Markdown форматирование

Email поддерживает Markdown, который автоматически конвертируется в HTML:

```markdown
# Заголовок 1
## Заголовок 2

**Жирный текст** и *курсив*

- Список
- Элементов

1. Нумерованный
2. Список

[Ссылка](https://example.com)

> Цитата

\`\`\`python
def hello():
    print("Hello, World!")
\`\`\`
```

## 🎯 Структура проекта

```
email_web_app/
├── src/
│   └── email_web_app/
│       ├── __init__.py          # Инициализация пакета
│       ├── main.py              # FastAPI приложение и endpoints
│       ├── config.py            # Настройки через pydantic-settings
│       ├── models.py            # Pydantic модели для валидации
│       └── email_sender.py      # Логика отправки писем
├── pyproject.toml               # Зависимости и метаданные проекта
├── .env.example                 # Пример конфигурации
├── .gitignore                   # Игнорируемые файлы
└── README.md                    # Документация
```

## ⚙️ Конфигурация

Все настройки задаются через файл `.env` или переменные окружения:

| Параметр | Описание | По умолчанию |
|----------|----------|--------------|
| `TEST_MODE` | Тестовый режим (симуляция) | `True` |
| `DEBUG` | Режим отладки | `False` |
| `HOST` | Хост сервера | `0.0.0.0` |
| `PORT` | Порт сервера | `8000` |
| `MAX_ATTACHMENT_SIZE_MB` | Макс. размер вложения | `25` |
| `MAX_ATTACHMENTS_COUNT` | Макс. количество вложений | `10` |
| `MAX_RECIPIENTS` | Макс. количество получателей | `100` |
| `LOG_LEVEL` | Уровень логирования | `INFO` |

## 🧪 Тестовый режим

При `TEST_MODE=True`:
- Письма **не отправляются** реально
- Симулируется задержка 2-5 секунд
- 85% писем помечаются как успешные, 15% как ошибочные
- Не требуются настоящие SMTP учетные данные

Идеально для разработки и тестирования!

## 📊 API Endpoints

### `GET /`
Корневой endpoint с информацией о сервисе

### `GET /health`
Health check - состояние сервиса и настроенные серверы

### `GET /servers`
Список всех доступных SMTP серверов

### `POST /send-email`
Отправка письма (асинхронно)

**Request Body:**
```json
{
  "recipients": ["email@example.com"],
  "subject": "string",
  "body": "string (Markdown)",
  "server": "Gmail" | "Yandex" | "Outlook" | "Mailru",
  "attachment_paths": ["/path/to/file.pdf"] // опционально
}
```

**Response:**
```json
{
  "task_id": "string",
  "message": "string",
  "recipients_count": 1,
  "recipients": [
    {
      "recipient": "email@example.com",
      "status": "waiting" | "sending" | "success" | "error",
      "message": "string"
    }
  ]
}
```

### `GET /status/{task_id}`
Проверка статуса отправки

## 🔍 Логирование

Логи сохраняются в:
- **Консоль** - с цветным форматированием
- **Файл** `email_web_app.log` - ротация по 10 MB, хранение 1 неделя

Пример лога:

```
2026-02-11 15:30:45 | INFO     | EmailSender:send_to_recipient - [a1b2c3d4] Starting send to user@example.com
2026-02-11 15:30:47 | INFO     | EmailSender:send_to_recipient - [a1b2c3d4] ✓ SMTP: Successfully sent to user@example.com
```

## 🛡 Безопасность

⚠️ **ВАЖНО:**

- **НЕ коммитьте** файл `.env` с реальными учетными данными в Git
- Используйте **App Passwords** для Gmail (не обычный пароль)
- Файл `.env` автоматически исключен через `.gitignore`
- Для production используйте переменные окружения, а не `.env` файл

## 🐛 Troubleshooting

### Ошибка: "SMTP credentials not configured"

**Решение:** Заполните учетные данные в `.env` файле для нужного сервера

### Ошибка: "Authentication failed" (Gmail)

**Решение:** Используйте App Password, не обычный пароль:
1. Включите 2FA
2. Создайте App Password: https://myaccount.google.com/apppasswords

### Письма не приходят

1. Проверьте `TEST_MODE=False` в `.env`
2. Проверьте папку "Спам" у получателя
3. Проверьте логи в `email_web_app.log`

### Ошибка с вложениями

1. Проверьте, что файл существует по указанному пути
2. Проверьте размер файла (по умолчанию макс. 25 MB)
3. Проверьте права доступа к файлу

## 📚 Дополнительная информация

### Почему Markdown → HTML?

Email-клиенты не поддерживают Markdown напрямую. Они поддерживают:
- Plain text (без форматирования)
- HTML (с форматированием)

Поэтому мы:
1. Конвертируем Markdown в HTML
2. Отправляем **ОБЕ** версии (multipart/alternative)
3. Email-клиент получателя выбирает лучшую версию

### Как работает асинхронная отправка?

1. Запрос сразу возвращает `task_id`
2. Задача добавляется в очередь
3. Worker процесс обрабатывает очередь
4. Для каждого получателя отправка идет параллельно
5. Статус можно проверить через `GET /status/{task_id}`

## 📄 Лицензия

MIT

## 👨‍💻 Автор

Nickolai Boronin

## 🤝 Поддержка

Если у вас возникли вопросы или проблемы:
1. Проверьте раздел **Troubleshooting**
2. Изучите логи в `email_web_app.log`
3. Проверьте документацию API по адресу `/docs`

---

**Приятного использования! 📧**
