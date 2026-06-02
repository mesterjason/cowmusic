import asyncio
from typing import Optional
import discord
from discord import FFmpegPCMAudio

from bot.logger import logger
from bot.errors import PlayerError, VoiceError
from bot.music.queue import queue_manager
from bot.music.youtube import youtube
from bot.database import db
from config import Config


class AudioPlayer:
    FFMPEG_OPTIONS = {
        "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
        "options": "-vn",
    }

    def __init__(self, bot, guild_id: str):
        self.bot = bot
        self.guild_id = guild_id
        self.guild = None
        self.voice_client: Optional[discord.VoiceClient] = None
        self._current_track: Optional[dict] = None
        self._volume = Config.DEFAULT_VOLUME
        self._state = "idle"
        self._player_message: Optional[discord.Message] = None
        self._player_channel: Optional[discord.TextChannel] = None
        self._lock = asyncio.Lock()
        self._disconnecting = False
        self._last_channel_id: Optional[int] = None
        self._reconnect_task: Optional[asyncio.Task] = None
        self._reconnecting = False

    @property
    def is_playing(self) -> bool:
        return self._state == "playing" and self.voice_client and self.voice_client.is_playing()

    @property
    def is_paused(self) -> bool:
        return self._state == "paused"

    @property
    def current_track(self) -> Optional[dict]:
        return self._current_track

    @property
    def volume(self) -> int:
        return self._volume

    async def set_volume(self, volume: int):
        self._volume = max(0, min(Config.MAX_VOLUME, volume))
        if self.voice_client and self.voice_client.source:
            self.voice_client.source.volume = self._volume / 100.0
        await self._save_state()
        await self._update_player_message()

    async def connect(self, channel: discord.VoiceChannel) -> bool:
        try:
            self.guild = channel.guild
            self._last_channel_id = channel.id

            guild_vc = channel.guild.voice_client
            if guild_vc is not None:
                logger.voice("debug", f"Existing guild voice_client state: connected={guild_vc.is_connected()}, channel={guild_vc.channel}", guild=self.guild_id)
                if guild_vc.is_connected():
                    self.voice_client = guild_vc
                    if guild_vc.channel == channel:
                        return True
                    await guild_vc.move_to(channel)
                    return True
                try:
                    await guild_vc.disconnect(force=True)
                    logger.voice("info", "Cleaned up stale voice client", guild=self.guild_id)
                except Exception as e:
                    logger.voice("warning", f"Failed to clean up stale voice client: {e}", guild=self.guild_id)

            if self.voice_client and self.voice_client.is_connected():
                if self.voice_client.channel == channel:
                    return True
                await self.voice_client.move_to(channel)
                return True

            logger.voice("info", f"Connecting to voice channel {channel.id}...", guild=self.guild_id)
            self.voice_client = await channel.connect(timeout=20, reconnect=False)
            await db.save_last_voice_channel(self.guild_id, str(channel.id))
            logger.voice("info", f"Connected to voice channel {channel.id}", guild=self.guild_id)
            return True
        except asyncio.TimeoutError:
            logger.voice("error", "Timeout connecting to voice channel", guild=self.guild_id)
            raise VoiceError("Failed to connect to voice channel (timeout)")
        except discord.Forbidden:
            raise VoiceError("I don't have permission to join that voice channel")
        except discord.HTTPException as e:
            raise VoiceError(f"Failed to connect to voice channel: {e}")

    async def disconnect(self):
        if self._disconnecting:
            return
        self._disconnecting = True
        try:
            if self._reconnect_task and not self._reconnect_task.done():
                self._reconnect_task.cancel()
                self._reconnect_task = None
            await self._stop_player()
            if self.voice_client and self.voice_client.is_connected():
                await self.voice_client.disconnect(force=False)
            self.voice_client = None
            self._state = "disconnected"
            logger.voice("info", "Disconnected from voice", guild=self.guild_id)
        except Exception as e:
            logger.error(f"Disconnect error: {e}", guild=self.guild_id)
        finally:
            self._disconnecting = False

    async def play(self, track: dict):
        async with self._lock:
            try:
                if not self.voice_client or not self.voice_client.is_connected():
                    if self._last_channel_id and self.guild:
                        channel = self.guild.get_channel(self._last_channel_id)
                        if channel:
                            await self.connect(channel)
                    if not self.voice_client or not self.voice_client.is_connected():
                        raise VoiceError("Not connected to a voice channel")

                self._current_track = track
                queue_manager.set_track(self.guild_id, track)
                self._state = "playing"

                audio_url = await self._get_audio_url(track["url"])
                if not audio_url:
                    raise PlayerError("Could not extract audio URL")

                try:
                    audio_source = FFmpegPCMAudio(
                        audio_url,
                        executable=Config.FFMPEG_BINARY,
                        **self.FFMPEG_OPTIONS,
                    )
                except FileNotFoundError:
                    logger.error("FFmpeg binary not found. Install FFmpeg and ensure it's in PATH.", guild=self.guild_id)
                    raise PlayerError("FFmpeg not found. Install FFmpeg to play audio.")

                volume_source = discord.PCMVolumeTransformer(audio_source, volume=self._volume / 100.0)

                def after_play(error):
                    if error:
                        logger.error(f"Playback error: {error}", guild=self.guild_id)
                    asyncio.run_coroutine_threadsafe(
                        self._on_track_end(error), self.bot.loop
                    )

                self.voice_client.play(volume_source, after=after_play)

                await db.save_history(self.guild_id, track)

                logger.music("info", f"Now playing: {track.get('title')}", guild=self.guild_id)
                await self._update_player_message()

            except (VoiceError, PlayerError):
                raise
            except Exception as e:
                logger.error(f"Play error: {e}", guild=self.guild_id)
                raise PlayerError(f"Failed to play track: {e}")

    async def _on_track_end(self, error=None):
        async with self._lock:
            try:
                if error:
                    logger.error(f"Track ended with error: {error}", guild=self.guild_id)
                next_track = queue_manager.next(self.guild_id)
                if next_track:
                    await self.play(next_track)
                else:
                    self._current_track = None
                    queue_manager.set_track(self.guild_id, None)
                    self._state = "idle"
                    await self._update_player_message()
            except Exception as e:
                logger.error(f"Track end handler error: {e}", guild=self.guild_id)

    async def pause(self):
        if self.voice_client and self.voice_client.is_playing():
            self.voice_client.pause()
            self._state = "paused"
            await self._update_player_message()
            logger.music("info", "Playback paused", guild=self.guild_id)

    async def resume(self):
        if self.voice_client and self.voice_client.is_paused():
            self.voice_client.resume()
            self._state = "playing"
            await self._update_player_message()
            logger.music("info", "Playback resumed", guild=self.guild_id)

    async def _stop_player(self):
        try:
            if self.voice_client and self.voice_client.is_playing():
                self.voice_client.stop()
            if self.voice_client and self.voice_client.source:
                try:
                    self.voice_client.source.cleanup()
                except Exception:
                    pass
            self._state = "stopped"
            self._current_track = None
            queue_manager.set_track(self.guild_id, None)
        except Exception as e:
            logger.error(f"Stop error: {e}", guild=self.guild_id)

    async def stop(self):
        async with self._lock:
            await self._stop_player()

    async def skip(self):
        if self.voice_client and self.voice_client.is_playing():
            self.voice_client.stop()

    async def previous(self):
        prev = queue_manager.previous(self.guild_id)
        if prev:
            if self.voice_client and self.voice_client.is_playing():
                self.voice_client.stop()
            await self.play(prev)
            return True
        return False

    async def set_loop_mode(self, mode: str):
        queue_manager.set_loop_mode(self.guild_id, mode)
        await self._update_player_message()

    def get_loop_mode(self) -> str:
        return queue_manager.get_loop_mode(self.guild_id)

    async def shuffle_queue(self):
        queue_manager.shuffle(self.guild_id)
        await self._update_player_message()

    async def _get_audio_url(self, url: str) -> Optional[str]:
        try:
            info = await youtube.extract_info(url, download=False)
            if not info:
                logger.music("error", "yt-dlp returned no info for URL", url=url)
                return None
            if "entries" in info and info["entries"]:
                info = info["entries"][0]
            audio_url = info.get("url")
            if not audio_url:
                logger.music("error", "No audio URL in extracted info", url=url)
                return None
            return audio_url
        except Exception as e:
            logger.error(f"Audio URL extraction error: {e}", url=url, exc_info=True)
            return None

    async def set_player_channel(self, channel: discord.TextChannel):
        self._player_channel = channel

    async def _update_player_message(self):
        try:
            embed = await self._create_player_embed()
            view = self._create_player_view()

            if self._player_message:
                try:
                    await self._player_message.edit(embed=embed, view=view)
                    return
                except discord.NotFound:
                    self._player_message = None
                except discord.HTTPException:
                    return

            if self._player_channel:
                try:
                    self._player_message = await self._player_channel.send(embed=embed, view=view)
                    await db.save_player_message(
                        self.guild_id,
                        str(self._player_channel.id),
                        str(self._player_message.id),
                    )
                except (discord.Forbidden, discord.HTTPException) as e:
                    logger.error(f"Failed to send player message: {e}", guild=self.guild_id)
        except Exception as e:
            logger.error(f"Player message update error: {e}", guild=self.guild_id)

    async def restore_player_message(self):
        try:
            record = await db.get_player_message(self.guild_id)
            if not record:
                return
            channel = self.bot.get_channel(int(record["channel_id"]))
            if not channel:
                await db.delete_player_message(self.guild_id)
                return
            try:
                message = await channel.fetch_message(int(record["message_id"]))
                self._player_message = message
                self._player_channel = channel
                await self._update_player_message()
                logger.voice("info", f"Restored player message", guild=self.guild_id)
            except discord.NotFound:
                await db.delete_player_message(self.guild_id)
            except discord.HTTPException:
                pass
        except Exception as e:
            logger.error(f"Player message restoration error: {e}", guild=self.guild_id)

    async def handle_voice_disconnect(self):
        if self._reconnecting:
            return
        self._reconnecting = True
        logger.voice("warning", "Voice disconnected unexpectedly", guild=self.guild_id)
        self._state = "disconnected"
        self.voice_client = None
        await self._update_player_message()

        if self._reconnect_task and not self._reconnect_task.done():
            self._reconnect_task.cancel()

        async def try_reconnect(attempt=1, max_attempts=3):
            delay = min(3 * (2 ** (attempt - 1)), 15)
            await asyncio.sleep(delay)
            try:
                if not self._last_channel_id or not self.guild:
                    logger.voice("warning", "No last channel to reconnect to", guild=self.guild_id)
                    return
                channel = self.guild.get_channel(self._last_channel_id)
                if not channel:
                    logger.voice("warning", "Last voice channel not found", guild=self.guild_id)
                    return
                await self.connect(channel)
                logger.voice("info", "Reconnected to voice channel", guild=self.guild_id)
                if self._current_track and self._state != "playing":
                    await self.play(self._current_track)
                elif queue_manager.remaining(self.guild_id) > 0:
                    next_track = queue_manager.next(self.guild_id)
                    if next_track:
                        await self.play(next_track)
            except Exception as e:
                logger.voice("error", f"Reconnection attempt {attempt}/{max_attempts} failed: {e}", guild=self.guild_id)
                if attempt < max_attempts:
                    self._reconnect_task = asyncio.create_task(try_reconnect(attempt + 1, max_attempts))
                else:
                    logger.voice("error", "Max reconnection attempts reached. Giving up.", guild=self.guild_id)
                    self._reconnecting = False
                    await self._update_player_message()
                return
            self._reconnecting = False

        self._reconnect_task = asyncio.create_task(try_reconnect(1, 3))

    async def _create_player_embed(self) -> discord.Embed:
        from bot.ui.embeds import create_music_player_embed
        return await create_music_player_embed(self)

    def _create_player_view(self):
        from bot.ui.views import PlayerView
        return PlayerView(self)

    async def _save_state(self):
        try:
            await db.upsert_guild(
                self.guild_id,
                volume=self._volume,
                loop_mode=queue_manager.get_loop_mode(self.guild_id),
            )
        except Exception as e:
            logger.error(f"State save error: {e}", guild=self.guild_id)

    async def cleanup(self):
        if self._disconnecting:
            return
        self._disconnecting = True
        try:
            if self._reconnect_task and not self._reconnect_task.done():
                self._reconnect_task.cancel()
            queue_manager.clear(self.guild_id)
            await db.clear_queue(self.guild_id)
            await self._stop_player()
            if self.voice_client and self.voice_client.is_connected():
                await self.voice_client.disconnect(force=False)
            self.voice_client = None
            logger.voice("info", "Player cleaned up", guild=self.guild_id)
        except Exception as e:
            logger.error(f"Cleanup error: {e}", guild=self.guild_id)
        finally:
            self._disconnecting = False


class PlayerManager:
    def __init__(self, bot):
        self.bot = bot
        self._players = {}

    def get_player(self, guild_id: str) -> AudioPlayer:
        if guild_id not in self._players:
            self._players[guild_id] = AudioPlayer(self.bot, guild_id)
        return self._players[guild_id]

    async def remove_player(self, guild_id: str):
        if guild_id in self._players:
            await self._players[guild_id].cleanup()
            del self._players[guild_id]

    async def cleanup_all(self):
        for guild_id in list(self._players.keys()):
            await self.remove_player(guild_id)

    def get_all_players(self) -> dict:
        return self._players

    async def restore_all(self):
        messages = await db.get_all_player_messages()
        for record in messages:
            guild_id = record["guild_id"]
            player = self.get_player(guild_id)
            await player.restore_player_message()

        for guild_id in list(self._players.keys()):
            player = self._players[guild_id]
            await queue_manager.load_from_db(guild_id)
            saved = await db.get_guild(guild_id)
            if saved:
                player._volume = saved["volume"]
                queue_manager.set_loop_mode(guild_id, saved["loop_mode"])

    async def on_voice_state_update(self, member: discord.Member, before, after):
        if member.id != self.bot.user.id:
            return
        guild_id = str(member.guild.id)
        logger.voice("debug", f"Voice state update: before={before.channel.id if before.channel else None}, after={after.channel.id if after.channel else None}", guild=guild_id)
        if guild_id not in self._players:
            return
        player = self._players[guild_id]
        if after.channel is None and not player._disconnecting and not player._reconnecting:
            await player.handle_voice_disconnect()


player_manager = PlayerManager(None)
