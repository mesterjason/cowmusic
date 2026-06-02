import discord
from discord.ext import commands
import sys

from bot.logger import logger
from bot.database import db
from bot.music.player import player_manager
from bot.music.queue import queue_manager
from bot.music.spotify import spotify
from bot.errors import get_full_error_info
from bot.ui.views import PlayerView
from config import Config


class CowMusicBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.voice_states = True
        intents.guilds = True
        intents.members = True

        super().__init__(
            command_prefix=Config.BOT_PREFIX,
            intents=intents,
            help_command=None,
            activity=discord.Activity(
                type=discord.ActivityType.listening,
                name=Config.BOT_ACTIVITY,
            ),
            status=discord.Status.online,
        )

        self.initial_extensions = [
            "bot.cogs.music",
            "bot.cogs.announce",
            "bot.cogs.info",
        ]
        self._has_resumed = False

    async def setup_hook(self):
        logger.info("Starting CowMusic bot setup...")

        errors = Config.validate()
        for error in errors:
            logger.warning(f"Configuration warning: {error}")

        await db.initialize()

        spotify.initialize()

        player_manager.bot = self

        for extension in self.initial_extensions:
            try:
                await self.load_extension(extension)
                logger.info(f"Loaded extension: {extension}")
            except Exception as e:
                logger.error(f"Failed to load extension {extension}: {e}")

        await self._restore_persistent_views()
        await player_manager.restore_all()

        await self.tree.sync()
        logger.info(f"Synced {len(self.tree.get_commands())} slash commands")
        logger.info("CowMusic bot setup complete")

    async def _restore_persistent_views(self):
        try:
            messages = await db.get_all_player_messages()
            count = 0
            for record in messages:
                try:
                    guild_id = record["guild_id"]
                    message_id = int(record["message_id"])
                    player = player_manager.get_player(guild_id)
                    view = PlayerView(player)
                    self.add_view(view, message_id=message_id)
                    count += 1
                except Exception as e:
                    logger.error(f"Failed to restore view for {record.get('guild_id')}: {e}")
            logger.info(f"Restored {count} persistent views")
        except Exception as e:
            logger.error(f"Persistent view restoration error: {e}")

    async def _resume_playback(self):
        for guild_id, player in list(player_manager.get_all_players().items()):
            try:
                guild = self.get_guild(int(guild_id))
                if not guild:
                    continue
                if guild.voice_client is not None:
                    continue
                last_channel_id = await db.get_last_voice_channel(guild_id)
                if not last_channel_id:
                    continue
                channel = guild.get_channel(int(last_channel_id))
                if not channel:
                    continue
                try:
                    members_in_vc = [m for m in channel.members if not m.bot]
                    if not members_in_vc:
                        logger.voice("info", "No members in voice channel, skipping resume", guild=guild_id)
                        continue
                except Exception:
                    pass
                if queue_manager.remaining(guild_id) > 0:
                    next_track = queue_manager.next(guild_id)
                    if next_track:
                        await player.connect(channel)
                        await player.play(next_track)
                        logger.music("info", f"Resumed playback after restart", guild=guild_id)
            except Exception as e:
                logger.error(f"Failed to resume playback for {guild_id}: {e}")

    async def on_ready(self):
        logger.info(f"Logged in as {self.user} (ID: {self.user.id})")
        logger.info(f"Connected to {len(self.guilds)} guilds")
        logger.info(f"Bot version: {Config.BOT_VERSION}")
        if not self._has_resumed:
            self._has_resumed = True
            await self._resume_playback()

    async def on_resumed(self):
        logger.info("Gateway session resumed")

    async def on_disconnect(self):
        logger.warning("Gateway disconnected, persisting queue...")
        try:
            await queue_manager.persist_all()
        except Exception as e:
            logger.error(f"Failed to persist queue on disconnect: {e}")

    async def on_voice_state_update(self, member: discord.Member, before, after):
        if member.id == self.user.id:
            await player_manager.on_voice_state_update(member, before, after)

    async def on_guild_join(self, guild):
        logger.info(f"Joined guild: {guild.name} (ID: {guild.id})")

    async def on_guild_remove(self, guild):
        logger.info(f"Removed from guild: {guild.name} (ID: {guild.id})")
        await player_manager.remove_player(str(guild.id))
        await db.delete_player_message(str(guild.id))

    async def on_error(self, event_method, *args, **kwargs):
        exc_info = sys.exc_info()
        if exc_info[0] and exc_info[1]:
            error_info = get_full_error_info(exc_info[1])
            logger.error(f"Event error in {event_method}: {error_info}")

    async def close(self):
        logger.info("Bot closing, persisting queue...")
        try:
            await queue_manager.persist_all()
        except Exception as e:
            logger.error(f"Failed to persist queue on close: {e}")
        try:
            await db.close()
        except Exception as e:
            logger.error(f"Failed to close database: {e}")
        await super().close()
        logger.info("Bot closed")


def run_bot():
    bot = CowMusicBot()
    try:
        bot.run(Config.DISCORD_BOT_TOKEN, log_handler=None, reconnect=True)
    except discord.LoginFailure:
        logger.critical("Failed to login. Check your DISCORD_BOT_TOKEN in .env")
        sys.exit(1)
    except discord.PrivilegedIntentsRequired:
        logger.critical("Privileged intents required. Enable them in Discord Developer Portal.")
        sys.exit(1)
    except Exception as e:
        logger.critical(f"Fatal error starting bot: {e}")
        sys.exit(1)
