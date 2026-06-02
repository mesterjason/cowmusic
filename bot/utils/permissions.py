import discord
from discord import app_commands
from bot.errors import PermissionError_


def is_bot_owner():
    async def predicate(interaction: discord.Interaction) -> bool:
        from config import Config
        if interaction.user.id in Config.OWNER_IDS:
            return True
        if interaction.user.id == interaction.client.application.owner.id:
            return True
        raise PermissionError_("This command is reserved for the bot owner")
    return app_commands.check(predicate)


def has_role_or_permission(*role_names: str):
    async def predicate(interaction: discord.Interaction) -> bool:
        if not isinstance(interaction.user, discord.Member):
            raise PermissionError_("This command can only be used in a server")
        if interaction.user.guild_permissions.administrator:
            return True
        if interaction.user.guild_permissions.manage_guild:
            return True
        user_roles = {role.name.lower() for role in interaction.user.roles}
        for role in role_names:
            if role.lower() in user_roles:
                return True
        raise PermissionError_(
            f"You need one of these roles to use this command: {', '.join(role_names)}"
        )
    return app_commands.check(predicate)


def requires_voice_connection():
    async def predicate(interaction: discord.Interaction) -> bool:
        if not isinstance(interaction.user, discord.Member):
            raise PermissionError_("This command can only be used in a server")
        if not interaction.user.voice or not interaction.user.voice.channel:
            raise PermissionError_("You must be in a voice channel to use this command")
        return True
    return app_commands.check(predicate)


def same_voice_channel():
    async def predicate(interaction: discord.Interaction) -> bool:
        if not isinstance(interaction.user, discord.Member):
            raise PermissionError_("This command can only be used in a server")
        bot_voice = interaction.guild.voice_client
        if not bot_voice:
            return True
        if not interaction.user.voice or not interaction.user.voice.channel:
            raise PermissionError_("You must be in a voice channel to use this command")
        if interaction.user.voice.channel != bot_voice.channel:
            raise PermissionError_("You must be in the same voice channel as the bot")
        return True
    return app_commands.check(predicate)
