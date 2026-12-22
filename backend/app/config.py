"""Settings from environment variables, with safe local defaults (SPEC 1.3, 1.4)."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings

DEV_APP_PASSWORD = "dev-password"
DEV_SESSION_SECRET = "dev-session-secret-change-me"


class Settings(BaseSettings):
    APP_ENV: str = "development"
    # Secrets get repr=False so an error or log line that prints Settings doesn't show them.
    DATABASE_URL: str = Field(
        default="postgresql+psycopg://woodshed:woodshed@localhost:5432/woodshed", repr=False
    )
    APP_PASSWORD: str = Field(default=DEV_APP_PASSWORD, repr=False)
    SESSION_SECRET: str = Field(default=DEV_SESSION_SECRET, repr=False)
    MEDIA_DIR: Path = Path(".media")
    LOG_LEVEL: str = "INFO"
    MAX_ATTACHMENT_BYTES: int = 100 * 1024 * 1024  # 100 MB
    MAX_TAKE_BYTES: int = 25 * 1024 * 1024  # 25 MB
    MB_USER_AGENT: str = "woodshed/1.0 (https://guitar.home.cedricschippers.dev)"
    # The music stack (optional; empty = the features stay hidden). SPEC 19.
    NAVIDROME_URL: str = ""
    NAVIDROME_USER: str = ""
    NAVIDROME_PASSWORD: str = Field(default="", repr=False)
    LIDARR_URL: str = ""
    LIDARR_API_KEY: str = Field(default="", repr=False)
    LIDARR_ROOT_FOLDER: str = ""  # "" = Lidarr's first root folder
    LIDARR_QUALITY_PROFILE_ID: int = 0  # 0 = Lidarr's first profile
    LIDARR_METADATA_PROFILE_ID: int = 0
    MUSIC_IMPORT: bool = True  # sync also adds songs from albums new in the library
    MUSIC_SYNC_MINUTES: int = 15  # how often items are linked to library tracks; 0 = never


def check_production(settings: Settings) -> None:
    """Refuse to start in production with development secrets (SPEC 1.4)."""
    if settings.APP_ENV != "production":
        return
    if settings.APP_PASSWORD == DEV_APP_PASSWORD:
        raise RuntimeError("APP_ENV=production but APP_PASSWORD has its development default")
    if settings.SESSION_SECRET == DEV_SESSION_SECRET or len(settings.SESSION_SECRET) < 32:
        raise RuntimeError("APP_ENV=production needs a SESSION_SECRET of at least 32 characters")
