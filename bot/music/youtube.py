import asyncio
import re
from typing import Optional
import yt_dlp
from bot.logger import logger
from bot.utils.helpers import format_duration


YTDLP_OPTIONS = {
    "format": "bestaudio*",
    "extract_flat": False,
    "quiet": True,
    "no_warnings": True,
    "skip_download": True,
    "default_search": "ytsearch",
    "source_address": "0.0.0.0",
    "cookiefile": None,
    "age_limit": 99,
}

YTDLP_PLAYLIST_OPTIONS = {
    **YTDLP_OPTIONS,
    "extract_flat": True,
    "playlistend": 200,
}


class YouTubeSource:
    def __init__(self):
        self._ydl = yt_dlp.YoutubeDL(YTDLP_OPTIONS)
        self._playlist_ydl = yt_dlp.YoutubeDL(YTDLP_PLAYLIST_OPTIONS)
        self._semaphore = asyncio.Semaphore(3)

    async def extract_info(self, url: str, download: bool = False) -> Optional[dict]:
        async with self._semaphore:
            try:
                loop = asyncio.get_event_loop()
                data = await loop.run_in_executor(
                    None, lambda: self._ydl.extract_info(url, download=download)
                )
                return data
            except yt_dlp.utils.DownloadError as e:
                logger.error(f"YouTube download error: {e}", url=url)
                if "age" in str(e).lower() or "restrict" in str(e).lower():
                    logger.warning("Age restricted video detected, trying with different options", url=url)
                    return await self._extract_age_restricted(url)
                return None
            except Exception as e:
                logger.error(f"YouTube extract error: {e}", url=url)
                return None

    async def _extract_age_restricted(self, url: str) -> Optional[dict]:
        try:
            age_options = {
                **YTDLP_OPTIONS,
                "age_limit": 99,
                "cookiefile": None,
            }
            ydl = yt_dlp.YoutubeDL(age_options)
            loop = asyncio.get_event_loop()
            data = await loop.run_in_executor(None, lambda: ydl.extract_info(url, download=False))
            return data
        except Exception as e:
            logger.error(f"Age-restricted extract failed: {e}", url=url)
            return None

    async def search(self, query: str, max_results: int = 5) -> list:
        async with self._semaphore:
            try:
                search_query = f"ytsearch{max_results}:{query}"
                loop = asyncio.get_event_loop()
                data = await loop.run_in_executor(
                    None, lambda: self._ydl.extract_info(search_query, download=False)
                )
                if not data or "entries" not in data:
                    return []
                results = []
                for entry in data["entries"]:
                    if not entry:
                        continue
                    track = self._format_track(entry, source="youtube")
                    if track:
                        results.append(track)
                return results
            except Exception as e:
                logger.error(f"YouTube search error: {e}", query=query)
                return []

    async def get_track(self, url: str) -> Optional[dict]:
        data = await self.extract_info(url)
        if not data:
            return None
        if "entries" in data:
            entry = data["entries"][0] if data["entries"] else None
            if not entry:
                return None
            return self._format_track(entry, source="youtube")
        return self._format_track(data, source="youtube")

    def _format_track(self, entry: dict, source: str = "youtube") -> Optional[dict]:
        try:
            url = entry.get("webpage_url") or entry.get("url") or ""
            if not url and entry.get("id"):
                url = f"https://youtube.com/watch?v={entry['id']}"
            title = entry.get("title", "Unknown Title")
            author = entry.get("uploader") or entry.get("channel") or entry.get("artist", "Unknown Artist")
            duration = entry.get("duration") or 0
            thumbnail = entry.get("thumbnail") or ""
            if not thumbnail and entry.get("thumbnails"):
                thumbnails = entry["thumbnails"]
                if thumbnails:
                    thumbnail = thumbnails[-1].get("url", "")

            return {
                "url": url,
                "title": title,
                "author": author,
                "duration": duration,
                "thumbnail": thumbnail,
                "source": source,
            }
        except Exception as e:
            logger.error(f"Error formatting YouTube track: {e}")
            return None

    async def get_playlist(self, url: str) -> Optional[dict]:
        try:
            playlist_id_match = re.search(r"[&?]list=([\w-]+)", url)
            playlist_id = playlist_id_match.group(1) if playlist_id_match else None
            if not playlist_id:
                return None

            async with self._semaphore:
                loop = asyncio.get_event_loop()
                data = await loop.run_in_executor(
                    None, lambda: self._playlist_ydl.extract_info(url, download=False)
                )

            if not data:
                return None

            playlist_title = data.get("title", "Unknown Playlist")
            entries = data.get("entries", [])
            if not entries:
                return None

            tracks = []
            for entry in entries:
                if not entry:
                    continue
                track_url = entry.get("webpage_url") or entry.get("url") or ""
                if not track_url and entry.get("id"):
                    track_url = f"https://youtube.com/watch?v={entry['id']}"
                if not track_url:
                    continue
                tracks.append({
                    "url": track_url,
                    "title": entry.get("title", "Unknown Title"),
                    "author": entry.get("uploader") or entry.get("channel", "Unknown Artist"),
                    "duration": entry.get("duration") or 0,
                    "thumbnail": entry.get("thumbnail") or "",
                    "source": "youtube",
                })

            return {
                "title": playlist_title,
                "tracks": tracks,
                "url": url,
                "source": "youtube_playlist",
            }
        except Exception as e:
            logger.error(f"YouTube playlist error: {e}", url=url)
            return None


youtube = YouTubeSource()
