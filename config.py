import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    DISCORD_BOT_TOKEN: str = os.getenv("DISCORD_BOT_TOKEN", "")

    SPOTIFY_CLIENT_ID: str = os.getenv("SPOTIFY_CLIENT_ID", "")
    SPOTIFY_CLIENT_SECRET: str = os.getenv("SPOTIFY_CLIENT_SECRET", "")

    BOT_PREFIX: str = os.getenv("BOT_PREFIX", "/")
    BOT_VERSION: str = os.getenv("BOT_VERSION", "1.1.0")
    BOT_STATUS: str = os.getenv("BOT_STATUS", "online")
    BOT_ACTIVITY: str = os.getenv("BOT_ACTIVITY", "CowMusic | /play")

    DATABASE_PATH: str = os.getenv("DATABASE_PATH", "data/database/cowmusic.db")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    DEFAULT_VOLUME: int = int(os.getenv("DEFAULT_VOLUME", "100"))
    MAX_VOLUME: int = int(os.getenv("MAX_VOLUME", "150"))
    FFMPEG_BINARY: str = os.getenv("FFMPEG_BINARY", "ffmpeg")

    MUSIC_GIFS: list = [
        "https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExcWVxcXlzZTNzemdjbjY4bml1eTI2dmYzOGE1dTlxYW03anNwazhnZiZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/tZGdbAQF1XkwGEQzrI/giphy.gif",
    ]

    ANNOUNCE_ROLE_NAME: str = os.getenv("ANNOUNCE_ROLE_NAME", "Admin")
    ANNOUNCE_COLOR: str = os.getenv("ANNOUNCE_COLOR", "#2b2d31")

    OWNER_IDS: list = []

    @classmethod
    def validate(cls) -> list:
        errors = []
        if not cls.DISCORD_BOT_TOKEN:
            errors.append("DISCORD_BOT_TOKEN is not set")
        if not cls.SPOTIFY_CLIENT_ID or not cls.SPOTIFY_CLIENT_SECRET:
            errors.append("Spotify credentials not set - Spotify features disabled")
        return errors
