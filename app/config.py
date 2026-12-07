import os


class Settings:
  ADMIN_DATABASE_URL: str = os.getenv(
      "ADMIN_DATABASE_URL",
      "postgresql+asyncpg://postgres:postgres@db:5432/week7_db",
  )
  APP_DATABASE_URL: str = os.getenv(
      "APP_DATABASE_URL",
      "postgresql+asyncpg://app_user:app_pass123@db:5432/week7_db",
  )
  REDIS_URL: str = os.getenv("REDIS_URL", "redis://redis:6379/0")
  QDRANT_URL: str = os.getenv("QDRANT_URL", "http://qdrant:6333")
  SECRET_KEY: str = os.getenv("SECRET_KEY", "week7-production-jwt-secret-key-2026")
  ALGORITHM: str = os.getenv("ALGORITHM", "HS256")


settings = Settings()