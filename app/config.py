import os


DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://library:library@127.0.0.1:5432/library")
SESSION_SECONDS = 60 * 60 * 24
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true").lower() == "true"
CORS_ORIGINS = [item.strip() for item in os.getenv("CORS_ORIGINS", "").split(",") if item.strip()]
