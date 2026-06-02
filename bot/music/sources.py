import asyncio
from typing import Optional
from bot.logger import logger
from bot.music.youtube import youtube
from bot.music.spotify import spotify
from bot.utils.helpers import is_youtube_url, is_youtube_playlist, is_spotify_url


class TrackResolver:
    async def resolve(self, query: str) -> Optional[dict]:
        try:
            if is_spotify_url(query):
                return await self._resolve_spotify(query)
            elif is_youtube_url(query):
                if is_youtube_playlist(query):
                    playlist = await youtube.get_playlist(query)
                    if playlist:
                        return playlist
                return await youtube.get_track(query)
            else:
                results = await youtube.search(query, max_results=1)
                if results:
                    return results[0]
                return None
        except Exception as e:
            logger.error(f"Track resolution error: {e}", query=query)
            return None

    async def resolve_playlist(self, query: str) -> Optional[dict]:
        try:
            if is_spotify_url(query):
                spotify_playlist = await spotify.get_playlist(query)
                if spotify_playlist:
                    return await self._convert_spotify_playlist(spotify_playlist)
                return None
            elif is_youtube_url(query):
                return await youtube.get_playlist(query)
            else:
                return None
        except Exception as e:
            logger.error(f"Playlist resolution error: {e}", query=query)
            return None

    async def search(self, query: str, max_results: int = 5) -> list:
        try:
            return await youtube.search(query, max_results=max_results)
        except Exception as e:
            logger.error(f"Search error: {e}", query=query)
            return []

    async def _resolve_spotify(self, query: str) -> Optional[dict]:
        if not spotify.available:
            return None
        track_type = None
        import re
        spotify_pattern = re.compile(
            r"(?:https?://)?(?:open\.spotify\.com|spotify\.link)(?:/intl-\w+)?/(track|playlist|album|artist)/([\w]+)",
            re.IGNORECASE,
        )
        match = spotify_pattern.match(query.strip())
        if match:
            track_type = match.group(1)
        if track_type == "playlist":
            playlist = await spotify.get_playlist(query)
            if playlist:
                return await self._convert_spotify_playlist(playlist)
            return None
        elif track_type == "track":
            track_info = await spotify.get_track(query)
            if track_info:
                return await self._convert_spotify_track(track_info)
            return None
        else:
            track_info = await spotify.get_track(query)
            if track_info:
                return await self._convert_spotify_track(track_info)
            return None

    async def _convert_spotify_track(self, spotify_track: dict) -> Optional[dict]:
        search_query = f"{spotify_track['title']} {spotify_track['author']}"
        results = await youtube.search(search_query, max_results=1)
        if results:
            yt_track = results[0]
            yt_track["source"] = "spotify"
            yt_track["spotify_title"] = spotify_track["title"]
            yt_track["spotify_author"] = spotify_track["author"]
            if not yt_track.get("thumbnail") and spotify_track.get("thumbnail"):
                yt_track["thumbnail"] = spotify_track["thumbnail"]
            return yt_track
        return None

    async def _convert_spotify_playlist(self, spotify_playlist: dict) -> Optional[dict]:
        tracks = []
        for spotify_track in spotify_playlist.get("tracks", []):
            converted = await self._convert_spotify_track(spotify_track)
            if converted:
                tracks.append(converted)
            await asyncio.sleep(0.5)
        return {
            "title": spotify_playlist.get("title", "Spotify Playlist"),
            "tracks": tracks,
            "url": spotify_playlist.get("url", ""),
            "source": "spotify_playlist",
        }


track_resolver = TrackResolver()
