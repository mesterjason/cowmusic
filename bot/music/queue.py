import random
from typing import Optional
from bot.logger import logger
from bot.database import db


class QueueManager:
    def __init__(self):
        self._queues = {}
        self._positions = {}
        self._histories = {}
        self._loop_modes = {}
        self._current_tracks = {}
        self._dirty = set()

    def _ensure_guild(self, guild_id: str):
        if guild_id not in self._queues:
            self._queues[guild_id] = []
        if guild_id not in self._positions:
            self._positions[guild_id] = 0
        if guild_id not in self._histories:
            self._histories[guild_id] = []
        if guild_id not in self._loop_modes:
            self._loop_modes[guild_id] = "none"

    def set_track(self, guild_id: str, track: Optional[dict]):
        self._current_tracks[guild_id] = track

    def get_current_track(self, guild_id: str) -> Optional[dict]:
        return self._current_tracks.get(guild_id)

    def add(self, guild_id: str, track: dict) -> int:
        self._ensure_guild(guild_id)
        self._queues[guild_id].append(track)
        self._mark_dirty(guild_id)
        position = len(self._queues[guild_id])
        logger.music("info", f"Track added to queue: {track.get('title')}", guild=guild_id, position=position)
        return position

    def add_multiple(self, guild_id: str, tracks: list) -> int:
        self._ensure_guild(guild_id)
        self._queues[guild_id].extend(tracks)
        self._mark_dirty(guild_id)
        count = len(tracks)
        logger.music("info", f"{count} tracks added to queue", guild=guild_id)
        return count

    def remove(self, guild_id: str, position: int) -> bool:
        self._ensure_guild(guild_id)
        if 0 <= position < len(self._queues[guild_id]):
            removed = self._queues[guild_id].pop(position)
            self._mark_dirty(guild_id)
            logger.music("info", f"Track removed from queue: {removed.get('title')}", guild=guild_id)
            return True
        return False

    def get_queue(self, guild_id: str) -> list:
        self._ensure_guild(guild_id)
        return self._queues[guild_id].copy()

    def next(self, guild_id: str) -> Optional[dict]:
        self._ensure_guild(guild_id)
        mode = self._loop_modes.get(guild_id, "none")

        if mode == "track":
            return self._current_tracks.get(guild_id)

        if mode == "queue":
            current = self._current_tracks.get(guild_id)
            if current:
                self._add_to_history(guild_id, current)
            self._queues[guild_id].append(current.copy() if current else None)
            self._mark_dirty(guild_id)

        pos = self._positions[guild_id]
        if pos >= len(self._queues[guild_id]):
            if mode == "queue" and self._queues[guild_id]:
                self._positions[guild_id] = 0
                return self._queues[guild_id][0]
            return None

        current = self._current_tracks.get(guild_id)
        if current:
            self._add_to_history(guild_id, current)

        track = self._queues[guild_id][pos]
        self._positions[guild_id] = pos + 1
        return track

    def previous(self, guild_id: str) -> Optional[dict]:
        self._ensure_guild(guild_id)
        if self._histories[guild_id]:
            track = self._histories[guild_id].pop()
            current = self._current_tracks.get(guild_id)
            if current:
                self._queues[guild_id].insert(self._positions[guild_id], current)
                self._mark_dirty(guild_id)
            return track
        return None

    def peek(self, guild_id: str, index: int = 0) -> Optional[dict]:
        self._ensure_guild(guild_id)
        pos = self._positions[guild_id] + index
        if 0 <= pos < len(self._queues[guild_id]):
            return self._queues[guild_id][pos]
        return None

    def clear(self, guild_id: str):
        self._ensure_guild(guild_id)
        self._queues[guild_id].clear()
        self._positions[guild_id] = 0
        self._histories[guild_id].clear()
        self._current_tracks[guild_id] = None
        self._mark_dirty(guild_id)

    def shuffle(self, guild_id: str):
        self._ensure_guild(guild_id)
        upcoming = self._queues[guild_id][self._positions[guild_id]:]
        random.shuffle(upcoming)
        self._queues[guild_id] = self._queues[guild_id][:self._positions[guild_id]] + upcoming
        self._mark_dirty(guild_id)
        logger.music("info", "Queue shuffled", guild=guild_id)

    def set_loop_mode(self, guild_id: str, mode: str):
        self._ensure_guild(guild_id)
        if mode in ("none", "track", "queue"):
            self._loop_modes[guild_id] = mode
            logger.music("info", f"Loop mode set to {mode}", guild=guild_id)

    def get_loop_mode(self, guild_id: str) -> str:
        return self._loop_modes.get(guild_id, "none")

    def is_empty(self, guild_id: str) -> bool:
        self._ensure_guild(guild_id)
        return len(self._queues[guild_id]) == 0

    def size(self, guild_id: str) -> int:
        self._ensure_guild(guild_id)
        return len(self._queues[guild_id])

    def remaining(self, guild_id: str) -> int:
        self._ensure_guild(guild_id)
        return max(0, len(self._queues[guild_id]) - self._positions[guild_id])

    def total_duration(self, guild_id: str) -> int:
        self._ensure_guild(guild_id)
        return sum(t.get("duration", 0) for t in self._queues[guild_id])

    def get_history(self, guild_id: str) -> list:
        return self._histories.get(guild_id, []).copy()

    def _add_to_history(self, guild_id: str, track: dict):
        self._ensure_guild(guild_id)
        self._histories[guild_id].append(track.copy() if track else track)
        if len(self._histories[guild_id]) > 50:
            self._histories[guild_id].pop(0)

    def _mark_dirty(self, guild_id: str):
        self._dirty.add(guild_id)

    async def persist_all(self):
        for guild_id in list(self._dirty):
            try:
                tracks = self.get_queue(guild_id)
                await db.save_queue(guild_id, tracks)
            except Exception as e:
                logger.error(f"Failed to persist queue for {guild_id}: {e}")
        self._dirty.clear()

    async def load_from_db(self, guild_id: str) -> bool:
        try:
            tracks = await db.load_queue(guild_id)
            if tracks:
                self._queues[guild_id] = tracks
                self._positions[guild_id] = len(tracks)
                logger.music("info", f"Queue restored from database", guild=guild_id, count=len(tracks))
                return True
        except Exception as e:
            logger.error(f"Failed to load queue for {guild_id}: {e}")
        return False

    def cleanup(self, guild_id: str):
        self._queues.pop(guild_id, None)
        self._positions.pop(guild_id, None)
        self._histories.pop(guild_id, None)
        self._loop_modes.pop(guild_id, None)
        self._current_tracks.pop(guild_id, None)
        self._dirty.discard(guild_id)


queue_manager = QueueManager()
