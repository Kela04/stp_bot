import disnake
from disnake.ext import commands

from cogs import main
  # <-- правильно импортируем модуль

VOICE_LINK = "https://discord.gg/Qt5MV3s2tD"

class Confirm(disnake.ui.View):
    def __init__(self, timeout: float = 10.0):
        super().__init__(timeout=timeout)
        self.users = {}           # user_id -> True/False
        self.interactions = {}    # user_id -> interaction
        self.message: disnake.Message | None = None

    @disnake.ui.button(label="Confirm", style=disnake.ButtonStyle.green)
    async def confirm(self, button: disnake.ui.Button, inter: disnake.MessageInteraction):
        # сохраняем выбор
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

        # обновляем сообщение с отключёнными кнопками
        if self.message:
            await self.message.edit(
                content="⏰ Время вышло! Кнопки больше недоступны.",
                view=self
            )

        # отправляем результаты всем, кто нажал Confirm
        for uid, value in self.users.items():
            if not value:
                continue  # Skip Cancel

            inter = self.interactions.get(uid)
            if not inter:
                continue

            try:
                await inter.followup.send(
                    f"🎮 Вы подтвердили участие!\n"
                    f"👉 Ваша ссылка: **{VOICE_LINK}**",
                    ephemeral=True
                )
            except:
                pass


class PartyCog(commands.Cog):

    @commands.command(name="party")
    async def ask_party(self, ctx):
        role_id = main.ping_role_store.get(ctx.guild.id)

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

        # пингуем роль
        await ctx.send(role.mention)

        # создаём View
        view = Confirm(timeout=10.0)
        msg = await ctx.send("Приглашение на совместную игру:", view=view)

        # сохраняем сообщение в View
        view.message = msg


def setup(bot):
    bot.add_cog(PartyCog(bot))
