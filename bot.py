import os
import discord
from discord import app_commands
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.environ["DISCORD_TOKEN"]
GUILD_ID = int(os.environ["DISCORD_GUILD_ID"])
STAFF_ROLE_ID = int(os.environ["STAFF_ROLE_ID"])


class CloseTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Chiudi ticket",
        style=discord.ButtonStyle.danger,
        custom_id="close_ticket_btn",
    )
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Chiusura del ticket in corso...", ephemeral=True)
        await interaction.channel.delete(reason=f"Ticket chiuso da {interaction.user}")


class TicketModal(discord.ui.Modal, title="Apri un ticket"):
    motivo = discord.ui.TextInput(
        label="Motivo",
        placeholder="Es. Supporto tecnico, segnalazione, domanda...",
        required=True,
        max_length=100,
    )
    dettagli = discord.ui.TextInput(
        label="Dettagli",
        style=discord.TextStyle.paragraph,
        placeholder="Descrivi brevemente il problema o la richiesta...",
        required=True,
        max_length=1000,
    )

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild
        user = interaction.user
        staff_role = guild.get_role(STAFF_ROLE_ID)

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True,
            ),
            guild.me: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                manage_channels=True,
                read_message_history=True,
            ),
        }
        if staff_role:
            overwrites[staff_role] = discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True,
            )

        safe_name = "".join(c for c in user.name.lower() if c.isalnum() or c in ("-", "_"))[:20] or "utente"
        channel = await guild.create_text_channel(
            name=f"ticket-{safe_name}",
            overwrites=overwrites,
            reason=f"Ticket aperto da {user}",
        )

        embed = discord.Embed(
            title=f"Ticket — {self.motivo.value}",
            description=self.dettagli.value,
            color=discord.Color.green(),
        )
        embed.set_footer(text=f"Aperto da {user} ({user.id})")

        mention_staff = staff_role.mention if staff_role else ""
        await channel.send(
            content=f"{user.mention} {mention_staff}".strip(),
            embed=embed,
            view=CloseTicketView(),
        )
        await interaction.response.send_message(
            f"Il tuo ticket è stato aperto: {channel.mention}",
            ephemeral=True,
        )


class TicketPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Apri ticket",
        style=discord.ButtonStyle.primary,
        custom_id="open_ticket_panel_btn",
    )
    async def open_panel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(TicketModal())


class TicketBot(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        self.add_view(TicketPanelView())
        self.add_view(CloseTicketView())
        guild = discord.Object(id=GUILD_ID)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)


bot = TicketBot()


@bot.tree.command(name="pannello-ticket", description="Invia il pannello per aprire un ticket")
@app_commands.default_permissions(manage_guild=True)
async def pannello_ticket(interaction: discord.Interaction):
    embed = discord.Embed(
        title="Centro Supporto",
        description="Clicca su **Apri ticket** qui sotto e compila il modulo per parlare con lo staff.",
        color=discord.Color.blurple(),
    )
    await interaction.response.send_message(embed=embed, view=TicketPanelView())


bot.run(TOKEN)