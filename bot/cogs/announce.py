import discord
from discord import app_commands
from discord.ext import commands

from bot.logger import logger
from bot.utils.helpers import sanitize_input, cooldown_manager
from bot.ui.embeds import create_announce_embed
from config import Config


IMAGE_TYPES = ("image/png", "image/jpeg", "image/webp", "image/gif")
VIDEO_TYPES = ("video/mp4", "video/webm", "video/quicktime", "video/x-msvideo", "video/x-matroska")
MAX_FILE_SIZE = 50_000_000


class AnnounceModal(discord.ui.Modal, title="Write Announcement"):
    text = discord.ui.TextInput(
        label="Announcement Text",
        style=discord.TextStyle.paragraph,
        placeholder="Type your announcement here...\nPress Enter for new lines.",
        max_length=1900,
        required=False,
    )

    def __init__(self, cog, channel, media, ping):
        super().__init__()
        self.cog = cog
        self.channel = channel
        self.media = media
        self.ping = ping

    async def on_submit(self, interaction: discord.Interaction):
        await self.cog._post_announcement(interaction, self.channel, self.text.value, self.media, self.ping)


class AnnounceCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        logger.info("Announce cog loaded")

    async def _check_permissions(self, interaction, channel):
        if not isinstance(interaction.user, discord.Member):
            await interaction.response.send_message("\u26A0\uFE0F This command can only be used in a server.", ephemeral=True)
            return False

        if not interaction.user.guild_permissions.administrator:
            role = discord.utils.get(interaction.guild.roles, name=Config.ANNOUNCE_ROLE_NAME)
            if not role or role not in interaction.user.roles:
                await interaction.response.send_message(
                    f"\u26A0\uFE0F You need the **{Config.ANNOUNCE_ROLE_NAME}** role or **Administrator** permission.",
                    ephemeral=True,
                )
                return False

        if not isinstance(channel, discord.TextChannel):
            await interaction.response.send_message("\u26A0\uFE0F Please select a valid text channel.", ephemeral=True)
            return False

        perms = channel.permissions_for(interaction.guild.me)
        if not perms.send_messages or not perms.embed_links:
            await interaction.response.send_message("\u26A0\uFE0F I don't have permission to send there.", ephemeral=True)
            return False

        return True

    async def _post_announcement(self, interaction, channel, text, media, ping):
        clean_text = sanitize_input(text, max_length=1900) if text else None

        is_video = False
        image_url = None

        if media:
            content_type = media.content_type or ""
            if content_type in IMAGE_TYPES or content_type.startswith("image/"):
                image_url = media.url
            elif content_type in VIDEO_TYPES or content_type.startswith("video/"):
                is_video = True
            else:
                try:
                    await interaction.response.send_message("\u26A0\uFE0F Unsupported file type. Allowed: PNG, JPG, JPEG, WEBP, GIF, MP4, WEBM, MOV.", ephemeral=True)
                except:
                    await interaction.followup.send("\u26A0\uFE0F Unsupported file type.", ephemeral=True)
                return

        try:
            embed = create_announce_embed(text=clean_text, image_url=image_url)

            if is_video and media:
                embed._video = {"url": media.url}

            content = ""
            if ping == "everyone":
                content = "@everyone"
            elif ping == "here":
                content = "@here"

            await channel.send(content=content or None, embed=embed)

            try:
                await interaction.response.send_message(f"\u2705 Announcement posted to {channel.mention}", ephemeral=True)
            except:
                await interaction.followup.send(f"\u2705 Announcement posted to {channel.mention}", ephemeral=True)

            has_text = "yes" if clean_text else "no"
            has_media = "video" if is_video else ("image" if image_url else "no")
            logger.info("Announcement posted", guild=interaction.guild_id, channel=channel.id, user=interaction.user.id, text=has_text, media=has_media, ping=ping)

        except discord.Forbidden:
            try:
                await interaction.response.send_message("\u26A0\uFE0F I don't have permission to send there.", ephemeral=True)
            except:
                await interaction.followup.send("\u26A0\uFE0F I don't have permission to send there.", ephemeral=True)
        except discord.HTTPException as e:
            try:
                await interaction.response.send_message(f"\u26A0\uFE0F Failed: {e}", ephemeral=True)
            except:
                await interaction.followup.send(f"\u26A0\uFE0F Failed: {e}", ephemeral=True)

    @app_commands.command(name="announce", description="Quick announcement with single-line text")
    @app_commands.describe(
        channel="The channel to post the announcement in",
        text="The announcement text (use \\n for line breaks)",
        media="Image or video to attach (optional)",
        ping="Optional ping type",
    )
    @app_commands.choices(ping=[
        app_commands.Choice(name="@everyone", value="everyone"),
        app_commands.Choice(name="@here", value="here"),
        app_commands.Choice(name="No ping", value="none"),
    ])
    async def announce(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
        text: str = None,
        media: discord.Attachment = None,
        ping: str = "none",
    ):
        if not await self._check_permissions(interaction, channel):
            return

        if not text and not media:
            await interaction.response.send_message(
                "\u26A0\uFE0F You must provide text, media, or both.\nTip: Use `/announce-text` for multi-line text with Enter.", ephemeral=True
            )
            return

        if text:
            text = text.replace("\\n", "\n")

        await self._post_announcement(interaction, channel, text, media, ping)

    @app_commands.command(name="announce-text", description="Write a multi-line announcement with a text box")
    @app_commands.describe(
        channel="The channel to post the announcement in",
        media="Image or video to attach (optional)",
        ping="Optional ping type",
    )
    @app_commands.choices(ping=[
        app_commands.Choice(name="@everyone", value="everyone"),
        app_commands.Choice(name="@here", value="here"),
        app_commands.Choice(name="No ping", value="none"),
    ])
    async def announce_text(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
        media: discord.Attachment = None,
        ping: str = "none",
    ):
        if not await self._check_permissions(interaction, channel):
            return

        modal = AnnounceModal(self, channel, media, ping)
        await interaction.response.send_modal(modal)

        if not isinstance(interaction.user, discord.Member):
            await interaction.response.send_message(
                "\u26A0\uFE0F This command can only be used in a server.", ephemeral=True
            )
            return

        if not interaction.user.guild_permissions.administrator:
            role = discord.utils.get(interaction.guild.roles, name=Config.ANNOUNCE_ROLE_NAME)
            if not role or role not in interaction.user.roles:
                await interaction.response.send_message(
                    f"\u26A0\uFE0F You need the **{Config.ANNOUNCE_ROLE_NAME}** role or **Administrator** permission to use this command.",
                    ephemeral=True,
                )
                return

        if not isinstance(channel, discord.TextChannel):
            await interaction.response.send_message(
                "\u26A0\uFE0F Please select a valid text channel.", ephemeral=True
            )
            return

        perms = channel.permissions_for(interaction.guild.me)
        if not perms.send_messages or not perms.embed_links:
            await interaction.response.send_message(
                "\u26A0\uFE0F I don't have permission to send messages or embed links in that channel.",
                ephemeral=True,
            )
            return

        clean_text = None
        if text:
            text = text.replace("\\n", "\n")
            clean_text = sanitize_input(text, max_length=1900)

        is_video = False
        image_url = None

        if media:
            content_type = media.content_type or ""
            if content_type in IMAGE_TYPES or content_type.startswith("image/"):
                image_url = media.url
            elif content_type in VIDEO_TYPES or content_type.startswith("video/"):
                is_video = True
            else:
                await interaction.response.send_message(
                    "\u26A0\uFE0F Unsupported file type. Allowed: PNG, JPG, JPEG, WEBP, GIF, MP4, WEBM, MOV.",
                    ephemeral=True,
                )
                return

        try:
            embed = create_announce_embed(text=clean_text, image_url=image_url)

            if is_video and media:
                embed._video = {"url": media.url}

            content = ""
            if ping == "everyone":
                content = "@everyone"
            elif ping == "here":
                content = "@here"

            await channel.send(content=content or None, embed=embed)

            await interaction.response.send_message(
                f"\u2705 Announcement posted to {channel.mention}",
                ephemeral=True,
            )

            has_text = "yes" if clean_text else "no"
            has_media = "video" if is_video else ("image" if image_url else "no")
            logger.info(
                "Announcement posted",
                guild=interaction.guild_id,
                channel=channel.id,
                user=interaction.user.id,
                text=has_text,
                media=has_media,
                ping=ping,
            )

        except discord.Forbidden:
            await interaction.response.send_message(
                "\u26A0\uFE0F I don't have permission to send messages in that channel.", ephemeral=True
            )
        except discord.HTTPException as e:
            await interaction.response.send_message(
                f"\u26A0\uFE0F Failed to post announcement: {e}", ephemeral=True
            )


async def setup(bot):
    await bot.add_cog(AnnounceCog(bot))
