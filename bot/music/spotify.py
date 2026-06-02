import re
import asyncio
from typing import Optional

from bot.logger import logger
from bot.errors import SpotifyError
from config import Config


class SpotifySource:
    def __init__(self):
        self._spotify = None
        self._available = False
        self._semaphore = asyncio.Semaphore(2)

    def initialize(self):
        if Config.SPOTIFY_CLIENT_ID and Config.SPOTIFY_CLIENT_SECRET:
            try:
                import spotipy
                from spotipy.oauth2 import SpotifyClientCredentials
                auth = SpotifyClientCredentials(
                    client_id=Config.SPOTIFY_CLIENT_ID,
                    client_secret=Config.SPOTIFY_CLIENT_SECRET,
                )
                self._spotify = spotipy.Spotify(auth_manager=auth)
                self._available = True
                logger.info("Spotify integration initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Spotify: {e}")
                self._available = False
        else:
            logger.warning("Spotify credentials not configured - Spotify features disabled")
            self._available = False

    @property
    def available(self) -> bool:
        return self._available

    async def get_track(self, url: str) -> Optional[dict]:
        if not self._available:
            return None
        async with self._semaphore:
            try:
                track_id = self._extract_id(url, "track")
                if not track_id:
                    return None
                loop = asyncio.get_event_loop()
                track = await loop.run_in_executor(
                    None, lambda: self._spotify.track(track_id)
                )
                if not track:
                    return None
                return {
                    "title": track.get("name", "Unknown"),
                    "author": ", ".join(a["name"] for a in track.get("artists", [])),
                    "duration": int(track.get("duration_ms", 0) / 1000),
                    "thumbnail": track.get("album", {}).get("images", [{}])[0].get("url", "")
                    if track.get("album", {}).get("images") else "",
                    "url": url,
                    "source": "spotify",
                }
            except Exception as e:
                logger.error(f"Spotify track error: {e}", url=url)
                return None

    async def get_playlist(self, url: str) -> Optional[dict]:
        if not self._available:
            return None
        async with self._semaphore:
            try:
                playlist_id = self._extract_id(url, "playlist")
                if not playlist_id:
                    return None
                loop = asyncio.get_event_loop()
                results = await loop.run_in_executor(
                    None, lambda: self._spotify.playlist_items(
                        playlist_id,
                        fields="items.track.name,items.track.artists,items.track.duration_ms,items.track.album.images,items.track.id,total",
                        limit=100,
                    )
                )
                if not results or "items" not in results:
                    return None
                tracks = []
                for item in results.get("items", []):
                    track = item.get("track")
                    if not track:
                        continue
                    tracks.append({
                        "title": track.get("name", "Unknown"),
                        "author": ", ".join(a["name"] for a in track.get("artists", [])),
                        "duration": int(track.get("duration_ms", 0) / 1000),
                        "thumbnail": track.get("album", {}).get("images", [{}])[0].get("url", "")
                        if track.get("album", {}).get("images") else "",
                        "url": f"https://open.spotify.com/track/{track.get('id', '')}",
                        "source": "spotify",
                    })
                loop = asyncio.get_event_loop()
                playlist_info = await loop.run_in_executor(
                    None, lambda: self._spotify.playlist(playlist_id, fields="name")
                )
                playlist_name = playlist_info.get("name", "Unknown Playlist") if playlist_info else "Unknown Playlist"
                return {
                    "title": playlist_name,
                    "tracks": tracks,
                    "url": url,
                    "source": "spotify_playlist",
                }
            except Exception as e:
                logger.error(f"Spotify playlist error: {e}", url=url)
                return None

    def _extract_id(self, url: str, expected_type: str) -> Optional[str]:
        pattern = rf"(?:https?://)?(?:open\.spotify\.com|spotify\.link)(?:/intl-\w+)?/{expected_type}/([\w]+)"
        match = re.match(pattern, url.strip(), re.IGNORECASE)
        if match:
            return match.group(1)
        return None


spotify = SpotifySource()
