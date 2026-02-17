from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "WhatsApp Bot"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    WHATSAPP_ACCESS_TOKEN: Optional[str] = None
    WHATSAPP_PHONE_ID: Optional[str] = None
    WHATSAPP_APP_SECRET: Optional[str] = None
    WHATSAPP_VERIFY_TOKEN: Optional[str] = None 
    # Database
    DATABASE_URL: str
    
    
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"


settings = Settings()


@lru_cache
def get_settings() -> Settings:
    """
    Retorna una instancia cacheada de Settings.
    El cache evita leer el archivo .env en cada llamada.
    """
    return Settings()
