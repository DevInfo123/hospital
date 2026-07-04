"""
Centralized, validated application settings for the MUST monolith.

This replaces the three separate, hand-rolled `os.environ.get(...)` Settings
classes that used to live in each microservice (muas/mhcs/macs). Using
pydantic's BaseSettings gives us:
  - required vs. optional fields enforced at startup (fail fast instead of
    a None DB_PASSWORD silently reaching the connection string)
  - type coercion (DEBUG_MODE is a real bool, not the string "True")
  - a single source of truth for every domain (identity/HR, hospital
    operations, workflow/audit) instead of three overlapping definitions
"""
from typing import Optional

from pydantic import BaseSettings, validator


class Settings(BaseSettings):
    PROJECT_NAME: str = "must-backend"
    DEBUG_MODE: bool = False

    # --- Database (single shared MySQL instance) ---
    DB_USER: str
    DB_PASSWORD: str = ""
    DB_SERVER: str
    DB_PORT: int = 3306
    DB_NAME: str

    # --- JWT ---
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 6

    # --- Redis (sessions, rate limiting, permission/authority cache) ---
    REDIS_HOST: str
    REDIS_PORT: int = 6379
    REDIS_USERNAME: Optional[str] = None
    REDIS_PASSWORD: Optional[str] = None

    # --- LDAP (identity/HR domain, formerly muas-only) ---
    LDAP_SERVER: Optional[str] = None
    LDAP_USER_DN: Optional[str] = None
    LDAP_USER_PASSWORD: Optional[str] = None
    LDAP_BASE_DN: Optional[str] = None

    # --- Mail (identity/HR domain, formerly muas-only) ---
    SITE_URL: Optional[str] = None
    MAIL_HOST: str = "live.smtp.mailtrap.io"
    MAIL_PORT: int = 587
    MAIL_USERNAME: str = "api"
    MAIL_PASSWORD: Optional[str] = None
    MAIL_FROM_ADDRESS: str = "must-service@kideras.com"

    # --- MinIO object storage (shared by identity/HR + hospital-ops domains) ---
    MINIO_HOST: Optional[str] = None
    MINIO_ACCESS_KEY: Optional[str] = None
    MINIO_SECRET_KEY: Optional[str] = None

    # --- Backups ---
    ALLOW_BACKUP: bool = False
    BACKUP_DIR: str = "/home/backup"
    BACKUP_SCHEDULE: int = 24
    OLD_DB_MONTHS: int = 6
    REMOTE_BACKUP_USER: Optional[str] = None
    REMOTE_BACKUP_PATH: Optional[str] = None
    REMOTE_BACKUP_HOST: Optional[str] = None
    REMOTE_BACKUP_PORT: Optional[int] = None

    @validator("REMOTE_BACKUP_PORT", pre=True)
    def _blank_optional_int_to_none(cls, v):
        # docker/.env files commonly leave optional vars present-but-blank
        # rather than absent; pydantic v1 treats "" as invalid for int fields.
        return None if v == "" else v

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_SERVER}:{self.DB_PORT}/{self.DB_NAME}"
        )

    @property
    def MAIL_SETTINGS(self) -> dict:
        return {
            "MAIL_HOST": self.MAIL_HOST,
            "MAIL_PORT": self.MAIL_PORT,
            "MAIL_USERNAME": self.MAIL_USERNAME,
            "MAIL_PASSWORD": self.MAIL_PASSWORD,
            "MAIL_FROM_ADDRESS": self.MAIL_FROM_ADDRESS,
        }

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
