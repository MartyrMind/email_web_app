"""
Конфигурация приложения

Все настройки подтягиваются из .env файла или переменных окружения
"""

from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class SMTPServerSettings(BaseSettings):
    """Настройки для одного SMTP сервера"""
    
    email: Optional[str] = Field(default=None, description="Email адрес отправителя")
    password: Optional[str] = Field(default=None, description="Пароль или App Password")
    host: str = Field(..., description="SMTP хост")
    port: int = Field(..., description="SMTP порт")
    use_tls: bool = Field(default=True, description="Использовать TLS")
    
    @property
    def is_configured(self) -> bool:
        """Проверка, настроен ли сервер"""
        return bool(self.email and self.password)


class Settings(BaseSettings):
    """Настройки приложения"""
    
    # =========================================================================
    # Основные настройки
    # =========================================================================
    app_name: str = Field(default="Email Web App", description="Название приложения")
    debug: bool = Field(default=False, description="Режим отладки")
    test_mode: bool = Field(default=True, description="Тестовый режим (симуляция отправки)")
    
    # =========================================================================
    # Настройки сервера
    # =========================================================================
    host: str = Field(default="0.0.0.0", description="Хост для запуска сервера")
    port: int = Field(default=8000, description="Порт для запуска сервера")
    
    # =========================================================================
    # Ограничения
    # =========================================================================
    max_attachment_size_mb: int = Field(
        default=25,
        description="Максимальный размер одного вложения в MB"
    )
    max_attachments_count: int = Field(
        default=10,
        description="Максимальное количество вложений"
    )
    max_recipients: int = Field(
        default=100,
        description="Максимальное количество получателей"
    )
    
    # =========================================================================
    # Пути
    # =========================================================================
    upload_dir: str = Field(
        default="uploads",
        description="Директория для временного хранения загруженных файлов"
    )
    
    # =========================================================================
    # Логирование
    # =========================================================================
    log_level: str = Field(default="INFO", description="Уровень логирования")
    log_file: str = Field(default="email_web_app.log", description="Файл для логов")
    
    # =========================================================================
    # Gmail SMTP настройки
    # =========================================================================
    gmail_email: Optional[str] = Field(default=None, description="Gmail email")
    gmail_password: Optional[str] = Field(default=None, description="Gmail App Password")
    gmail_host: str = Field(default="smtp.gmail.com", description="Gmail SMTP хост")
    gmail_port: int = Field(default=465, description="Gmail SMTP порт")
    gmail_use_tls: bool = Field(default=True, description="Gmail использовать TLS")
    
    # =========================================================================
    # Yandex SMTP настройки
    # =========================================================================
    yandex_email: Optional[str] = Field(default=None, description="Yandex email")
    yandex_password: Optional[str] = Field(default=None, description="Yandex пароль")
    yandex_host: str = Field(default="smtp.yandex.ru", description="Yandex SMTP хост")
    yandex_port: int = Field(default=465, description="Yandex SMTP порт")
    yandex_use_tls: bool = Field(default=True, description="Yandex использовать TLS")
    
    # =========================================================================
    # Outlook SMTP настройки
    # =========================================================================
    outlook_email: Optional[str] = Field(default=None, description="Outlook email")
    outlook_password: Optional[str] = Field(default=None, description="Outlook пароль")
    outlook_host: str = Field(default="smtp.office365.com", description="Outlook SMTP хост")
    outlook_port: int = Field(default=587, description="Outlook SMTP порт")
    outlook_use_tls: bool = Field(default=True, description="Outlook использовать TLS")
    
    # =========================================================================
    # Mail.ru SMTP настройки
    # =========================================================================
    mailru_email: Optional[str] = Field(default=None, description="Mail.ru email")
    mailru_password: Optional[str] = Field(default=None, description="Mail.ru пароль")
    mailru_host: str = Field(default="smtp.mail.ru", description="Mail.ru SMTP хост")
    mailru_port: int = Field(default=465, description="Mail.ru SMTP порт")
    mailru_use_tls: bool = Field(default=True, description="Mail.ru использовать TLS")
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="",
        case_sensitive=False,
        extra="ignore"
    )
    
    def get_smtp_config(self, server_name: str) -> Optional[SMTPServerSettings]:
        """
        Получить конфигурацию SMTP сервера по имени
        
        Args:
            server_name: Название сервера (Gmail, Yandex, Outlook, Mailru)
            
        Returns:
            SMTPServerSettings или None если сервер не найден
        """
        server_name_lower = server_name.lower()
        
        if server_name_lower == "gmail":
            return SMTPServerSettings(
                email=self.gmail_email,
                password=self.gmail_password,
                host=self.gmail_host,
                port=self.gmail_port,
                use_tls=self.gmail_use_tls
            )
        elif server_name_lower == "yandex":
            return SMTPServerSettings(
                email=self.yandex_email,
                password=self.yandex_password,
                host=self.yandex_host,
                port=self.yandex_port,
                use_tls=self.yandex_use_tls
            )
        elif server_name_lower == "outlook":
            return SMTPServerSettings(
                email=self.outlook_email,
                password=self.outlook_password,
                host=self.outlook_host,
                port=self.outlook_port,
                use_tls=self.outlook_use_tls
            )
        elif server_name_lower == "mailru":
            return SMTPServerSettings(
                email=self.mailru_email,
                password=self.mailru_password,
                host=self.mailru_host,
                port=self.mailru_port,
                use_tls=self.mailru_use_tls
            )
        return None
    
    def get_configured_servers(self) -> list[str]:
        """
        Получить список настроенных SMTP серверов
        
        Returns:
            Список названий серверов с заполненными учетными данными
        """
        servers = []
        for server_name in ["Gmail", "Yandex", "Outlook", "Mailru"]:
            config = self.get_smtp_config(server_name)
            if config and config.is_configured:
                servers.append(server_name)
        return servers
    
    def get_available_servers(self) -> list[str]:
        """
        Получить список доступных SMTP серверов (даже не настроенных)
        
        Returns:
            Список всех поддерживаемых серверов
        """
        return ["Gmail", "Yandex", "Outlook", "Mailru"]


# Глобальный экземпляр настроек
settings = Settings()
