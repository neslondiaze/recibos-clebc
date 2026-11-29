"""
Configuración de la aplicación usando Pydantic Settings.
"""
from typing import List, Union
from pydantic_settings import BaseSettings
from pydantic import field_validator


class Settings(BaseSettings):
    # Aplicación
    APP_NAME: str = "Sistema de Recibos de Pago - CLEBC"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Seguridad
    SECRET_KEY: str = "dev-secret-key-change-in-production-min-32-chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Base de datos
    DATABASE_URL: str = "sqlite:////home/nedp/Desarrollo/recibos-clebc/data/recibos.db"

    # CORS - acepta string (comma-separated) o list
    CORS_ORIGINS: Union[str, List[str]] = ["http://localhost", "http://localhost:5173", "http://frontend"]

    # Archivos
    UPLOAD_DIR: str = "storage/uploads"
    RECIBOS_DIR: str = "storage/recibos"
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB

    # Paginación
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100

    # 2FA TOTP
    TOTP_ISSUER: str = "CLEBC-Recibos"

    # Frontend
    VITE_API_URL: str = "http://localhost:8000"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        if isinstance(v, list):
            return v
        return ["http://localhost", "http://localhost:5173", "http://frontend"]

    @property
    def cors_origins_list(self) -> List[str]:
        """Retorna CORS_ORIGINS siempre como lista."""
        if isinstance(self.CORS_ORIGINS, str):
            return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
        return self.CORS_ORIGINS

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()