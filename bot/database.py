import aiosqlite
import os
from bot.logger import logger


class DatabaseManager:
    def __init__(self, db_path: str = "data/database/cowmusic.db"):
        self.db_path = db_path
        self._pool = None

    async def initialize(self):
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
        self._pool = await aiosqlite.connect(self.db_path)
        self._pool.row_factory = aiosqlite.Row
        await self._create_tables()
        logger.info("Database initialized successfully")

    async def _create_tables(self):
        await self._pool.executescript("""
            CREATE TABLE IF NOT EXISTS guilds (
                guild_id TEXT PRIMARY KEY,
                volume INTEGER DEFAULT 100,
                announce_channel_id TEXT,
                loop_mode TEXT DEFAULT 'none',
                last_voice_channel_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id TEXT NOT NULL,
                position INTEGER NOT NULL,
                track_url TEXT NOT NULL,
                track_title TEXT NOT NULL,
                track_author TEXT DEFAULT 'Unknown',
                track_duration INTEGER DEFAULT 0,
                track_thumbnail TEXT,
                requested_by TEXT NOT NULL,
                source TEXT DEFAULT 'youtube',
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS queue_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id TEXT NOT NULL,
                track_url TEXT NOT NULL,
                track_title TEXT NOT NULL,
                track_author TEXT DEFAULT 'Unknown',
                track_duration INTEGER DEFAULT 0,
                track_thumbnail TEXT,
                requested_by TEXT NOT NULL,
                source TEXT DEFAULT 'youtube',
                played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS player_messages (
                guild_id TEXT PRIMARY KEY,
                channel_id TEXT NOT NULL,
                message_id TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS announcements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id TEXT NOT NULL,
                channel_id TEXT,
                message TEXT NOT NULL,
                image_url TEXT,
                announced_by TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS announcement_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id TEXT NOT NULL,
                channel_id TEXT,
                title TEXT,
                message TEXT NOT NULL,
                image_url TEXT,
                announced_by TEXT NOT NULL,
                announce_role_used TEXT,
                ping_used INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_queue_guild ON queue(guild_id);
            CREATE INDEX IF NOT EXISTS idx_queue_history_guild ON queue_history(guild_id);
        """)
        await self._pool.commit()

        try:
            await self._pool.execute("ALTER TABLE announcement_log ADD COLUMN title TEXT")
            await self._pool.commit()
        except Exception:
            pass

    async def get_guild(self, guild_id: str):
        async with self._pool.execute(
            "SELECT * FROM guilds WHERE guild_id = ?", (guild_id,)
        ) as cursor:
            return await cursor.fetchone()

    async def upsert_guild(self, guild_id: str, **kwargs):
        existing = await self.get_guild(guild_id)
        if existing:
            sets = ", ".join(f"{k} = ?" for k in kwargs.keys())
            values = list(kwargs.values()) + [guild_id]
            await self._pool.execute(
                f"UPDATE guilds SET {sets}, updated_at = CURRENT_TIMESTAMP WHERE guild_id = ?",
                values,
            )
        else:
            keys = ["guild_id"] + list(kwargs.keys())
            placeholders = ", ".join("?" for _ in keys)
            values = [guild_id] + list(kwargs.values())
            await self._pool.execute(
                f"INSERT INTO guilds ({', '.join(keys)}) VALUES ({placeholders})",
                values,
            )
        await self._pool.commit()

    # --- Queue persistence ---

    async def save_queue(self, guild_id: str, tracks: list):
        await self._pool.execute("DELETE FROM queue WHERE guild_id = ?", (guild_id,))
        for pos, track in enumerate(tracks):
            await self._pool.execute(
                """INSERT INTO queue (guild_id, position, track_url, track_title,
                   track_author, track_duration, track_thumbnail, requested_by, source)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    guild_id,
                    pos,
                    track.get("url", ""),
                    track.get("title", "Unknown"),
                    track.get("author", "Unknown"),
                    track.get("duration", 0),
                    track.get("thumbnail", ""),
                    track.get("requester", ""),
                    track.get("source", "youtube"),
                ),
            )
        await self._pool.commit()

    async def load_queue(self, guild_id: str):
        async with self._pool.execute(
            "SELECT * FROM queue WHERE guild_id = ? ORDER BY position ASC", (guild_id,)
        ) as cursor:
            rows = await cursor.fetchall()
        tracks = []
        for row in rows:
            tracks.append({
                "url": row["track_url"],
                "title": row["track_title"],
                "author": row["track_author"],
                "duration": row["track_duration"],
                "thumbnail": row["track_thumbnail"],
                "requester": row["requested_by"],
                "source": row["source"],
            })
        return tracks

    async def clear_queue(self, guild_id: str):
        await self._pool.execute("DELETE FROM queue WHERE guild_id = ?", (guild_id,))
        await self._pool.commit()

    # --- History ---

    async def save_history(self, guild_id: str, track: dict):
        await self._pool.execute(
            """INSERT INTO queue_history (guild_id, track_url, track_title,
               track_author, track_duration, track_thumbnail, requested_by, source)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                guild_id,
                track.get("url", ""),
                track.get("title", "Unknown"),
                track.get("author", "Unknown"),
                track.get("duration", 0),
                track.get("thumbnail", ""),
                track.get("requester", ""),
                track.get("source", "youtube"),
            ),
        )
        await self._pool.commit()

    # --- Player messages ---

    async def save_player_message(self, guild_id: str, channel_id: str, message_id: str):
        await self._pool.execute(
            """INSERT OR REPLACE INTO player_messages (guild_id, channel_id, message_id)
               VALUES (?, ?, ?)""",
            (guild_id, channel_id, message_id),
        )
        await self._pool.commit()

    async def get_player_message(self, guild_id: str):
        async with self._pool.execute(
            "SELECT * FROM player_messages WHERE guild_id = ?", (guild_id,)
        ) as cursor:
            return await cursor.fetchone()

    async def delete_player_message(self, guild_id: str):
        await self._pool.execute(
            "DELETE FROM player_messages WHERE guild_id = ?", (guild_id,)
        )
        await self._pool.commit()

    async def get_all_player_messages(self):
        async with self._pool.execute(
            "SELECT * FROM player_messages"
        ) as cursor:
            return await cursor.fetchall()

    # --- Announcements ---

    async def log_announcement(self, guild_id: str, channel_id: str, title: str = "",
                                message: str = "", image_url: str = "", announced_by: str = "",
                                announce_role: str = None, ping_used: bool = False):
        await self._pool.execute(
            """INSERT INTO announcement_log (guild_id, channel_id, title, message, image_url,
               announced_by, announce_role_used, ping_used)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (guild_id, channel_id, title, message, image_url, announced_by, announce_role, int(ping_used)),
        )
        await self._pool.commit()

    # --- Voice channel persistence ---

    async def save_last_voice_channel(self, guild_id: str, channel_id: str):
        await self.upsert_guild(guild_id, last_voice_channel_id=channel_id)

    async def get_last_voice_channel(self, guild_id: str):
        guild = await self.get_guild(guild_id)
        if guild:
            return guild["last_voice_channel_id"]
        return None

    async def close(self):
        if self._pool:
            await self._pool.close()


db = DatabaseManager()
