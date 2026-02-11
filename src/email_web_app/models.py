"""
Pydantic модели для валидации данных
"""

from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class EmailRequest(BaseModel):
    """Запрос на отправку письма (для JSON body)"""
    
    recipients: List[EmailStr] = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Список email-адресов получателей (от 1 до 100)"
    )
    
    subject: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Тема письма"
    )
    
    body: str = Field(
        ...,
        min_length=1,
        description="Текст письма в формате Markdown или plain text"
    )
    
    server: str = Field(
        ...,
        description="SMTP сервер для отправки (Gmail, Yandex, Outlook, Mailru)"
    )
    
    @field_validator('recipients')
    @classmethod
    def validate_recipients(cls, v):
        """Проверка списка получателей"""
        if not v:
            raise ValueError("Список получателей не может быть пустым")
        # Убираем дубликаты
        unique_recipients = list(set(v))
        if len(unique_recipients) != len(v):
            return unique_recipients
        return v
    
    @field_validator('subject')
    @classmethod
    def validate_subject(cls, v):
        """Проверка темы письма"""
        v = v.strip()
        if not v:
            raise ValueError("Тема письма не может быть пустой")
        return v
    
    @field_validator('body')
    @classmethod
    def validate_body(cls, v):
        """Проверка тела письма"""
        v = v.strip()
        if not v:
            raise ValueError("Текст письма не может быть пустым")
        return v
    
    @field_validator('server')
    @classmethod
    def validate_server(cls, v):
        """Проверка названия сервера"""
        allowed_servers = ["Gmail", "Yandex", "Outlook", "Mailru"]
        if v not in allowed_servers:
            raise ValueError(
                f"Неизвестный сервер: {v}. "
                f"Доступные: {', '.join(allowed_servers)}"
            )
        return v
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "recipients": ["user@example.com"],
                    "subject": "Тестовое письмо",
                    "body": "# Привет!\n\nЭто **тестовое** письмо с Markdown форматированием.",
                    "server": "Gmail",
                    "attachment_paths": None
                }
            ]
        }
    }


class RecipientStatus(BaseModel):
    """Статус отправки для одного получателя"""
    
    recipient: EmailStr
    status: str  # waiting, sending, success, error
    message: Optional[str] = None


class EmailResponse(BaseModel):
    """Ответ на запрос отправки письма"""
    
    task_id: str = Field(..., description="Идентификатор задачи отправки")
    message: str = Field(..., description="Сообщение о статусе")
    recipients_count: int = Field(..., description="Количество получателей")
    recipients: List[RecipientStatus] = Field(..., description="Статус для каждого получателя")


class StatusResponse(BaseModel):
    """Ответ с информацией о статусе отправки"""
    
    task_id: str
    recipients: List[RecipientStatus]


class HealthResponse(BaseModel):
    """Ответ health-check"""
    
    status: str
    app_name: str
    version: str
    test_mode: bool
    configured_servers: List[str]
