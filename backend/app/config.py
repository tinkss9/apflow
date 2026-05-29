from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    APP_NAME: str = "APFlow"
    APP_VERSION: str = "0.1.0"
    ENV: str = "development"
    
    DATABASE_URL: str = "postgresql+asyncpg://apflow:apflow_dev@localhost:5432/apflow"
    REDIS_URL: str = "redis://localhost:6379/0"
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day
    
    # AI Providers
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"
    
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "us-east-1"
    
    # File Upload
    UPLOAD_DIR: str = "uploads"
    MAX_FILE_SIZE_MB: int = 50
    ALLOWED_EXTENSIONS: set = {"pdf", "png", "jpg", "jpeg", "tiff", "tif", "gif"}
    
    # Pricing (transparent!)
    PRICE_PER_INVOICE_CENTS: int = 50  # $0.50 per invoice
    PRICE_MONTHLY_PRO: int = 49900    # $499/month
    PRICE_MONTHLY_ENTERPRISE: int = 199900  # $1,999/month
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()
