import discord
from bot.logger import logger
from bot.ui.buttons import (
    PreviousButton,
    PauseResumeButton,
    NextButton,
    LoopButton,
    ShuffleButton,
    VolumeButton,
    StopButton,
    DisconnectButton,
)


class PlayerView(discord.ui.View):
    def __init__(self, player):
        super().__init__(timeout=None)
        self.player = player
        self._add_buttons()

    def _add_buttons(self):
        player = self.player

        prev = PreviousButton()
        pause = PauseResumeButton()
        nxt = NextButton()

        if player.is_paused:
            pause.emoji = "\u25B6\uFE0F"
            pause.label = "Resume"
        else:
            pause.emoji = "\u23F8\uFE0F"
            pause.label = "Pause"

        loop = LoopButton()
        mode = player.get_loop_mode()
        if mode == "track":
            loop.style = discord.ButtonStyle.success
            loop.emoji = "\U0001F502"
            loop.label = "Track"
        elif mode == "queue":
            loop.style = discord.ButtonStyle.primary
            loop.emoji = "\U0001F501"
            loop.label = "Queue"
        else:
            loop.style = discord.ButtonStyle.secondary
            loop.emoji = "\U0001F501"
            loop.label = "Loop"

        shuffle = ShuffleButton()

        vol = VolumeButton()
        stop = StopButton()
        dc = DisconnectButton()

        self.add_item(prev)
        self.add_item(pause)
        self.add_item(nxt)
        self.add_item(loop)
        self.add_item(shuffle)
        self.add_item(vol)
        self.add_item(stop)
        self.add_item(dc)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not interaction.user.voice or not interaction.user.voice.channel:
            await interaction.response.send_message(
                "You must be in a voice channel to control the player.", ephemeral=True
            )
            return False
        bot_voice = interaction.guild.voice_client
        if bot_voice and interaction.user.voice.channel != bot_voice.channel:
            await interaction.response.send_message(
                "You must be in the same voice channel as the bot.", ephemeral=True
            )
            return False
        return True

    async def on_error(self, interaction: discord.Interaction, error: Exception, item):
        logger.error(f"View error: {error}", interaction_id=interaction.id)
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    "An error occurred processing your request.", ephemeral=True
                )
        except Exception:
            pass


class TrackSelectView(discord.ui.View):
    def __init__(self, tracks: list, timeout: float = 60.0):
        super().__init__(timeout=timeout)
        self.selected_track = None
        self._add_track_select(tracks)

    def _add_track_select(self, tracks: list):
        options = []
        for i, track in enumerate(tracks):
            title = track.get("title", "Unknown")[:80]
            author = track.get("author", "Unknown")
            duration = track.get("duration", 0)
            minutes = duration // 60
            seconds = duration % 60
            options.append(
                discord.SelectOption(
                    label=f"{i + 1}. {title}"[:100],
                    description=f"{author} - {minutes}:{seconds:02d}"[:100],
                    value=str(i),
                )
            )
        select = discord.ui.Select(
            placeholder="Select a track...",
            options=options[:25],
            custom_id="track_select",
        )

        async def callback(interaction: discord.Interaction):
            index = int(select.values[0])
            if 0 <= index < len(tracks):
                self.selected_track = tracks[index]
                await interaction.response.defer()
                self.stop()

        select.callback = callback
        self.add_item(select)

    async def on_timeout(self):
        self.stop()
