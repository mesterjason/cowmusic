import discord
from discord import app_commands
from discord.ext import commands

from bot.logger import logger
from bot.errors import VoiceError, TrackError, PlayerError, format_error_for_user
from bot.music.player import player_manager
from bot.music.queue import queue_manager
from bot.music.sources import track_resolver
from bot.utils.helpers import (
    is_url,
    sanitize_input,
    cooldown_manager,
    format_duration,
)


class MusicCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        logger.info("Music cog loaded")

    @app_commands.command(name="play", description="Play a song from YouTube, Spotify, or search by name")
    @app_commands.describe(query="Song name, YouTube URL, or Spotify URL")
    async def play(self, interaction: discord.Interaction, query: str):
        if cooldown_manager.is_on_cooldown(f"play:{interaction.user.id}", 1.5):
            await interaction.response.send_message(
                ":hourglass: Please wait before using another command.", ephemeral=True
            )
            return

        cooldown_manager.add_cooldown(f"play:{interaction.user.id}")

        if not isinstance(interaction.user, discord.Member) or not interaction.user.voice:
            await interaction.response.send_message(
                ":microphone2: You must be in a voice channel first!", ephemeral=True
            )
            return

        if not interaction.user.voice.channel:
            await interaction.response.send_message(
                ":microphone2: You must be in a voice channel first!", ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True)

        try:
            player = player_manager.get_player(str(interaction.guild_id))
            guild_id = str(interaction.guild_id)
            target_channel = interaction.channel

            await player.connect(interaction.user.voice.channel)
            await player.set_player_channel(target_channel)

            query = query.strip()
            resolved = await track_resolver.resolve(query)

            if not resolved:
                await interaction.followup.send(
                    ":warning: Could not find any results for your query.", ephemeral=True
                )
                return

            if "tracks" in resolved:
                playlist_name = resolved.get("title", "Playlist")
                tracks = resolved["tracks"]
                if not tracks:
                    await interaction.followup.send(
                        ":warning: The playlist is empty or could not be loaded.", ephemeral=True
                    )
                    return
                for t in tracks:
                    t["requester"] = str(interaction.user.id)
                count = queue_manager.add_multiple(guild_id, tracks)
                await queue_manager.persist_all()
                msg = f":notes: Loaded **{count}** tracks from **{playlist_name}**"
                await interaction.followup.send(msg, ephemeral=False)

                if not player.is_playing and not player.is_paused:
                    next_track = queue_manager.next(guild_id)
                    if next_track:
                        await player.play(next_track)
            else:
                resolved["requester"] = str(interaction.user.id)
                position = queue_manager.add(guild_id, resolved)
                await queue_manager.persist_all()
                title = resolved.get("spotify_title", resolved.get("title", "Unknown"))
                dur = format_duration(resolved.get("duration", 0))
                msg = f":musical_note: Added **{title}** `[{dur}]` to position #{position}"
                await interaction.followup.send(msg, ephemeral=False)

                if not player.is_playing and not player.is_paused:
                    next_track = queue_manager.next(guild_id)
                    if next_track:
                        await player.play(next_track)

        except (VoiceError, PlayerError) as e:
            error_msg = format_error_for_user(e)
            try:
                await interaction.followup.send(error_msg, ephemeral=True)
            except Exception:
                pass
        except Exception as e:
            logger.error(f"Play command error: {e}", exc_info=True)
            try:
                await interaction.followup.send(
                    ":warning: An unexpected error occurred while processing your request.", ephemeral=True
                )
            except Exception:
                pass

    @app_commands.command(name="search", description="Search for a song and select from results")
    @app_commands.describe(query="Search query")
    async def search(self, interaction: discord.Interaction, query: str):
        if not isinstance(interaction.user, discord.Member) or not interaction.user.voice:
            await interaction.response.send_message(
                ":microphone2: You must be in a voice channel first!", ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True)

        try:
            results = await track_resolver.search(sanitize_input(query))
            if not results:
                await interaction.followup.send(
                    ":warning: No results found for your query.", ephemeral=True
                )
                return

            from bot.ui.views import TrackSelectView
            view = TrackSelectView(results)

            embed = discord.Embed(
                title=":mag_right: Search Results",
                description=f"Results for: **{sanitize_input(query, 100)}**\nSelect a track below:",
                color=discord.Color.from_rgb(147, 112, 219),
            )
            for i, track in enumerate(results[:10]):
                duration = format_duration(track.get("duration", 0))
                embed.add_field(
                    name=f"**{i + 1}. {track.get('title', 'Unknown')[:50]}**",
                    value=f"by {track.get('author', 'Unknown')} `[{duration}]`",
                    inline=False,
                )

            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
            await view.wait()

            if view.selected_track:
                player = player_manager.get_player(str(interaction.guild_id))
                guild_id = str(interaction.guild_id)

                await player.connect(interaction.user.voice.channel)
                await player.set_player_channel(interaction.channel)

                view.selected_track["requester"] = str(interaction.user.id)
                position = queue_manager.add(guild_id, view.selected_track)
                await queue_manager.persist_all()

                title = view.selected_track.get("title", "Unknown")
                await interaction.edit_original_response(
                    embed=discord.Embed(
                        title=":white_check_mark: Track Selected",
                        description=f"Added **{title}** to position #{position}",
                        color=discord.Color.green(),
                    ),
                    view=None,
                )

                if not player.is_playing and not player.is_paused:
                    next_track = queue_manager.next(guild_id)
                    if next_track:
                        await player.play(next_track)
            else:
                try:
                    await interaction.edit_original_response(
                        embed=discord.Embed(
                            title=":stopwatch: Search Cancelled",
                            color=discord.Color.orange(),
                        ),
                        view=None,
                    )
                except Exception:
                    pass
        except Exception as e:
            logger.error(f"Search command error: {e}", exc_info=True)
            try:
                await interaction.followup.send(
                    ":warning: An error occurred while searching.", ephemeral=True
                )
            except Exception:
                pass

    @app_commands.command(name="queue", description="Show the current music queue")
    async def queue(self, interaction: discord.Interaction):
        guild_id = str(interaction.guild_id)
        q = queue_manager.get_queue(guild_id)
        remaining = queue_manager.remaining(guild_id)
        current = queue_manager.get_current_track(guild_id)

        if not q and not current:
            await interaction.response.send_message(
                ":notes: The queue is empty.", ephemeral=True
            )
            return

        embed = discord.Embed(
            title=":notes: Music Queue",
            color=discord.Color.from_rgb(147, 112, 219),
        )

        if current:
            title = current.get("spotify_title", current.get("title", "Unknown"))
            author = current.get("spotify_author", current.get("author", "Unknown"))
            dur = format_duration(current.get("duration", 0))
            embed.description = f"**Now Playing:** {title} - {author} `[{dur}]`\n"

        if remaining > 0:
            embed.description = embed.description or ""
            embed.description += f"\n**Up Next ({remaining} tracks):**\n"
            total_dur = 0
            pos = queue_manager._positions.get(guild_id, 0)
            for i, track in enumerate(q[pos:pos + 15], 1):
                title = track.get("title", "Unknown")[:40]
                author = track.get("author", "Unknown")[:20]
                dur = format_duration(track.get("duration", 0))
                embed.add_field(
                    name=f"{i}. {title}",
                    value=f"by {author} `[{dur}]`",
                    inline=False,
                )
                total_dur += track.get("duration", 0)
            if remaining > 15:
                embed.set_footer(text=f"... and {remaining - 15} more | Total: {format_duration(total_dur)}")
            else:
                embed.set_footer(text=f"Total: {format_duration(total_dur)}")
        else:
            embed.description = (embed.description or "") + "\n:white_check_mark: End of queue."

        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(MusicCog(bot))
