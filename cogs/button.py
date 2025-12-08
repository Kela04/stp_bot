import disnake
from disnake.ext import commands

from .main import ping_role_store, voice_channel_links


class Confirm(disnake.ui.View):
    def __init__(self, guild_id: int, timeout: float = 10.0):
        super().__init__(timeout=timeout)
        self.guild_id = guild_id
        self.users = {}           # user_id -> True/False
        self.interactions = {}    # user_id -> interaction
        self.message: disnake.Message | None = None

    @disnake.ui.button(label="Confirm", style=disnake.ButtonStyle.green)
    async def confirm(self, button: disnake.ui.Button, inter: disnake.MessageInteraction):
        self.users[inter.author.id] = True
        self.interactions[inter.author.id] = inter

        await inter.response.send_message(
            f"{inter.author.mention}, вы подтвердили ✔ участие.\n"
            f"Ожидайте окончания таймера.",
            ephemeral=True
        )

    @disnake.ui.button(label="Cancel", style=disnake.ButtonStyle.red)
    async def cancel(self, button: disnake.ui.Button, inter: disnake.MessageInteraction):
        self.users[inter.author.id] = False
        await inter.response.send_message(
            f"{inter.author.mention}, вы выбрали ❌ отмену участия.",
            ephemeral=True
        )

    async def on_timeout(self):
        """Срабатывает автоматически, когда время заканчивается."""
        # отключаем кнопки
        for child in self.children:
            child.disabled = True

        # обновляем сообщение
        if self.message:
            await self.message.edit(
                content="⏰ Время вышло! Кнопки больше недоступны.",
                view=self
            )

        # получаем ссылку
        voice_link = (voice_channel_links.get(self.guild_id, None))

        for uid, value in self.users.items():
            if not value:
                continue

            inter = self.interactions.get(uid)
            if not inter:
                continue

            try:
                if voice_link:
                    await inter.followup.send(
                        f"🎮 Вы подтвердили участие!\n👉 Ваша ссылка: **{voice_link}**",
                        ephemeral=True
                    )
                else:
                    await inter.followup.send(
                        "⚠️ Организатор не указал ссылку на голосовой канал.",
                        ephemeral=True
                    )
            except:
                pass


class PartyCog(commands.Cog):

    @commands.command(name="party")
    async def ask_party(self, ctx):
        role_id = ping_role_store.get(ctx.guild.id)

        if role_id is None:
            await ctx.send(
                "❌ Вы не указали роль для пинга!\n"
                "Используйте: `!setpingrole @роль`"
            )
            return

        role = ctx.guild.get_role(role_id)
        if role is None:
            await ctx.send("❌ Указанная роль больше не существует!")
            return

        # отправляем пинг
        await ctx.send(role.mention)

        # создаём View
        view = Confirm(guild_id=ctx.guild.id, timeout=10.0)
        msg = await ctx.send("Приглашение на совместную игру:", view=view)

        view.message = msg


def setup(bot):
    bot.add_cog(PartyCog(bot))
