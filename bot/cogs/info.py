import discord
from discord import app_commands
from discord.ext import commands

from bot.logger import logger
from bot.ui.embeds import create_info_embed
from config import Config


class InfoCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        logger.info("Info cog loaded")

    @app_commands.command(name="info", description="Show CowMusic bot information and command guide")
    async def info(self, interaction: discord.Interaction):
        from bot.logger import MusicLogger
        music_logger = MusicLogger()
        start_time = music_logger.get_uptime()

        embed = create_info_embed(
            bot=self.bot,
            start_time=start_time,
            version=Config.BOT_VERSION,
        )

        view = InfoView()
        await interaction.response.send_message(embed=embed, view=view)

    @app_commands.command(name="invite", description="Get the bot invite link")
    async def invite(self, interaction: discord.Interaction):
        if not self.bot.user:
            await interaction.response.send_message(
                ":warning: Bot user not available.", ephemeral=True
            )
            return
        permissions = discord.Permissions(
            send_messages=True,
            embed_links=True,
            attach_files=True,
            read_message_history=True,
            connect=True,
            speak=True,
            use_voice_activation=True,
            add_reactions=True,
            manage_messages=True,
        )
        invite_url = discord.utils.oauth_url(
            self.bot.user.id,
            permissions=permissions,
            scopes=("bot", "applications.commands"),
        )
        embed = discord.Embed(
            title=":link: Invite CowMusic",
            description=(
                f"Click [here]({invite_url}) to add CowMusic to your server!\n\n"
                "**Required Permissions:**\n"
                ":white_check_mark: Send Messages\n"
                ":white_check_mark: Embed Links\n"
                ":white_check_mark: Connect & Speak\n"
                ":white_check_mark: Use Voice Activity"
            ),
            color=discord.Color.from_rgb(147, 112, 219),
        )
        embed.set_footer(text=f"CowMusic v{Config.BOT_VERSION}")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="support", description="Get support information")
    async def support(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title=":support: CowMusic Support",
            description=(
                "Need help with CowMusic? Here are some resources:\n\n"
                ":book: Use `/info` for the command guide\n"
                ":bug: Report issues on GitHub\n"
                ":speech_balloon: Join our support server\n"
                ":page_facing_up: Check our documentation"
            ),
            color=discord.Color.from_rgb(147, 112, 219),
        )
        embed.add_field(
            name=":desktop: Quick Tips",
            value=(
                "1. Use `/cowmusic play <song>` to start\n"
                "2. Use the buttons below the player to control playback\n"
                "3. Use `/cowmusic search <query>` to find songs\n"
                "4. Use `/announce` to send server announcements"
            ),
            inline=False,
        )
        embed.set_footer(text=f"CowMusic v{Config.BOT_VERSION} | Made with :heart:")
        await interaction.response.send_message(embed=embed)


class InfoView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=60)
        self.add_item(discord.ui.Button(label="Invite Bot", style=discord.ButtonStyle.link, url="https://discord.com/api/oauth2/authorize?client_id=YOUR_CLIENT_ID&permissions=277025770560&scope=bot%20applications.commands", emoji="\uD83D\uDD17"))
        self.add_item(discord.ui.Button(label="Support Server", style=discord.ButtonStyle.link, url="https://discord.gg/cowmusic", emoji="\uD83D\uDCAC"))
        self.add_item(discord.ui.Button(label="GitHub", style=discord.ButtonStyle.link, url="https://github.com/cowmusic", emoji="\u2B50"))


async def setup(bot):
    await bot.add_cog(InfoCog(bot))
