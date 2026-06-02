import discord
from bot.utils.helpers import format_duration, create_progress_bar
from bot.music.queue import queue_manager
from config import Config


DIVIDER = "\u2500" * 26


def _get_color(state: str) -> discord.Color:
    if state == "playing":
        return discord.Color.from_str("#1DB954")
    elif state == "paused":
        return discord.Color.from_str("#F59E0B")
    return discord.Color.from_str("#9B59B6")


def _get_voice_status(state: str, voice_client) -> str:
    if state == "disconnected" or not voice_client or not voice_client.is_connected():
        return "\u274C Disconnected"
    elif state == "paused":
        return "\u23F8\uFE0F Paused"
    return "\u25B6\uFE0F Playing"


def _get_upcoming(guild_id: str, max_show: int = 3) -> str:
    queue = queue_manager.get_queue(guild_id)
    if not queue or len(queue) <= 1:
        return ""
    upcoming = queue[1:1 + max_show]
    lines = []
    for i, track in enumerate(upcoming, 1):
        title = track.get("title", "Unknown")[:40]
        author = track.get("author", "Unknown")[:20]
        lines.append(f"`{i}.` **{title}** \u2014 {author}")
    remaining = queue_manager.remaining(guild_id) - max_show
    if remaining > 0:
        lines.append(f"`+{remaining}` more tracks")
    return "\n".join(lines)


async def create_idle_embed(bot=None) -> discord.Embed:
    embed = discord.Embed(
        title="\uD83C\uDFB5  Now Playing",
        description=(
            f"{DIVIDER}\n"
            "No track currently playing.\n"
            "Use `/play` to start the music!\n"
            f"{DIVIDER}"
        ),
        color=discord.Color.from_str("#9B59B6"),
    )
    embed.set_image(url=Config.MUSIC_GIFS[0])
    embed.set_footer(
        text="\U0001F404 CowMusic \u2022 Premium Music Experience",
        icon_url=bot.user.display_avatar.url if bot and bot.user else None,
    )
    return embed


async def create_music_player_embed(player) -> discord.Embed:
    track = player.current_track
    state = player._state
    guild_id = player.guild_id

    if not track or state in ("stopped", "disconnected"):
        return await create_idle_embed(player.bot)

    title = track.get("spotify_title", track.get("title", "Unknown"))
    author = track.get("spotify_author", track.get("author", "Unknown"))
    duration = track.get("duration", 0)
    thumbnail = track.get("thumbnail", "")
    requester = track.get("requester", "Unknown")
    volume = player.volume
    remaining = queue_manager.remaining(guild_id)
    loop_mode = queue_manager.get_loop_mode(guild_id)
    source_icon = "\U0001F4FA" if track.get("source") == "youtube" else "\U0001F3B5"

    current_pos = 0
    if player.voice_client and player.voice_client.is_playing() and player.voice_client.source:
        try:
            source = player.voice_client.source
            if hasattr(source, "_player") and hasattr(source._player, "position"):
                current_pos = int(source._player.position / 1000)
        except (AttributeError, TypeError, ValueError):
            current_pos = 0

    progress_bar = create_progress_bar(current_pos, duration)
    current_str = format_duration(current_pos)
    total_str = format_duration(duration)
    voice_status = _get_voice_status(state, player.voice_client)

    loop_display = {
        "none": "\u2753 Off",
        "track": "\U0001F502 Track",
        "queue": "\U0001F501 Queue",
    }.get(loop_mode, "\u2753 Off")

    description = (
        f"{source_icon} **{title}**\n"
        f"\uD83C\uDFA4 {author}\n\n"
        f"{progress_bar}\n"
        f"`{current_str}` / `{total_str}`\n"
        f"{DIVIDER}"
    )

    embed = discord.Embed(
        description=description,
        color=_get_color(state),
    )

    if thumbnail:
        embed.set_thumbnail(url=thumbnail)

    embed.add_field(name="\U0001F50A Volume", value=f"`{volume}%`", inline=True)
    embed.add_field(name="\U0001F4C3 Queue", value=f"`{remaining}` tracks", inline=True)
    embed.add_field(name="\U0001F501 Loop", value=f"`{loop_display}`", inline=True)
    embed.add_field(name="\U0001F4E1 Status", value=voice_status, inline=True)
    embed.add_field(
        name="\uD83D\uDC64 Requested",
        value=f"<@{requester}>" if requester.isdigit() else requester,
        inline=True,
    )

    upcoming = _get_upcoming(guild_id)
    if upcoming:
        embed.add_field(name="\u23ED\uFE0F Up Next", value=upcoming, inline=False)

    embed.set_image(url=Config.MUSIC_GIFS[0])
    embed.set_footer(
        text="\U0001F404 CowMusic \u2022 Premium Music Experience",
        icon_url=player.bot.user.display_avatar.url if player.bot and player.bot.user else None,
    )

    return embed


def create_announce_embed(
    text: str = None,
    image_url: str = None,
) -> discord.Embed:
    embed = discord.Embed(
        description=text,
        color=discord.Color.from_str(Config.ANNOUNCE_COLOR),
    )

    if image_url:
        embed.set_image(url=image_url)

    return embed


def create_info_embed(bot, start_time: str, version: str) -> discord.Embed:
    embed = discord.Embed(
        title="\U0001F404 CowMusic Information",
        description=(
            "CowMusic is a feature-rich Discord music bot.\n\n"
            "**Features:**\n"
            "\uD83C\uDFB5 YouTube & Spotify playback\n"
            "\uD83C\uDFB6 Smart queue system\n"
            "\U0001F50A Volume control\n"
            "\U0001F501 Loop & shuffle\n"
            "\u23F0 24/7 uptime\n"
        ),
        color=discord.Color.from_rgb(147, 112, 219),
    )

    embed.add_field(
        name="\uD83E\uDD16 Bot Info",
        value=(
            f"**Version:** `{version}`\n"
            f"**Uptime:** `{start_time}`\n"
            f"**Library:** `discord.py`\n"
        ),
        inline=False,
    )

    embed.add_field(
        name="\uD83D\uDCD6 Command Guide",
        value=(
            "**`/play <song>`** - Play a song or add to queue\n"
            "  - YouTube links, Spotify links, or search by name\n"
            "**`/announce`** - Send server announcements\n"
            "**`/info`** - Bot information and help\n\n"
            "**Player Buttons:**\n"
            "\u23EE Previous  \u23EF Pause/Resume  \u23ED Next\n"
            "\U0001F501 Loop  \U0001F500 Shuffle  \U0001F50A Volume  \u23F9 Stop\n"
            "\U0001F50C Disconnect"
        ),
        inline=False,
    )

    embed.set_thumbnail(url=bot.user.display_avatar.url if bot.user else "")
    embed.set_footer(
        text=f"CowMusic v{version} | Premium Music Experience",
        icon_url=bot.user.display_avatar.url if bot.user else "",
    )

    return embed
