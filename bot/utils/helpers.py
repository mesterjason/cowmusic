import re
import random
import time
from typing import Optional
from config import Config


URL_PATTERN = re.compile(
    r"https?://(?:www\.)?" 
    r"(?:youtube\.com|youtu\.be|music\.youtube\.com|open\.spotify\.com|spotify\.link)"
    r"(?:/\S*)?",
    re.IGNORECASE,
)

YOUTUBE_URL_PATTERN = re.compile(
    r"(?:https?://)?(?:www\.)?(?:youtube\.com|youtu\.be|music\.youtube\.com)/(?:watch\?v=|embed/|v/|shorts/|playlist\?list=)?([\w-]{11,})?(?:&list=([\w-]+))?",
    re.IGNORECASE,
)

SPOTIFY_URL_PATTERN = re.compile(
    r"(?:https?://)?(?:open\.spotify\.com|spotify\.link)(?:/intl-\w+)?/(track|playlist|album|artist)/([\w]+)",
    re.IGNORECASE,
)

YT_PLAYLIST_PATTERN = re.compile(r"[&?]list=([\w-]+)", re.IGNORECASE)


def format_duration(seconds: int) -> str:
    if not seconds or seconds <= 0:
        return "0:00"
    hours, remainder = divmod(int(seconds), 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def parse_duration(duration_str: str) -> int:
    if not duration_str:
        return 0
    try:
        parts = list(map(int, duration_str.split(":")))
        if len(parts) == 3:
            return parts[0] * 3600 + parts[1] * 60 + parts[2]
        elif len(parts) == 2:
            return parts[0] * 60 + parts[1]
        elif len(parts) == 1:
            return parts[0]
    except (ValueError, IndexError):
        pass
    return 0


def create_progress_bar(current: int, total: int, length: int = 16) -> str:
    if total <= 0:
        return "`[ " + "▱" * length + " ]`"
    progress = min(current / total, 1.0)
    filled = int(progress * length)
    bar = "▰" * filled + "▱" * (length - filled)
    pct = int(progress * 100)
    return f"`{bar}` **{pct}%**"


def is_url(text: str) -> bool:
    return bool(URL_PATTERN.match(text.strip()))


def is_youtube_url(text: str) -> bool:
    return bool(YOUTUBE_URL_PATTERN.match(text.strip()))


def is_youtube_playlist(text: str) -> bool:
    return bool(YT_PLAYLIST_PATTERN.search(text))


def is_spotify_url(text: str) -> bool:
    return bool(SPOTIFY_URL_PATTERN.match(text.strip()))


def extract_spotify_id(url: str):
    match = SPOTIFY_URL_PATTERN.match(url.strip())
    if match:
        return match.group(1), match.group(2)
    return None, None


def extract_youtube_id(url: str):
    match = YOUTUBE_URL_PATTERN.match(url.strip())
    if match:
        return match.group(1) if match.group(1) else None
    return None


def get_random_gif() -> str:
    return random.choice(Config.MUSIC_GIFS)


def sanitize_input(text: str, max_length: int = 2000) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"<[^>]+>", "", cleaned)
    cleaned = re.sub(r"@everyone|@here", "", cleaned, flags=re.IGNORECASE)
    return cleaned[:max_length]


def chunks(lst, n):
    for i in range(0, len(lst), n):
        yield lst[i : i + n]


class CooldownManager:
    def __init__(self):
        self._cooldowns = {}

    def is_on_cooldown(self, key: str, cooldown_seconds: float = 3.0) -> bool:
        now = time.time()
        if key in self._cooldowns:
            if now - self._cooldowns[key] < cooldown_seconds:
                return True
        return False

    def add_cooldown(self, key: str):
        self._cooldowns[key] = time.time()

    def clear_cooldown(self, key: str):
        self._cooldowns.pop(key, None)

    def clear_old(self, max_age: float = 300.0):
        now = time.time()
        expired = [k for k, v in self._cooldowns.items() if now - v > max_age]
        for k in expired:
            self._cooldowns.pop(k, None)


cooldown_manager = CooldownManager()
