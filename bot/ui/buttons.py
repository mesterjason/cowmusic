import discord
from bot.logger import logger


class PreviousButton(discord.ui.Button):
    def __init__(self):
        super().__init__(
            style=discord.ButtonStyle.secondary,
            emoji="\u23EE",
            label="Prev",
            custom_id="persistent:prev",
            row=0,
        )

    async def callback(self, interaction: discord.Interaction):
        try:
            await self.view.player.previous()
            await interaction.response.edit_message()
        except Exception as e:
            logger.error(f"Previous button error: {e}")
            try:
                await interaction.response.send_message("\u26A0\uFE0F Could not go to previous track.", ephemeral=True)
            except Exception:
                pass


class PauseResumeButton(discord.ui.Button):
    def __init__(self):
        super().__init__(
            style=discord.ButtonStyle.success,
            emoji="\u23EF",
            label="Play",
            custom_id="persistent:pause_resume",
            row=0,
        )

    async def callback(self, interaction: discord.Interaction):
        try:
            player = self.view.player
            if player.is_playing:
                await player.pause()
            elif player.is_paused:
                await player.resume()
            await interaction.response.edit_message()
        except Exception as e:
            logger.error(f"Pause/Resume button error: {e}")
            try:
                await interaction.response.send_message("\u26A0\uFE0F Could not toggle playback.", ephemeral=True)
            except Exception:
                pass


class NextButton(discord.ui.Button):
    def __init__(self):
        super().__init__(
            style=discord.ButtonStyle.secondary,
            emoji="\u23ED",
            label="Next",
            custom_id="persistent:next",
            row=0,
        )

    async def callback(self, interaction: discord.Interaction):
        try:
            await self.view.player.skip()
            await interaction.response.edit_message()
        except Exception as e:
            logger.error(f"Next button error: {e}")
            try:
                await interaction.response.send_message("\u26A0\uFE0F Could not skip track.", ephemeral=True)
            except Exception:
                pass


class LoopButton(discord.ui.Button):
    def __init__(self):
        super().__init__(
            style=discord.ButtonStyle.secondary,
            emoji="\U0001F501",
            label="Loop",
            custom_id="persistent:loop",
            row=1,
        )

    async def callback(self, interaction: discord.Interaction):
        try:
            player = self.view.player
            current = player.get_loop_mode()
            modes = {"none": "track", "track": "queue", "queue": "none"}
            new_mode = modes.get(current, "none")
            await player.set_loop_mode(new_mode)
            await interaction.response.edit_message()
        except Exception as e:
            logger.error(f"Loop button error: {e}")
            try:
                await interaction.response.send_message("\u26A0\uFE0F Could not change loop mode.", ephemeral=True)
            except Exception:
                pass


class ShuffleButton(discord.ui.Button):
    def __init__(self):
        super().__init__(
            style=discord.ButtonStyle.secondary,
            emoji="\U0001F500",
            label="Shuffle",
            custom_id="persistent:shuffle",
            row=1,
        )

    async def callback(self, interaction: discord.Interaction):
        try:
            await self.view.player.shuffle_queue()
            await interaction.response.edit_message()
        except Exception as e:
            logger.error(f"Shuffle button error: {e}")
            try:
                await interaction.response.send_message("\u26A0\uFE0F Could not shuffle queue.", ephemeral=True)
            except Exception:
                pass


class VolumeButton(discord.ui.Button):
    def __init__(self):
        super().__init__(
            style=discord.ButtonStyle.secondary,
            emoji="\U0001F50A",
            label="Vol",
            custom_id="persistent:volume",
            row=1,
        )

    async def callback(self, interaction: discord.Interaction):
        try:
            view = VolumeSelectView(self.view.player)
            await interaction.response.send_message(
                "\U0001F50A Select volume level:", view=view, ephemeral=True
            )
        except Exception as e:
            logger.error(f"Volume button error: {e}")


class StopButton(discord.ui.Button):
    def __init__(self):
        super().__init__(
            style=discord.ButtonStyle.danger,
            emoji="\u23F9",
            label="Stop",
            custom_id="persistent:stop",
            row=1,
        )

    async def callback(self, interaction: discord.Interaction):
        try:
            await self.view.player.stop()
            await interaction.response.edit_message()
        except Exception as e:
            logger.error(f"Stop button error: {e}")
            try:
                await interaction.response.send_message("\u26A0\uFE0F Could not stop playback.", ephemeral=True)
            except Exception:
                pass


class DisconnectButton(discord.ui.Button):
    def __init__(self):
        super().__init__(
            style=discord.ButtonStyle.danger,
            emoji="\U0001F50C",
            label="Leave",
            custom_id="persistent:disconnect",
            row=2,
        )

    async def callback(self, interaction: discord.Interaction):
        try:
            await self.view.player.disconnect()
            await interaction.response.edit_message()
        except Exception as e:
            logger.error(f"Disconnect button error: {e}")
            try:
                await interaction.response.send_message("\u26A0\uFE0F Could not disconnect.", ephemeral=True)
            except Exception:
                pass


class VolumeSelect(discord.ui.Select):
    VOLUME_OPTIONS = [25, 50, 75, 100, 125, 150]

    def __init__(self, player):
        self.player = player
        options = [
            discord.SelectOption(
                label=f"{v}%",
                value=str(v),
                default=(v == player.volume),
            )
            for v in self.VOLUME_OPTIONS
        ]
        super().__init__(placeholder="Select volume...", options=options, custom_id="persistent:volume_select")

    async def callback(self, interaction: discord.Interaction):
        try:
            volume = int(self.values[0])
            await self.player.set_volume(volume)
            await interaction.response.edit_message(
                content=f"\U0001F50A Volume set to {volume}%", view=None
            )
        except Exception as e:
            logger.error(f"Volume select error: {e}")


class VolumeSelectView(discord.ui.View):
    def __init__(self, player):
        super().__init__(timeout=30)
        self.add_item(VolumeSelect(player))

    async def on_timeout(self):
        try:
            for child in self.children:
                child.disabled = True
            await self.message.edit(view=self)
        except Exception:
            pass
