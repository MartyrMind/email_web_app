"""
Главный модуль FastAPI приложения для отправки email
"""

import asyncio
import sys
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Dict, List

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse
from loguru import logger
from pydantic import EmailStr, TypeAdapter

try:
    from . import __version__
    from .config import settings
    from .email_sender import EmailSender, EmailTask
    from .models import EmailRequest, EmailResponse, HealthResponse, RecipientStatus, StatusResponse
except ImportError:
    # Для случаев, когда модуль запускается напрямую
    from email_web_app import __version__
    from email_web_app.config import settings
    from email_web_app.email_sender import EmailSender, EmailTask
    from email_web_app.models import EmailRequest, EmailResponse, HealthResponse, RecipientStatus, StatusResponse


# ============================================================================
# Глобальные переменные
# ============================================================================

# Хранилище статусов отправки для каждого получателя
email_statuses: Dict[str, Dict[str, str]] = {}

# Экземпляр email sender
email_sender: EmailSender = None


# ============================================================================
# Настройка логирования
# ============================================================================

def setup_logging():
    """Настройка логирования с помощью loguru"""
    # Удаляем стандартный обработчик
    logger.remove()
    
    # Добавляем консольный вывод
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
        level=settings.log_level
    )
    
    # Добавляем файловое логирование
    logger.add(
        settings.log_file,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function} - {message}",
        level=settings.log_level,
        rotation="10 MB",
        retention="1 week",
        encoding="utf-8"
    )
    
    logger.info(f"Logging initialized: level={settings.log_level}, file={settings.log_file}")


# ============================================================================
# Lifespan для управления жизненным циклом приложения
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Управление жизненным циклом приложения"""
    # Startup
    logger.info("=" * 80)
    logger.info(f"Starting {settings.app_name} v{__version__}")
    logger.info("=" * 80)
    
    # Настраиваем логирование
    setup_logging()
    
    # Создаем директорию для загрузок
    upload_path = Path(settings.upload_dir)
    upload_path.mkdir(parents=True, exist_ok=True)
    logger.info(f"Upload directory: {upload_path.absolute()}")
    
    # Инициализируем email sender
    global email_sender
    email_sender = EmailSender(settings=settings, status_callback=update_email_status)
    
    # Запускаем worker для обработки очереди
    worker_task = asyncio.create_task(email_sender.worker())
    logger.info("Email worker started")
    
    # Выводим информацию о конфигурации
    mode = "TEST MODE (simulation)" if settings.test_mode else "PRODUCTION MODE (real SMTP)"
    logger.info(f"Mode: {mode}")
    
    configured_servers = settings.get_configured_servers()
    if configured_servers:
        logger.info(f"Configured servers: {', '.join(configured_servers)}")
    else:
        logger.warning("No SMTP servers configured! Please set credentials in .env file")
    
    logger.info(f"Max attachment size: {settings.max_attachment_size_mb} MB")
    logger.info(f"Max recipients per email: {settings.max_recipients}")
    logger.info("Application started successfully")
    logger.info("=" * 80)
    
    yield
    
    # Shutdown
    logger.info("Shutting down application...")
    worker_task.cancel()
    try:
        await worker_task
    except asyncio.CancelledError:
        pass
    logger.info("Application stopped")


# ============================================================================
# Создание FastAPI приложения
# ============================================================================

app = FastAPI(
    title=settings.app_name,
    description="""
    Учебный веб-сервер для отправки электронных писем
    
    ## Возможности
    
    * 📧 Отправка писем одному или нескольким получателям
    * 📎 Поддержка вложений любого типа
    * 🎨 Markdown форматирование (автоматически конвертируется в HTML)
    * ⚡ Асинхронная отправка (не блокирует запрос)
    * ✅ Валидация email-адресов и данных
    * 📊 Отслеживание статуса для каждого получателя
    * 🔒 Поддержка Gmail, Yandex, Outlook, Mail.ru
    
    ## Режимы работы
    
    * **TEST MODE** - симуляция отправки для разработки
    * **PRODUCTION MODE** - реальная отправка через SMTP
    
    ## Настройка
    
    Заполните файл `.env` с учетными данными SMTP серверов.
    """,
    version=__version__,
    lifespan=lifespan,
    debug=settings.debug
)


# ============================================================================
# Вспомогательные функции
# ============================================================================

def update_email_status(notification_id: str, status: str):
    """
    Колбэк для обновления статуса отправки письма
    
    Args:
        notification_id: ID в формате "task_id_recipient"
        status: Новый статус (waiting, sending, success, error)
    """
    parts = notification_id.split("_", 1)
    if len(parts) != 2:
        logger.warning(f"Invalid notification_id format: {notification_id}")
        return
    
    task_id = parts[0]
    recipient_safe = parts[1]
    
    if task_id not in email_statuses:
        email_statuses[task_id] = {}
    
    email_statuses[task_id][recipient_safe] = status
    logger.debug(f"Status updated: {notification_id} -> {status}")


def get_task_statuses(task_id: str, recipients: list[str]) -> list[RecipientStatus]:
    """
    Получить статусы для всех получателей задачи
    
    Args:
        task_id: ID задачи
        recipients: Список email-адресов получателей
        
    Returns:
        Список RecipientStatus с информацией о статусе для каждого получателя
    """
    statuses = []
    task_status_dict = email_statuses.get(task_id, {})
    
    for recipient in recipients:
        safe_recipient = recipient.replace("@", "_at_").replace(".", "_")
        current_status = task_status_dict.get(safe_recipient, "waiting")
        
        message = None
        if current_status == "error":
            message = "Failed to send email"
        elif current_status == "success":
            message = "Email sent successfully"
        
        statuses.append(
            RecipientStatus(
                recipient=recipient,
                status=current_status,
                message=message
            )
        )
    
    return statuses


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/", tags=["General"])
async def root():
    """Корневой endpoint с информацией о сервисе"""
    return {
        "service": settings.app_name,
        "version": __version__,
        "status": "running",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", response_model=HealthResponse, tags=["General"])
async def health_check():
    """
    Health check endpoint
    
    Возвращает информацию о состоянии сервиса и настроенных SMTP серверах
    """
    return HealthResponse(
        status="healthy",
        app_name=settings.app_name,
        version=__version__,
        test_mode=settings.test_mode,
        configured_servers=settings.get_configured_servers()
    )


@app.post(
    "/send-email",
    response_model=EmailResponse,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Email"],
    summary="Отправить email (JSON, без файлов)",
    description="""
    Отправляет email одному или нескольким получателям БЕЗ вложений.
    
    Используйте этот endpoint для простой отправки писем.
    Для писем с вложениями используйте /send-email-with-files
    
    Письмо отправляется асинхронно, запрос возвращается сразу с task_id.
    """
)
async def send_email(request: EmailRequest):
    """
    Отправить email без вложений (чистый JSON)
    
    - **recipients**: Список email-адресов получателей (1-100)
    - **subject**: Тема письма
    - **body**: Текст письма (поддерживает Markdown)
    - **server**: SMTP сервер (Gmail, Yandex, Outlook, Mailru)
    """
    
    # Проверяем, что сервер настроен (если не тестовый режим)
    if not settings.test_mode:
        smtp_config = settings.get_smtp_config(request.server)
        if not smtp_config or not smtp_config.is_configured:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"SMTP server '{request.server}' is not configured. "
                       f"Please add credentials to .env file. "
                       f"Configured servers: {', '.join(settings.get_configured_servers()) or 'none'}"
            )
    
    # Проверяем количество получателей
    if len(request.recipients) > settings.max_recipients:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Too many recipients. Maximum allowed: {settings.max_recipients}, "
                   f"got: {len(request.recipients)}"
        )
    
    # Генерируем уникальный ID задачи
    task_id = str(uuid.uuid4())[:8]
    
    # Создаем задачу БЕЗ вложений
    task = EmailTask(
        task_id=task_id,
        recipients=request.recipients,
        subject=request.subject,
        body=request.body,
        attachments=[],
        server=request.server
    )
    
    # Инициализируем статусы для всех получателей
    email_statuses[task_id] = {}
    for recipient in request.recipients:
        safe_recipient = recipient.replace("@", "_at_").replace(".", "_")
        email_statuses[task_id][safe_recipient] = "waiting"
    
    # Добавляем в очередь
    email_sender.add_to_queue(task)
    
    logger.info(
        f"Email task {task_id} created: {len(request.recipients)} recipient(s), "
        f"server: {request.server}"
    )
    
    # Возвращаем ответ
    return EmailResponse(
        task_id=task_id,
        message=f"Email task created and queued for sending via {request.server}",
        recipients_count=len(request.recipients),
        recipients=get_task_statuses(task_id, request.recipients)
    )


@app.post(
    "/send-email-with-files",
    response_model=EmailResponse,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Email"],
    summary="Отправить email с вложениями",
    description="""
    Отправляет email с прикреплёнными файлами.
    
    Используйте multipart/form-data для загрузки файлов.
    """
)
async def send_email_with_files(
    recipients: str = Form(..., description="JSON массив email-адресов: [\"email1@example.com\"]"),
    subject: str = Form(..., description="Тема письма"),
    body: str = Form(..., description="Текст письма (Markdown)"),
    server: str = Form(..., description="SMTP сервер (Gmail, Yandex, Outlook, Mailru)"),
    files: List[UploadFile] = File(..., description="Файлы для отправки")
):
    """
    Отправить email с вложениями
    
    - **recipients**: JSON массив email-адресов, например: ["user@example.com", "user2@example.com"]
    - **subject**: Тема письма
    - **body**: Текст письма (поддерживает Markdown)
    - **server**: SMTP сервер (Gmail, Yandex, Outlook, Mailru)
    - **files**: Файлы для прикрепления (multipart/form-data)
    """
    
    # Парсим recipients из JSON строки
    try:
        recipients_list = TypeAdapter(List[EmailStr]).validate_json(recipients)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid recipients format. Expected JSON array of emails: {str(e)}"
        )
    
    # Проверяем, что сервер настроен (если не тестовый режим)
    if not settings.test_mode:
        smtp_config = settings.get_smtp_config(server)
        if not smtp_config or not smtp_config.is_configured:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"SMTP server '{server}' is not configured. "
                       f"Please add credentials to .env file. "
                       f"Configured servers: {', '.join(settings.get_configured_servers()) or 'none'}"
            )
    
    # Валидация сервера
    available_servers = settings.get_available_servers()
    if server not in available_servers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown server: {server}. Available: {', '.join(available_servers)}"
        )
    
    # Проверяем количество получателей
    if len(recipients_list) > settings.max_recipients:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Too many recipients. Maximum allowed: {settings.max_recipients}, "
                   f"got: {len(recipients_list)}"
        )
    
    # Валидация темы и тела
    if not subject.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Subject cannot be empty"
        )
    
    if not body.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Body cannot be empty"
        )
    
    # Проверяем количество файлов
    if len(files) > settings.max_attachments_count:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Too many attachments. Maximum allowed: {settings.max_attachments_count}, "
                   f"got: {len(files)}"
        )
    
    # Создаём директорию для загрузок
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    # Генерируем уникальный префикс для этой задачи
    task_prefix = str(uuid.uuid4())[:8]
    
    # Сохраняем файлы
    attachment_paths = []
    for file in files:
        if file.filename:
            # Проверяем размер файла
            file_content = await file.read()
            file_size_mb = len(file_content) / (1024 * 1024)
            
            if file_size_mb > settings.max_attachment_size_mb:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"File '{file.filename}' is too large: {file_size_mb:.2f} MB. "
                           f"Maximum allowed: {settings.max_attachment_size_mb} MB"
                )
            
            # Сохраняем файл
            file_path = upload_dir / f"{task_prefix}_{file.filename}"
            with open(file_path, "wb") as f:
                f.write(file_content)
            
            attachment_paths.append(str(file_path.absolute()))
            logger.info(f"Uploaded file: {file.filename} ({file_size_mb:.2f} MB) -> {file_path}")
    
    # Генерируем уникальный ID задачи
    task_id = str(uuid.uuid4())[:8]
    
    # Создаем задачу С вложениями
    task = EmailTask(
        task_id=task_id,
        recipients=recipients_list,
        subject=subject.strip(),
        body=body.strip(),
        attachments=attachment_paths,
        server=server
    )
    
    # Инициализируем статусы для всех получателей
    email_statuses[task_id] = {}
    for recipient in recipients_list:
        safe_recipient = recipient.replace("@", "_at_").replace(".", "_")
        email_statuses[task_id][safe_recipient] = "waiting"
    
    # Добавляем в очередь
    email_sender.add_to_queue(task)
    
    logger.info(
        f"Email task {task_id} created: {len(recipients_list)} recipient(s), "
        f"server: {server}, attachments: {len(attachment_paths)}"
    )
    
    # Возвращаем ответ
    return EmailResponse(
        task_id=task_id,
        message=f"Email task created and queued for sending via {server}",
        recipients_count=len(recipients_list),
        recipients=get_task_statuses(task_id, recipients_list)
    )


@app.get(
    "/status/{task_id}",
    response_model=StatusResponse,
    tags=["Email"],
    summary="Проверить статус отправки",
    description="Возвращает текущий статус отправки для всех получателей указанной задачи"
)
async def get_email_status(task_id: str):
    """
    Получить статус отправки email
    
    - **task_id**: Идентификатор задачи, полученный при отправке
    
    Возвращает статус для каждого получателя:
    - `waiting` - ожидает отправки
    - `sending` - отправляется
    - `success` - отправлено успешно
    - `error` - ошибка отправки
    """
    if task_id not in email_statuses:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with ID '{task_id}' not found"
        )
    
    # Восстанавливаем список получателей из статусов
    task_status_dict = email_statuses[task_id]
    recipients = []
    for safe_recipient in task_status_dict.keys():
        # Преобразуем обратно из безопасного формата
        recipient = safe_recipient.replace("_at_", "@").replace("_", ".")
        recipients.append(recipient)
    
    return StatusResponse(
        task_id=task_id,
        recipients=get_task_statuses(task_id, recipients)
    )


@app.get(
    "/servers",
    tags=["Configuration"],
    summary="Список доступных SMTP серверов",
    description="Возвращает информацию о доступных и настроенных SMTP серверах"
)
async def list_servers():
    """
    Получить список SMTP серверов
    
    Возвращает информацию о всех поддерживаемых серверах
    и какие из них настроены (имеют учетные данные)
    """
    all_servers = settings.get_available_servers()
    configured_servers = settings.get_configured_servers()
    
    servers_info = []
    for server_name in all_servers:
        smtp_config = settings.get_smtp_config(server_name)
        servers_info.append({
            "name": server_name,
            "configured": server_name in configured_servers,
            "host": smtp_config.host if smtp_config else None,
            "port": smtp_config.port if smtp_config else None,
            "email": smtp_config.email if smtp_config and smtp_config.is_configured else None
        })
    
    return {
        "total_servers": len(all_servers),
        "configured_count": len(configured_servers),
        "test_mode": settings.test_mode,
        "servers": servers_info
    }


# ============================================================================
# Error Handlers
# ============================================================================

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Обработчик HTTP ошибок"""
    logger.warning(f"HTTP {exc.status_code}: {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Обработчик общих ошибок"""
    logger.exception(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "detail": str(exc) if settings.debug else "An unexpected error occurred"
        }
    )


# ============================================================================
# Точка входа для запуска
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "email_web_app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
